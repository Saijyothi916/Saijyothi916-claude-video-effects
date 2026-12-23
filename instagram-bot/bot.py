#!/usr/bin/env python3
"""Instagram auto-reply bot: comments, DMs and links.

  python bot.py check        test the settings and logins, send nothing
  python bot.py try          chat with the bot here, send nothing
  python bot.py run          watch Instagram and print replies, send nothing
  python bot.py run --live   really send the replies
"""
import argparse
import difflib
import hashlib
import os
import re
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

import anthropic
import yaml
from dotenv import load_dotenv

from brain import Brain
from instagram import MAX_BYTES, Instagram, InstagramError

HERE = Path(__file__).parent
DAY = 86400
STOP_WORDS = {"stop", "unsubscribe", "ఆపు", "ఆపండి"}
URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|in|org|net|io|co|me|ly)\b(?:/\S*)?",
                 re.I)


class ConfigError(Exception):
    pass


# ------------------------------------------------------------------- helpers

def log(*parts):
    print(datetime.now().strftime("%d %b %H:%M:%S"), *parts, flush=True)


def when(timestamp):
    return datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%S%z").timestamp()


def words(text):
    # \w alone would split Telugu words at their vowel signs.
    return re.findall(r"[\w\u0C00-\u0C7F]+", text.lower())


def has_keyword(text, keywords):
    """True if a word matches, allowing small typos in longer words."""
    for word in words(text):
        for key in keywords:
            key = str(key).lower()
            if word == key:
                return True
            if min(len(word), len(key)) >= 5 and \
                    difflib.SequenceMatcher(None, word, key).ratio() >= 0.85:
                return True
    return False


def fit(text, limit=MAX_BYTES):
    """Shorten to Meta's byte limit without cutting a letter in half."""
    if len(text.encode()) <= limit:
        return text
    return text.encode()[:limit - 3].decode(errors="ignore").rstrip() + "…"


def compose(text, link="", footer=""):
    """Text, then link, then footer. Only the text is ever shortened."""
    tail = "".join(f"\n\n{part}" for part in (link, footer) if part)
    return fit(text, MAX_BYTES - len(tail.encode())) + tail


def tagged(name):
    """A log function that shows which account a line belongs to."""
    return lambda *parts: log(f"[@{name}]", *parts)


def load_config(path=HERE / "config.yaml"):
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    config["links"] = config.get("links") or {}
    config["campaigns"] = config.get("campaigns") or {}
    accounts = config.get("accounts") or []
    if not accounts or not all(a.get("username") and a.get("token") for a in accounts):
        raise ConfigError("accounts needs a username and a token name for each account")
    for a in accounts:
        a["username"] = str(a["username"]).lstrip("@").lower()
    for field in ("username", "token"):
        if len({a[field] for a in accounts}) < len(accounts):
            raise ConfigError(f"two accounts have the same {field}")
    for name, c in config["campaigns"].items():
        if c.get("link") not in config["links"]:
            raise ConfigError(f"campaign '{name}' uses link '{c.get('link')}', "
                              "which is not in the links list")
        if "{link}" not in c.get("dm", ""):
            raise ConfigError(f"campaign '{name}': dm must contain {{link}}")
        if c.get("any_comment") and not c.get("posts"):
            raise ConfigError(f"campaign '{name}': any_comment needs a posts list, "
                              "or every comment on your page would get this DM")
    if not config.get("public_replies"):
        raise ConfigError("public_replies needs at least one reply")
    return config


def missing_links(config):
    return [n for n, l in config["links"].items()
            if not str(l["url"]).startswith(("https://", "http://"))]


# -------------------------------------------------------------------- memory

class Memory:
    """What the bot has already done, so nobody gets the same thing twice."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""
            create table if not exists done(key text primary key);
            create table if not exists notes(key text primary key, value text);
            create table if not exists sent(text text, at real);
        """)

    def claim(self, key):
        """True the first time a key is seen."""
        return self.db.execute("insert or ignore into done values(?)", (key,)).rowcount == 1

    def seen(self, key):
        return self.db.execute("select 1 from done where key=?", (key,)).fetchone() is not None

    def release(self, key):
        self.db.execute("delete from done where key=?", (key,))

    def get(self, key, default=None):
        row = self.db.execute("select value from notes where key=?", (key,)).fetchone()
        return row[0] if row else default

    def set(self, key, value):
        self.db.execute("insert or replace into notes values(?,?)", (key, str(value)))

    def record(self, text):
        self.db.execute("insert into sent values(?,?)", (" ".join(text.split()), time.time()))

    def wrote(self, text):
        """Did the bot write this message (rather than the creator)?"""
        return self.db.execute("select 1 from sent where text=?",
                               (" ".join(text.split()),)).fetchone() is not None

    def sends_last_hour(self):
        return self.db.execute("select count(*) from sent where at>?",
                               (time.time() - 3600,)).fetchone()[0]


# ----------------------------------------------------------------------- bot

class Bot:
    def __init__(self, config, ig, memory, brain=None, live=False):
        self.config, self.ig, self.memory = config, ig, memory
        self.brain, self.live = brain, live
        self.log = tagged(ig.username)
        # My other accounts: answering them could make two bots chat forever.
        self.mine = {a["username"] for a in config["accounts"]} | {ig.username}
        if memory.get("started") is None:
            memory.set("started", time.time())
        # Comments and messages from before the first run are left alone.
        self.started = float(memory.get("started"))

    # -- sending

    def send(self, label, text, call):
        if self.memory.sends_last_hour() >= self.config["max_sends_per_hour"]:
            raise InstagramError("max_sends_per_hour reached, will continue later", retry=True)
        self.log(f"{'SENT' if self.live else 'WOULD SEND'} {label}:\n    " + text.replace("\n", "\n    "))
        if self.live:
            call(text)
        self.memory.record(text)

    def footer(self, person):
        if person and self.memory.seen(f"disclosed:{person}"):
            return ""
        return self.config.get("disclosure") or ""

    def disclosed(self, person):
        if person:
            self.memory.claim(f"disclosed:{person}")

    def url(self, link):
        return self.config["links"][link]["url"]

    def campaign_text(self, campaign, person):
        return compose(campaign["dm"].replace("{link}", self.url(campaign["link"])),
                       footer=self.footer(person))

    def hand_over(self, person, note):
        self.memory.set(f"paused:{person}", time.time())
        self.log(f"👉 NEEDS YOU: @{person}: {note}")

    # -- comments

    def find_campaign(self, text, post=None):
        """post=None means the text came from a DM."""
        # A keyword inside a long sentence is usually just conversation.
        short = len(words(text)) <= 4
        for name, c in self.config["campaigns"].items():
            code_match = bool(post) and any(
                f"/{code}/" in post.get("permalink", "") + "/" for code in c.get("posts") or [])
            if code_match and c.get("any_comment"):
                return name
            if post and c.get("posts") and not code_match:
                continue
            if (short or code_match) and has_keyword(text, c.get("keywords") or []):
                return name
        return None

    def answered_by_me(self, comment):
        author = comment.get("username") or ""
        for r in (comment.get("replies") or {}).get("data", []):
            name = r.get("username") or (r.get("from") or {}).get("username")
            if name == self.ig.username:
                return True
            # Instagram sometimes hides who wrote a reply; ours start with @author.
            if not name and author and r.get("text", "").startswith("@" + author):
                return True
        return False

    def check_comments(self):
        for post in self.ig.posts(self.config["posts_to_watch"]):
            count = str(post.get("comments_count", 0))
            key = f"count:{post['id']}"
            if count == "0" or self.memory.get(key) == count:
                continue
            finished = True
            for comment in reversed(self.ig.comments(post["id"])):
                finished &= self.attempt(f"comment:{comment['id']}",
                                         lambda c=comment: self.handle_comment(c, post))
            if finished:
                self.memory.set(key, count)

    def attempt(self, key, work):
        """Run work once per key. False if it should be tried again later."""
        if not self.memory.claim(key):
            return True
        try:
            work()
            return True
        except InstagramError as e:
            if e.bad_token or e.retry:
                self.memory.release(key)
            if e.bad_token:
                raise
            self.log(f"⚠️  {key}: {e}{' (will retry)' if e.retry else ''}")
            return not e.retry
        except anthropic.APIError as e:
            self.memory.release(key)
            self.log(f"⚠️  Claude problem ({type(e).__name__}), will retry")
            return False

    def handle_comment(self, comment, post):
        text = comment.get("text") or ""
        person = comment.get("username") or (comment.get("from") or {}).get("username")
        age = time.time() - when(comment["timestamp"])
        if person in self.mine or when(comment["timestamp"]) < self.started \
                or age > 7 * DAY or self.answered_by_me(comment):
            return
        if person and self.memory.seen(f"stopped:{person}"):
            return
        name = self.find_campaign(text, post)
        if name:
            self.run_campaign(name, comment, person)
        elif self.brain and self.config["ai"]["answer_comments"] and words(text):
            self.answer_comment(comment, post, person, text)

    def run_campaign(self, name, comment, person):
        gift = f"gift:{name}:{person or comment['id']}"
        if self.memory.seen(gift):
            return  # already has this link
        message = self.campaign_text(self.config["campaigns"][name], person)
        replies = self.config["public_replies"]
        public = replies[int(hashlib.md5(comment["id"].encode()).hexdigest(), 16) % len(replies)]
        try:
            self.send(f"DM to @{person} ({name})", message,
                      lambda t: self.ig.private_reply(comment["id"], t))
            self.memory.claim(gift)
            self.disclosed(person)
        except InstagramError as e:
            if e.retry or e.bad_token:
                raise
            self.log(f"⚠️  DM to @{person} was refused: {e}")
            public = self.config["dm_failed_reply"]
        self.public_reply(comment, person, public)

    def public_reply(self, comment, person, text):
        # The DM is out by now, so a failure here must not restart the comment.
        try:
            self.send(f"public reply to @{person}", text,
                      lambda t: self.ig.reply_to_comment(comment["id"], t))
        except InstagramError as e:
            if e.bad_token:
                raise
            self.log(f"⚠️  public reply to @{person} failed: {e}")

    def answer_comment(self, comment, post, person, text):
        d = self.brain.comment(post.get("caption") or "", text)
        if d is None or d.action == "handoff":
            self.log(f"👉 NEEDS YOU: comment by @{person}: {text!r} "
                f"{post.get('permalink', '')} {d.text if d else ''}")
        elif d.action == "reply" and (clean := URL.sub("", d.text).strip()):
            self.send(f"public reply to @{person}", fit(clean),
                      lambda t: self.ig.reply_to_comment(comment["id"], t))

    # -- DMs

    def check_dms(self):
        for conv in self.ig.conversations():
            key = f"conv:{conv['id']}"
            updated = conv["updated_time"]
            if when(updated) < max(self.started, time.time() - DAY) \
                    or self.memory.get(key) == updated:
                continue
            messages = self.ig.messages(conv["id"])
            last = messages[-1] if messages else None
            if not last or self.attempt(f"dm:{last['id']}", lambda: self.handle_dm(messages)):
                self.memory.set(key, updated)

    def is_me(self, message):
        sender = message.get("from") or {}
        return sender.get("username") == self.ig.username or \
            str(sender.get("id")) == self.ig.user_id

    def handle_dm(self, messages):
        last = messages[-1]
        sent_at = when(last["created_time"])
        if self.is_me(last) or sent_at < self.started or time.time() - sent_at > DAY:
            return
        user_id = last["from"]["id"]
        person = last["from"].get("username") or user_id
        text = last.get("message") or ""

        if person in self.mine or self.memory.seen(f"stopped:{person}"):
            return
        if " ".join(words(text)) in STOP_WORDS:
            self.memory.claim(f"stopped:{person}")
            self.log(f"@{person} turned auto-replies off")
            return
        pause = self.config["human_pause_hours"] * 3600
        if time.time() - float(self.memory.get(f"paused:{person}", 0)) < pause:
            self.log(f"💬 @{person} wrote (bot is paused in this chat)")
            return
        if any(self.is_me(m) and time.time() - when(m["created_time"]) < pause
               and not self.memory.wrote(m.get("message") or "") for m in messages):
            self.log(f"💬 @{person} wrote (you are handling this chat)")
            return

        reply = self.dm_reply(text, messages, person)
        if reply:
            self.send(f"DM to @{person}", reply, lambda t: self.ig.send_dm(user_id, t))
            self.disclosed(person)

    def dm_reply(self, text, messages, person):
        """The message to send, or None."""
        name = self.find_campaign(text)
        if name:
            return self.campaign_text(self.config["campaigns"][name], person)
        if not (self.brain and self.config["ai"]["answer_dms"]):
            self.log(f"💬 @{person} wrote: {text!r}")
            return None
        transcript = "\n".join(
            f"{'CREATOR' if self.is_me(m) else 'PERSON'}: {m.get('message') or '[photo, video or reaction]'}"
            for m in messages)
        d = self.brain.dm(transcript)
        if d is None or d.action == "handoff":
            self.hand_over(person, f"{text!r} {d.text if d else ''}")
            return None
        if d.action == "ignore":
            return None
        clean = URL.sub("", d.text).strip()
        link = self.url(d.link) if d.link in self.config["links"] else ""
        if not (clean or link):
            return None
        return compose(clean, link, self.footer(person))

    # -- main loop

    def keep_token_fresh(self):
        if time.time() - float(self.memory.get("token_time", 0)) < 7 * DAY:
            return
        try:
            self.memory.set("token", self.ig.refresh_token())
            self.memory.set("token_time", time.time())
        except InstagramError as e:
            # Normal on the first day: tokens can be refreshed after 24 hours.
            self.memory.set("token_time", time.time() - 6 * DAY)
            self.log(f"⚠️  {e}. Will try again tomorrow.")

    def check_once(self):
        """One round. False if this account's token has stopped working."""
        for check in (self.check_comments, self.check_dms):
            try:
                check()
            except InstagramError as e:
                if e.bad_token:
                    self.log(f"❌ STOPPED: token no longer works: {e}. Make a new one "
                             "(README step 1), put it in .env and restart the bot.")
                    return False
                self.log(f"⚠️  {e}")
        if self.live:
            self.keep_token_fresh()
        return True


def run_all(bots):
    """One account's problem never stops the others."""
    while bots:
        bots = [bot for bot in bots if bot.check_once()]
        if bots:
            time.sleep(bots[0].config["check_every_seconds"])
    sys.exit("No working accounts left.")


# ------------------------------------------------------------------ commands

def try_chat(config, brain):
    ig = Instagram("")
    ig.username, ig.user_id = "you", "0"
    bot = Bot(config, ig, Memory(":memory:"), brain)
    history = []
    print("Write as if you were a follower sending a DM. Ctrl+C to stop.\n")
    while True:
        text = input("follower> ").strip()
        if not text:
            continue
        history.append({"from": {"username": "follower", "id": "1"}, "message": text})
        try:
            reply = bot.dm_reply(text, history[-20:], "follower")
        except anthropic.APIError as e:
            print(f"Claude problem: {e}")
            continue
        if reply:
            bot.disclosed("follower")
            history.append({"from": {"username": "you", "id": "0"}, "message": reply})
        print(f"bot> {reply or '(no reply)'}\n")


def with_retry(work, tries=4):
    for left in reversed(range(tries)):
        try:
            return work()
        except InstagramError as e:
            if not e.retry or not left:
                raise
            time.sleep(15)


def get_instagram(account, memory):
    token = os.getenv(account["token"], "").strip()
    if not token:
        raise InstagramError(f"{account['token']} is empty in .env (README step 1)")
    # Use the refreshed token unless a new one was pasted into .env.
    mark = hashlib.sha256(token.encode()).hexdigest()
    if memory.get("env_token") != mark:
        memory.set("env_token", mark)
        memory.set("token", token)
        memory.set("token_time", 0)
    ig = Instagram(memory.get("token"))
    if ig.login().lower() != account["username"]:
        raise InstagramError(f"{account['token']} belongs to @{ig.username}. "
                             "Are the two tokens swapped in .env?")
    return ig


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["check", "try", "run"])
    p.add_argument("--live", action="store_true", help="really send replies")
    args = p.parse_args()
    load_dotenv(HERE / ".env")
    try:
        config = load_config()
    except (ConfigError, yaml.YAMLError) as e:
        sys.exit(f"Problem in config.yaml: {e}")

    missing = missing_links(config)
    if missing:
        print(f"⚠️  Links still to fill in in config.yaml: {', '.join(missing)}")
        if args.live:
            sys.exit("Not starting live with missing links.")

    use_ai = bool(os.getenv("ANTHROPIC_API_KEY", "").strip())
    if not use_ai:
        print("ℹ️  No ANTHROPIC_API_KEY: keyword replies only, no AI.")
    if args.command == "try":
        return try_chat(config, Brain(config) if use_ai else None)

    if use_ai:
        try:
            anthropic.Anthropic().models.retrieve(config["ai"]["model"])
            print(f"✅ Claude: {config['ai']['model']}")
        except anthropic.APIError as e:
            sys.exit(f"❌ Claude: {e}")

    bots = []
    for account in config["accounts"]:
        name = account["username"]
        # A practice run must not mark real comments as answered.
        memory = Memory(HERE / f"bot-{name}.db" if args.live else ":memory:")
        try:
            ig = with_retry(lambda: get_instagram(account, memory))
            with_retry(lambda: (ig.posts(1), ig.conversations(1)))
        except InstagramError as e:
            print(f"❌ @{name}: {e}")
            continue
        print(f"✅ @{name}: can read posts and DMs")
        brain = Brain(config, about_me=account.get("about_me")) if use_ai else None
        bots.append(Bot(config, ig, memory, brain, args.live))

    if args.command == "check":
        sys.exit(0 if len(bots) == len(config["accounts"]) else 1)
    if not bots:
        sys.exit("No account could be started.")
    log(f"Bot started for {len(bots)} of {len(config['accounts'])} accounts,",
        "LIVE" if args.live else "practice mode: nothing will be sent")
    run_all(bots)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
