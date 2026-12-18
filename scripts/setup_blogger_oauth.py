"""One-time Google OAuth helper to generate BLOGGER_REFRESH_TOKEN for GitHub Actions."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
import os
import webbrowser
import requests

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
BUDGET_ENV = Path(r"C:\Users\ADILA\.gemini\antigravity\scratch\budget-parivar\.env")
BLOG_ID = "5973367647348195873"
SCOPES = ["https://www.googleapis.com/auth/blogger"]


def _read_env_map(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _save_env_map(path: Path, updates: dict[str, str]) -> None:
    existing = _read_env_map(path)
    existing.update(updates)
    lines = [f"{k}={v}" for k, v in existing.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    local_env = _read_env_map(ENV_PATH)
    fallback_env = _read_env_map(BUDGET_ENV)

    client_id = (
        os.getenv("BLOGGER_CLIENT_ID")
        or local_env.get("BLOGGER_CLIENT_ID")
        or fallback_env.get("GOOGLE_CLIENT_ID")
        or ""
    ).strip()
    client_secret = (
        os.getenv("BLOGGER_CLIENT_SECRET")
        or local_env.get("BLOGGER_CLIENT_SECRET")
        or fallback_env.get("GOOGLE_CLIENT_SECRET")
        or ""
    ).strip()

    if not client_id:
        client_id = input("Paste Google OAuth Client ID: ").strip()
    if not client_secret:
        client_secret = input("Paste Google OAuth Client Secret: ").strip()

    if not client_id or not client_secret:
        raise SystemExit("Client ID and Client Secret are required.")

    auth_code = {"code": ""}

    class CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            qs = parse_qs(urlparse(self.path).query)
            auth_code["code"] = qs.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                b"<h2>BoardSetuHub Blogger OAuth Complete!</h2><p>You can close this tab and return to terminal.</p>"
            )

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), CallbackHandler)
    redirect_uri = f"http://127.0.0.1:{server.server_port}"
    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "access_type": "offline",
            "prompt": "consent",
        }
    )
    auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{params}"
    print("Opening browser for Google Blogger OAuth consent (sign in with adilakola@gmail.com)...")
    print("AUTH_URL:", auth_url, flush=True)
    webbrowser.open(auth_url)
    server.handle_request()
    server.server_close()

    code = auth_code["code"]
    if not code:
        raise SystemExit("No authorization code received.")

    tok = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20,
    ).json()

    refresh_token = tok.get("refresh_token", "")
    access_token = tok.get("access_token", "")
    if not refresh_token or not access_token:
        raise SystemExit(f"OAuth token exchange failed: {tok}")

    _save_env_map(
        ENV_PATH,
        {
            "BLOGGER_BLOG_ID": BLOG_ID,
            "BLOGGER_CLIENT_ID": client_id,
            "BLOGGER_CLIENT_SECRET": client_secret,
            "BLOGGER_REFRESH_TOKEN": refresh_token,
        },
    )
    print(f"Tokens saved locally to {ENV_PATH} (gitignored).", flush=True)

    blog_check = requests.get(
        f"https://www.googleapis.com/blogger/v3/blogs/{BLOG_ID}",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    if not blog_check.ok:
        raise SystemExit(
            f"Tokens saved, but Blogger API check failed ({blog_check.status_code}). "
            f"Enable 'Blogger API v3' here: https://console.cloud.google.com/apis/library/blogger.googleapis.com | Details: {blog_check.text}"
        )

    blog_name = blog_check.json().get("name", "Unknown")
    print(f"SUCCESS! Verified Blogger blog: {blog_name} (ID: {BLOG_ID})")
    print("Next: Copy BLOGGER_CLIENT_ID, BLOGGER_CLIENT_SECRET, and BLOGGER_REFRESH_TOKEN from .env into GitHub Repository Secrets.")


if __name__ == "__main__":
    main()
