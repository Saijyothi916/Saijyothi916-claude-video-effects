import time
from datetime import datetime, timezone

import anthropic
import pytest

import bot as b
from brain import Brain, Decision
from instagram import MAX_BYTES, Instagram, InstagramError

CAREER = {"id": "p1", "caption": "Comment Career", "comments_count": 1,
          "permalink": "https://www.instagram.com/reel/Dg6ZuzXxWPp/"}
OTHER = {"id": "p2", "caption": "Meta ads", "comments_count": 1,
         "permalink": "https://www.instagram.com/reel/other/"}


def stamp(ago=0):
    return datetime.fromtimestamp(time.time() - ago, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")


def comment(text, id="c1", user="ravi", ago=0, replies=()):
    return {"id": id, "text": text, "username": user, "timestamp": stamp(ago),
            "replies": {"data": list(replies)}}


def msg(text, me=False, id="m1", ago=0):
    who = {"username": "jyo", "id": "0"} if me else {"username": "ravi", "id": "7"}
    return {"id": id, "message": text, "from": who, "created_time": stamp(ago)}


class FakeIG:
    username, user_id = "jyo", "0"

    def __init__(self):
        self.post, self.comment_list, self.chat = CAREER, [], []
        self.dms, self.public, self.fail = [], [], None

    def posts(self, limit): return [{**self.post, "comments_count": len(self.comment_list)}]
    def comments(self, post_id): return self.comment_list
    def conversations(self):
        return [{"id": "v", "updated_time": self.chat[-1]["created_time"]}] if self.chat else []
    def messages(self, cid): return self.chat
    def _dm(self, to, text):
        if self.fail: raise self.fail
        self.dms.append((to, text))
    private_reply = send_dm = _dm
    def refresh_token(self): return "new"
    def reply_to_comment(self, cid, text): self.public.append((cid, text))


class FakeBrain:
    def __init__(self, decision): self.decision, self.asked = decision, []
    def dm(self, t): self.asked.append(t); return self.decision
    def comment(self, c, t): self.asked.append(t); return self.decision


def make(decision=None, live=True):
    config = b.load_config()
    for name, link in config["links"].items():
        link["url"] = f"https://example.com/{name}"
    memory = b.Memory(":memory:")
    memory.set("started", time.time() - 3600)
    ig = FakeIG()
    return b.Bot(config, ig, memory, FakeBrain(decision) if decision else None, live), ig


@pytest.mark.parametrize("text", ["Career", "🙌", "carreer pls", "కెరీర్"])
def test_any_comment_on_campaign_post_gets_link_once(text):
    bot, ig = make()
    ig.comment_list = [comment(text)]
    bot.check_comments()
    bot.check_comments()
    ig.comment_list.append(comment("again", id="c2"))
    bot.check_comments()
    assert len(ig.dms) == len(ig.public) == 1
    assert ig.dms[0][0] == "c1" and "https://example.com/career" in ig.dms[0][1]
    assert "Auto-reply" in ig.dms[0][1]


@pytest.mark.parametrize("c", [
    comment("Career", ago=7200),                       # before first run
    comment("Career", user="jyo"),                     # my own
    comment("Career", replies=[{"text": "sent", "username": "jyo"}]),
    comment("Career", replies=[{"text": "@ravi 📤"}]),  # my reply, author hidden
])
def test_comments_left_alone(c):
    bot, ig = make()
    ig.comment_list = [c]
    bot.check_comments()
    assert not ig.dms and not ig.public


def test_campaign_does_not_leak_to_other_posts():
    bot, ig = make()
    ig.post, ig.comment_list = OTHER, [comment("🙌"), comment("career", id="c2")]
    bot.check_comments()
    assert not ig.dms


def test_keywords():
    keys = ["enquiries", "enquiry", "enquired"]
    for t in ["Enquiries", "Enquirys", "Enquired", "enquires!"]:
        assert b.has_keyword(t, keys), t
    assert not b.has_keyword("nice video", keys)
    assert b.words("నమస్తే అండి") == ["నమస్తే", "అండి"]


def test_refused_dm_falls_back_to_public_reply():
    bot, ig = make()
    ig.fail, ig.comment_list = InstagramError("no"), [comment("Career")]
    bot.check_comments()
    assert ig.public == [("c1", bot.config["dm_failed_reply"])]


def test_temporary_failure_is_retried():
    bot, ig = make()
    ig.fail, ig.comment_list = InstagramError("busy", retry=True), [comment("Career")]
    bot.check_comments()
    assert not ig.public
    ig.fail = None
    bot.check_comments()
    assert len(ig.dms) == len(ig.public) == 1


def test_hourly_limit_pauses_then_continues():
    bot, ig = make()
    bot.config["max_sends_per_hour"] = 0
    ig.comment_list = [comment("Career")]
    bot.check_comments()
    assert not ig.dms
    bot.config["max_sends_per_hour"] = 10
    bot.check_comments()
    assert len(ig.dms) == 1


def test_practice_mode_sends_nothing():
    bot, ig = make(live=False)
    ig.comment_list, ig.chat = [comment("Career")], [msg("career")]
    bot.check_comments()
    bot.check_dms()
    assert not ig.dms and not ig.public


def test_ai_dm_sends_only_listed_links():
    bot, ig = make(Decision(action="reply", text="See https://evil.com/x and bit.ly/z ok", link="audience"))
    ig.chat = [msg("how to choose audience for my ads?")]
    bot.check_dms()
    text = ig.dms[0][1]
    assert "evil" not in text and "bit.ly" not in text and "https://example.com/audience" in text
    # The bot's own message is not mistaken for the creator; disclosure only once.
    ig.chat += [msg(text, me=True, id="m2"), msg("ok, and what about budget for it?", id="m3")]
    ig.chat[-1]["created_time"] = stamp(-1)
    bot.check_dms()
    assert len(ig.dms) == 2 and "Auto-reply" not in ig.dms[1][1]


def test_unknown_link_is_dropped():
    bot, ig = make(Decision(action="reply", text="Hi", link="nope"))
    ig.chat = [msg("hello there")]
    bot.check_dms()
    assert ig.dms[0][1].startswith("Hi")


def test_bot_stays_out_when_creator_replied():
    bot, ig = make(Decision(action="reply", text="Hi", link=None))
    ig.chat = [msg("my own words", me=True, id="m0", ago=60), msg("thanks, one more question")]
    bot.check_dms()
    assert not ig.dms


def test_handoff_pauses_chat():
    bot, ig = make(Decision(action="handoff", text="asks price", link=None))
    ig.chat = [msg("what is your fee for ads?")]
    bot.check_dms()
    ig.chat.append({**msg("hello??", id="m2"), "created_time": stamp(-1)})
    bot.check_dms()
    assert not ig.dms and len(bot.brain.asked) == 1


def test_stop():
    bot, ig = make()
    ig.chat = [msg("STOP")]
    bot.check_dms()
    ig.comment_list = [comment("Career")]
    bot.check_comments()
    assert not ig.dms


def test_old_dm_outside_24h_window():
    bot, ig = make()
    bot.started = 0
    ig.chat = [msg("career", ago=90000)]
    bot.check_dms()
    assert not ig.dms


def test_telugu_fits_byte_limit_and_keeps_link():
    text = b.compose("నమస్తే " * 200, "https://example.com/career", "footer")
    assert len(text.encode()) <= MAX_BYTES
    assert text.endswith("https://example.com/career\n\nfooter")


def test_config_rejects_any_comment_everywhere(tmp_path):
    f = tmp_path / "c.yaml"
    f.write_text("accounts: [{username: u, token: T}]\nlinks: {a: {url: x, about: y}}\ncampaigns: {c: {any_comment: true, link: a, dm: '{link}'}}")
    with pytest.raises(b.ConfigError, match="any_comment"):
        b.load_config(f)


def test_my_other_account_is_never_answered():
    bot, ig = make(Decision(action="reply", text="Hi", link=None))
    ig.comment_list = [comment("Career", user="jyo.analyst0.1")]
    ig.chat = [msg("career")]
    ig.chat[0]["from"] = {"username": "jyo.analytics", "id": "9"}
    bot.check_comments()
    bot.check_dms()
    assert not ig.dms and not ig.public


def test_one_dead_token_does_not_stop_the_other(monkeypatch):
    (good, ig), (bad, bad_ig) = make(), make()
    def expired(limit): raise InstagramError("expired", bad_token=True)
    bad_ig.posts = expired
    ig.comment_list = [comment("Career")]
    def after_round(seconds): raise KeyboardInterrupt
    monkeypatch.setattr(b.time, "sleep", after_round)
    with pytest.raises(KeyboardInterrupt):
        b.run_all([bad, good])
    assert len(ig.dms) == 1
    with pytest.raises(SystemExit):
        b.run_all([bad])


def test_startup_retries_network_trouble(monkeypatch):
    monkeypatch.setattr(b.time, "sleep", lambda s: None)
    answers = [InstagramError("busy", retry=True), "ok"]
    def work():
        a = answers.pop(0)
        if isinstance(a, Exception): raise a
        return a
    assert b.with_retry(work) == "ok"


def test_swapped_tokens_are_caught(monkeypatch):
    monkeypatch.setenv("T", "tok")
    monkeypatch.setattr(Instagram, "login", lambda self: setattr(self, "username", "b") or "b")
    with pytest.raises(InstagramError, match="swapped"):
        b.get_instagram({"username": "a", "token": "T"}, b.Memory(":memory:"))
    assert b.get_instagram({"username": "b", "token": "T"}, b.Memory(":memory:"))


# -- the real clients, with only the network replaced

def test_instagram_requests_and_errors(monkeypatch):
    calls = []

    class R:
        def __init__(self, code, body): self.status_code, self.body, self.ok = code, body, code < 400
        def json(self): return self.body
    answers = [R(200, {"recipient_id": "7"}), R(400, {"error": {"code": 4, "message": "limit"}}),
               R(400, {"error": {"code": 190, "message": "expired"}})]
    monkeypatch.setattr("requests.request",
                        lambda m, u, **k: (calls.append((m, u, k)), answers.pop(0))[1])
    ig = Instagram("tok")
    ig.user_id = "0"
    ig.private_reply("c1", "hi")
    m, u, k = calls[0]
    assert (m, u) == ("POST", "https://graph.instagram.com/v24.0/0/messages")
    assert k["json"] == {"recipient": {"comment_id": "c1"}, "message": {"text": "hi"}}
    with pytest.raises(InstagramError) as e: ig.send_dm("7", "x")
    assert e.value.retry
    with pytest.raises(InstagramError) as e: ig.send_dm("7", "x")
    assert e.value.bad_token


def test_brain_request_shape():
    import json
    import httpx2
    seen = {}

    def answer(request):
        seen.update(json.loads(request.content))
        return httpx2.Response(200, json={
            "id": "m", "type": "message", "role": "assistant", "model": "x",
            "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
            "content": [{"type": "text", "text": '{"action":"reply","text":"Hi","link":null}'}]})
    client = anthropic.Anthropic(api_key="k", http_client=anthropic.DefaultHttpxClient(
        transport=httpx2.MockTransport(answer)))
    d = Brain(b.load_config(), client).dm("PERSON: hi")
    assert d.text == "Hi"
    assert seen["fallbacks"] == "default" and seen["output_config"]["effort"] == "low"
    assert seen["output_config"]["format"]["type"] == "json_schema"
