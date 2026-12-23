"""Small client for Meta's official Instagram API (Instagram Login)."""
import requests

BASE = "https://graph.instagram.com"
VERSION = "v24.0"
MAX_BYTES = 1000  # Meta's limit per message. Telugu uses 3 bytes per letter.
# Graph API codes for temporary trouble and rate limits.
RETRY_CODES = {1, 2, 4, 17, 32, 341, 368, 613}


class InstagramError(Exception):
    """retry=True: definitely not sent, worth another try later."""

    def __init__(self, message, retry=False, bad_token=False):
        super().__init__(message)
        self.retry = retry
        self.bad_token = bad_token


class Instagram:
    def __init__(self, token):
        self.token = token
        self.user_id = self.username = None

    def _call(self, method, path, **kwargs):
        url = f"{BASE}/{VERSION}/{path}"
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            r = requests.request(method, url, headers=headers, timeout=30, **kwargs)
        except requests.ConnectTimeout as e:
            raise InstagramError("could not reach Instagram", retry=True) from e
        except requests.RequestException as e:
            # A send may have gone through before the line dropped: don't repeat it.
            raise InstagramError(f"connection problem ({type(e).__name__})",
                                 retry=method == "GET") from e
        try:
            data = r.json()
        except ValueError:
            data = {}
        if r.ok and "error" not in data:
            return data
        err = data.get("error") or {}
        code = err.get("code")
        raise InstagramError(
            f"{err.get('message', 'HTTP ' + str(r.status_code))} (code {code})",
            retry=code in RETRY_CODES or bool(err.get("is_transient"))
            or r.status_code == 429,
            bad_token=code == 190,
        )

    def _pages(self, path, params, max_items):
        items = []
        while len(items) < max_items:
            data = self._call("GET", path, params=params)
            items += data.get("data", [])
            paging = data.get("paging") or {}
            after = (paging.get("cursors") or {}).get("after")
            if not paging.get("next") or not after:
                break
            params = {**params, "after": after}
        return items[:max_items]

    def login(self):
        me = self._call("GET", "me", params={"fields": "user_id,username"})
        self.user_id, self.username = str(me["user_id"]), me["username"]
        return self.username

    def refresh_token(self):
        """Tokens last 60 days; this gives a fresh 60 days."""
        try:
            r = requests.get(f"{BASE}/refresh_access_token", timeout=30, params={
                "grant_type": "ig_refresh_token", "access_token": self.token})
            self.token = r.json()["access_token"]
        except (requests.RequestException, ValueError, KeyError) as e:
            # The exception text can contain the token, so leave it out.
            raise InstagramError(f"token refresh failed ({type(e).__name__})") from None
        return self.token

    def posts(self, limit):
        return self._pages("me/media", {
            "fields": "id,caption,permalink,comments_count", "limit": 25}, limit)

    def comments(self, post_id, limit=500):
        return self._pages(f"{post_id}/comments", {
            "fields": "id,text,timestamp,username,from,replies{text,username,from}",
            "limit": 50}, limit)

    def conversations(self, limit=50):
        return self._pages("me/conversations", {
            "platform": "instagram", "fields": "id,updated_time", "limit": 25}, limit)

    def messages(self, conversation_id):
        """The latest messages, oldest first."""
        data = self._call("GET", conversation_id, params={
            "fields": "messages.limit(20){id,created_time,from,message}"})
        found = (data.get("messages") or {}).get("data", [])
        return sorted(found, key=lambda m: m["created_time"])

    def private_reply(self, comment_id, text):
        """DM someone because of their comment: one per comment, within 7 days."""
        return self._send({"comment_id": comment_id}, text)

    def send_dm(self, user_id, text):
        """Only allowed within 24 hours of the person's last message."""
        return self._send({"id": user_id}, text)

    def _send(self, recipient, text):
        return self._call("POST", f"{self.user_id}/messages",
                          json={"recipient": recipient, "message": {"text": text}})

    def reply_to_comment(self, comment_id, text):
        return self._call("POST", f"{comment_id}/replies", data={"message": text})
