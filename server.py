import hashlib
import hmac
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from agent_runtime import RuntimeAgent
from build_pipeline import CodingAgent


ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
runtime_agent = RuntimeAgent()
coding_agent = CodingAgent()


def load_dotenv():
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_dotenv()

APP_USERNAME = os.getenv("APP_USERNAME", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "change-me")
APP_SECRET = os.getenv("APP_SECRET", "local-development-secret")
COOKIE_NAME = "twinpilot_session"
SESSION_LIFETIME_SECONDS = 8 * 60 * 60


def create_session_cookie():
    expires = int(time.time()) + SESSION_LIFETIME_SECONDS
    payload = f"authenticated:{expires}"
    signature = hmac.new(APP_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def valid_session_cookie(cookie_header):
    if not cookie_header:
        return False
    cookies = {}
    for item in cookie_header.split(";"):
        if "=" in item:
            key, value = item.strip().split("=", 1)
            cookies[key] = value
    value = cookies.get(COOKIE_NAME)
    if not value or "." not in value:
        return False
    payload, signature = value.rsplit(".", 1)
    expected = hmac.new(APP_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return False
    try:
        prefix, expires = payload.rsplit(":", 1)
        return prefix == "authenticated" and int(expires) > int(time.time())
    except ValueError:
        return False


def credentials_match(username, password):
    return (
        hmac.compare_digest(username, APP_USERNAME)
        and hmac.compare_digest(password, APP_PASSWORD)
    )


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status: int, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, status: int, content: str, headers=None):
        data = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if headers:
            for key, value in headers:
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def is_authenticated(self):
        return valid_session_cookie(self.headers.get("Cookie"))

    def require_auth(self, for_api=False):
        if self.is_authenticated():
            return True
        if for_api:
            self.send_json(401, {"error": "Authentication required"})
        else:
            self.send_response(303)
            self.send_header("Location", "/login")
            self.end_headers()
        return False

    def login_page(self, error=""):
        message = f'<p class="error">{error}</p>' if error else ""
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sign in | TwinPilot</title><style>
body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#f4efdf;
color:#1d2940;font-family:Segoe UI,Arial,sans-serif}}
.login{{width:min(380px,calc(100% - 40px));padding:32px;border:1px solid #b89a62;
background:#fffdf7;box-shadow:8px 8px 0 #d7c49c}}
h1{{font-family:Georgia,serif;margin:0 0 8px}}p{{color:#69705f}}
label{{display:block;margin-top:14px;font-weight:700}}input{{width:100%;padding:12px;
margin-top:6px;border:1px solid #9ba09a;box-sizing:border-box}}
button{{width:100%;margin-top:18px;padding:12px;border:0;background:#1d2940;
color:white;font-weight:700;cursor:pointer}}.error{{color:#a64f3c}}
</style></head><body><form class="login" method="post" action="/login">
<h1>TwinPilot</h1><p>Sign in to access the agent platform.</p>{message}
<label for="username">Username</label><input id="username" name="username" autocomplete="username" required>
<label for="password">Password</label><input id="password" name="password" type="password" autocomplete="current-password" required>
<button type="submit">Sign in</button></form></body></html>"""

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(200, {"status": "healthy", "mode": "runtime"})
            return
        if path == "/login":
            if self.is_authenticated():
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
            else:
                self.send_html(200, self.login_page())
            return
        if path == "/logout":
            self.send_html(303, "", [
                ("Location", "/login"),
                ("Set-Cookie", f"{COOKIE_NAME}=; Path=/; HttpOnly; Max-Age=0; SameSite=Lax"),
            ])
            return
        if path == "/api/tools":
            if not self.require_auth(for_api=True):
                return
            self.send_json(200, {
                "tools": [
                    {"name": "search_knowledge", "kind": "knowledge"},
                    {"name": "create_ticket", "kind": "action"},
                    {"name": "list_sales", "kind": "enterprise-api"},
                ]
            })
            return

        if path == "/" and not self.require_auth():
            return

        relative = "index.html" if path == "/" else path.lstrip("/")
        file_path = (STATIC / relative).resolve()
        if STATIC not in file_path.parents or not file_path.is_file():
            self.send_json(404, {"error": "Not found"})
            return
        content = file_path.read_bytes()
        content_types = {
            ".html": "text/html",
            ".css": "text/css",
            ".js": "application/javascript",
            ".json": "application/json",
            ".svg": "image/svg+xml",
        }
        content_type = content_types.get(file_path.suffix, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/login":
            length = int(self.headers.get("Content-Length", "0"))
            form = parse_qs(self.rfile.read(length).decode("utf-8"))
            username = form.get("username", [""])[0]
            password = form.get("password", [""])[0]
            if credentials_match(username, password):
                cookie = create_session_cookie()
                secure = "Secure" if os.getenv("COOKIE_SECURE", "false").lower() == "true" else ""
                attributes = ["Path=/", "HttpOnly", "SameSite=Lax", f"Max-Age={SESSION_LIFETIME_SECONDS}", secure]
                self.send_html(303, "", [
                    ("Location", "/"),
                    ("Set-Cookie", f"{COOKIE_NAME}={cookie}; " + "; ".join(a for a in attributes if a)),
                ])
            else:
                self.send_html(401, self.login_page("Invalid username or password."))
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, ValueError):
            self.send_json(400, {"error": "Invalid JSON"})
            return

        if path == "/api/chat":
            if not self.require_auth(for_api=True):
                return
            message = str(payload.get("message", "")).strip()
            if not message:
                self.send_json(400, {"error": "message is required"})
                return
            channel = str(payload.get("channel", "Web"))
            self.send_json(200, runtime_agent.handle(message, channel))
            return

        if path == "/api/build":
            if not self.require_auth(for_api=True):
                return
            requirement = str(payload.get("requirement", "")).strip()
            if not requirement:
                self.send_json(400, {"error": "requirement is required"})
                return
            self.send_json(200, coding_agent.build(requirement))
            return

        self.send_json(404, {"error": "Not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def log_message(self, format, *args):
        print(f"[server] {format % args}")


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    host = "0.0.0.0"
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"TwinPilot Agent Platform running on http://{host}:{port}")
    server.serve_forever()
