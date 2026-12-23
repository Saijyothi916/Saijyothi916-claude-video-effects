# Instagram auto-reply bot

Replies to comments and DMs on one or more Instagram professional accounts and sends your links, using Meta's official API.

- **"Comment CAREER" posts:** everyone who comments, even just 🙌, gets the link by DM plus a public "check your DM" reply. Typos like "Enquirys" work too.
- **DMs:** Claude answers in Telugu, English or Telugu in English letters, and sends the right link when it fits.
- **Other comments:** Claude answers real questions and skips the rest.
- **You stay in charge:** prices, bookings, complaints and anything it isn't sure about are left for you and shown as `👉 NEEDS YOU` in the bot's window. When you answer a chat yourself, the bot stays out of it for 12 hours.

It checks Instagram once a minute. That way it needs no website and no comment notifications, which Meta only gives to apps that pass App Review.

## Setup

You need Python 3.10 or newer.

```bash
cd instagram-bot
pip install -r requirements.txt
cp .env.example .env
```

**1. Instagram token** (Meta sometimes renames these menus)
1. In the Instagram app, open Settings → Messages and story replies → Message controls → Connected tools, and allow access to messages.
2. At [developers.facebook.com](https://developers.facebook.com/apps), create an app and choose the Instagram use case (messaging and content).
3. Open **API setup with Instagram login**, and add the permissions `instagram_business_basic`, `instagram_business_manage_messages` and `instagram_business_manage_comments`.
4. Add **both** Instagram accounts to the same app. Click **Generate token** for each one and paste it into `.env`:
   - @jyo.analytics → `INSTAGRAM_TOKEN_ANALYTICS`
   - @jyo.analyst0.1 → `INSTAGRAM_TOKEN_ANALYST`

Do step 1.1 on both accounts, and make sure both are professional (Business or Creator) accounts. If only one token is filled in, the bot runs that account and skips the other.

**2. Claude key** (for AI replies)
Create a key at [platform.claude.com](https://platform.claude.com) and paste it into `.env` as `ANTHROPIC_API_KEY`. This is billed per use, separately from a Claude subscription. Without a key, the bot still does the keyword replies and links.

**3. Your links and details**
Open `config.yaml`, replace each `PASTE_LINK_HERE`, and fill in `facts`.

## Use it

```bash
python bot.py check        # test the logins
python bot.py try          # chat with the bot yourself
python bot.py run          # practice: shows what it would send, sends nothing
python bot.py run --live   # really send
```

The bot works only while it is running. For 24/7, leave it on a computer that stays awake, or run `python bot.py run --live` on an always-on server. Keep the `bot-<account>.db` files: they remember who already got what. After a break it catches up on comments up to 7 days old and DMs up to 24 hours old. Comments and DMs from before the first live run are never touched.

## New "comment X" reel

Add the link under `links`, copy a block under `campaigns`, put the new reel's code in `posts`, and restart the bot.

## Accounts

Both accounts run in one window, and each line shows which account it is about. They share the links, campaigns and AI settings, but each has its own memory and hourly limit. The bot never answers one of your accounts from the other. To add or remove an account, edit `accounts` in `config.yaml`.

## Good to know

- Meta allows one DM per comment, within 7 days. After that you can only message people within 24 hours of their last message. The bot follows both rules.
- Only links in `config.yaml` can be sent. Any other web address the AI writes is removed.
- Followers can type STOP to turn the bot off for themselves. The first automatic DM says it is automatic; some places require that by law.
- DMs and comments that need an AI answer are sent to Anthropic's API.
- Turn off other auto-DM tools (ManyChat and similar), or people will get two replies.
- The token is renewed automatically while the bot runs live.

## Tests

`pip install pytest && python -m pytest`
