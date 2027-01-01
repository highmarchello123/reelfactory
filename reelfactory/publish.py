"""Publishing-Adapter über offizielle APIs. Doku-Stand 2027-01-01.

STATUS: gegen die Dokumentation gebaut, mit KEINEM echten Konto getestet.
Zugangsdaten liegen nur auf diesem PC, mit Windows-DPAPI verschlüsselt.
"""
import base64
import ctypes
import hashlib
import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import config

IG_API = "https://graph.facebook.com/v27.0"


# ---- Verschlüsselte Ablage ----
class _Blob(ctypes.Structure):
    _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]


def _dpapi(data: bytes, encrypt: bool) -> bytes:
    buf = ctypes.create_string_buffer(data, len(data))
    inp, out = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if encrypt else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(inp), None, None, None, None, 1, ctypes.byref(out)):
        raise OSError("DPAPI fehlgeschlagen")
    try:
        return ctypes.string_at(out.p, out.n)
    finally:
        ctypes.windll.kernel32.LocalFree(out.p)


def _store():
    return config.DATA / "credentials.bin"


def load_all():
    return json.loads(_dpapi(_store().read_bytes(), False)) if _store().exists() else {}


def save_account(platform, values):
    data = load_all()
    data.setdefault(platform, {}).update(values)
    config.DATA.mkdir(parents=True, exist_ok=True)
    _store().write_bytes(_dpapi(json.dumps(data).encode(), True))


def account(platform):
    return load_all().get(platform, {})


def configured(platform):
    a = account(platform)
    need = {"youtube": ["client_id", "refresh_token"], "tiktok": ["client_key", "refresh_token"],
            "instagram": ["access_token", "user_id"]}[platform]
    return all(a.get(k) for k in need)


# ---- HTTP ----
class ApiError(RuntimeError):
    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {body[:400]}")
        self.status = status


def request(method, url, headers=None, data=None, form=None, body=None):
    headers = dict(headers or {})
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json; charset=UTF-8"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            raw = r.read()
            return r.status, dict(r.headers), json.loads(raw) if raw[:1] in (b"{", b"[") else {}
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from None


# ---- OAuth (Desktop, Loopback + PKCE) ----
def pkce(platform):
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    # TikTok verlangt laut Doku Hex statt Base64url
    challenge = digest.hex() if platform == "tiktok" else base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge


def _wait_for_code(state, port=8765):
    result = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            if q.get("state") == state:
                result.update(q)
                text = ("Freigabe erhalten. Zurück in ReelFactory zeigt sich, ob die Verbindung geklappt hat."
                        if "code" in q else "Keine Freigabe erhalten.")
            else:
                text = ("Diese Anmeldung gehört zu einem alten Versuch. Bitte alle alten Anmeldefenster schliessen "
                        "und in ReelFactory nochmals auf Verbinden klicken.")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(("ReelFactory: " + text).encode())

        def log_message(self, *a):  # Codes nie ins Log
            pass

    class Srv(HTTPServer):
        allow_reuse_address = False  # Windows liesse sonst zwei Versuche auf demselben Port lauschen

    srv = Srv(("127.0.0.1", port), H)
    srv.timeout = 5
    end = time.time() + 300
    while not result and time.time() < end:
        srv.handle_request()
    srv.server_close()
    if "code" not in result:
        raise RuntimeError("Keine Freigabe erhalten: " + result.get("error", "Zeitüberschreitung"))
    return result["code"]


def connect(platform, client_id, client_secret):
    redirect = "http://127.0.0.1:8765/callback/"
    state = secrets.token_urlsafe(16)
    verifier, challenge = pkce(platform)
    common = {"redirect_uri": redirect, "response_type": "code", "state": state,
              "code_challenge": challenge, "code_challenge_method": "S256"}
    if platform == "youtube":
        url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(
            {**common, "client_id": client_id, "prompt": "consent",
             "scope": "https://www.googleapis.com/auth/youtube.upload"})
        token_url, idkey = "https://oauth2.googleapis.com/token", "client_id"
    elif platform == "tiktok":
        url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode(
            {**common, "client_key": client_id, "scope": "video.upload"})
        token_url, idkey = "https://open.tiktokapis.com/v2/oauth/token/", "client_key"
    else:
        raise ValueError("Instagram: Token und User-ID mit save_account eintragen (siehe README)")
    webbrowser.open(url)
    code = _wait_for_code(state)
    _, _, tok = request("POST", token_url, form={
        idkey: client_id, "client_secret": client_secret, "code": code, "code_verifier": verifier,
        "grant_type": "authorization_code", "redirect_uri": redirect})
    if "refresh_token" not in tok:
        raise RuntimeError("Kein Refresh-Token erhalten")
    save_account(platform, {idkey: client_id, "client_secret": client_secret, "refresh_token": tok["refresh_token"]})


def access_token(platform):
    a = account(platform)
    url, idkey = {"youtube": ("https://oauth2.googleapis.com/token", "client_id"),
                  "tiktok": ("https://open.tiktokapis.com/v2/oauth/token/", "client_key")}[platform]
    _, _, tok = request("POST", url, form={idkey: a[idkey], "client_secret": a.get("client_secret", ""),
                                           "refresh_token": a["refresh_token"], "grant_type": "refresh_token"})
    if tok.get("refresh_token"):  # TikTok ersetzt das Refresh-Token bei jeder Erneuerung
        save_account(platform, {"refresh_token": tok["refresh_token"]})
    return tok["access_token"]


# ---- Uploads: geben {state, remote_id, url} zurück ----
def youtube_upload(video, text, story):
    token = access_token("youtube")
    size = video.stat().st_size
    auth = {"Authorization": "Bearer " + token}
    meta = {"snippet": {"title": text["title"], "description": text["description"], "categoryId": "24"},
            "status": {"privacyStatus": config.load().get("youtube_privacy", "public"),
                       "selfDeclaredMadeForKids": False, "containsSyntheticMedia": False}}
    _, headers, _ = request("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet%2Cstatus",
                            {**auth, "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"}, body=meta)
    session = next(v for k, v in headers.items() if k.lower() == "location")
    _, _, res = request("PUT", session, {**auth, "Content-Type": "video/mp4"}, data=video.read_bytes())
    return {"state": "published", "remote_id": res["id"], "url": f"https://youtube.com/shorts/{res['id']}"}


def tiktok_upload(video, text, story):
    """Lädt als Entwurf in den TikTok-Posteingang; veröffentlicht wird in der App. Caption dort einfügen."""
    token = access_token("tiktok")
    auth = {"Authorization": "Bearer " + token}
    blob = video.read_bytes()
    size = len(blob)
    chunk = size if size <= 64_000_000 else 32_000_000
    count = size // chunk
    _, _, init = request("POST", "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/", auth, body={
        "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}})
    if init.get("error", {}).get("code") != "ok":
        raise RuntimeError(f"TikTok: {init.get('error')}")
    for i in range(count):
        start = i * chunk
        end = size if i == count - 1 else start + chunk
        request("PUT", init["data"]["upload_url"], {"Content-Type": "video/mp4",
                "Content-Range": f"bytes {start}-{end - 1}/{size}"}, data=blob[start:end])
    pid = init["data"]["publish_id"]
    for _ in range(30):
        _, _, st = request("POST", "https://open.tiktokapis.com/v2/post/publish/status/fetch/", auth, body={"publish_id": pid})
        status = st.get("data", {}).get("status")
        if status in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            return {"state": "draft", "remote_id": pid, "url": ""}
        if status == "FAILED":
            raise RuntimeError(f"TikTok: {st['data'].get('fail_reason')}")
        time.sleep(10)
    return {"state": "processing", "remote_id": pid, "url": ""}


def instagram_upload(video, text, story):
    a = account("instagram")
    auth = {"Authorization": "OAuth " + a["access_token"]}
    q = urllib.parse.urlencode({"upload_type": "resumable", "media_type": "REELS", "caption": text["caption"]})
    _, _, c = request("POST", f"{IG_API}/{a['user_id']}/media?{q}", auth)
    blob = video.read_bytes()
    request("POST", c["uri"], {**auth, "offset": "0", "file_size": str(len(blob))}, data=blob)
    for _ in range(10):
        _, _, st = request("GET", f"{IG_API}/{c['id']}?fields=status_code", auth)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram-Verarbeitung fehlgeschlagen")
        time.sleep(30)
    else:
        raise RuntimeError("Instagram braucht zu lange")
    _, _, pub = request("POST", f"{IG_API}/{a['user_id']}/media_publish?creation_id={c['id']}", auth)
    _, _, info = request("GET", f"{IG_API}/{pub['id']}?fields=permalink", auth)
    return {"state": "published", "remote_id": pub["id"], "url": info.get("permalink", "")}


def instagram_insights(media_id):
    a = account("instagram")
    names = {"views": "views", "likes": "likes", "comments": "comments", "shares": "shares", "saved": "saves",
             "ig_reels_avg_watch_time": "avg_watch_s"}
    _, _, res = request("GET", f"{IG_API}/{media_id}/insights?metric={','.join(names)}",
                        {"Authorization": "OAuth " + a["access_token"]})
    out = {}
    for m in res.get("data", []):
        value = m["values"][0]["value"]
        out[names[m["name"]]] = value / 1000 if m["name"] == "ig_reels_avg_watch_time" else value
    return out


ADAPTERS = {"youtube": youtube_upload, "tiktok": tiktok_upload, "instagram": instagram_upload}
