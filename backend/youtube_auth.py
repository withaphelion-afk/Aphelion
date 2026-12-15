"""One-time YouTube authorisation → prints YOUTUBE_REFRESH_TOKEN.

1. Google Cloud console → new project → enable "YouTube Data API v3".
2. OAuth consent screen: External, add yourself as a test user.
3. Credentials → Create OAuth client ID → "Desktop app". Copy id + secret.
4. YOUTUBE_CLIENT_ID=... YOUTUBE_CLIENT_SECRET=... python -m backend.youtube_auth
   A browser opens; pick the channel; the refresh token is printed. Put all three in .env.
"""
import http.server, os, secrets, sys, threading, urllib.parse, webbrowser
import requests

SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"


def main():
    cid, secret = os.environ.get("YOUTUBE_CLIENT_ID"), os.environ.get("YOUTUBE_CLIENT_SECRET")
    if not (cid and secret):
        sys.exit("Set YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET first (see this file's docstring).")
    state, got = secrets.token_urlsafe(16), {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state:
                got["code"] = q.get("code", [""])[0]
            self.send_response(200); self.end_headers()
            self.wfile.write(b"Done - you can close this tab.")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPES,
        "access_type": "offline", "prompt": "consent", "state": state})
    print("Opening:", url)
    webbrowser.open(url)
    t = threading.Thread(target=srv.handle_request); t.start(); t.join(timeout=300)
    if not got.get("code"):
        sys.exit("No authorisation code received.")
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "code": got["code"], "client_id": cid, "client_secret": secret, "redirect_uri": redirect, "grant_type": "authorization_code"}, timeout=30)
    r.raise_for_status()
    print("\nAdd to .env:\nYOUTUBE_REFRESH_TOKEN=" + r.json()["refresh_token"])


if __name__ == "__main__":
    main()
