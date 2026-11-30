#!/usr/bin/env python3
"""Upload every video in out/ (with its .json) to the Baby Math YouTube channel.
Needs env YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Skips titles already on the channel."""
import os, sys, json, glob, datetime as dt, urllib.request, urllib.parse, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
API = "https://www.googleapis.com/youtube/v3/"

def call(method, url, token=None, body=None, headers=None, raw=False):
    h = dict(headers or {})
    if token: h["Authorization"] = "Bearer " + token
    data = body
    if body is not None and not isinstance(body, (bytes, bytearray)) and not hasattr(body, "read"):
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json; charset=UTF-8"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=900) as r:
        if raw: return r
        txt = r.read().decode()
        return json.loads(txt) if txt else {}

def err_reason(e):
    try:
        j = json.loads(e.read().decode()); return j["error"]["errors"][0].get("reason", ""), j["error"].get("message", "")
    except Exception:
        return "", str(e)

def access_token():
    body = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"].strip(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
                                   "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip(), "grant_type": "refresh_token"}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())["access_token"]

def existing_titles(token):
    ch = call("GET", API + "channels?part=contentDetails,snippet&mine=true", token)["items"][0]
    print("Channel:", ch["snippet"]["title"], flush=True)
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    titles, page = set(), ""
    for _ in range(10):
        r = call("GET", API + f"playlistItems?part=snippet&maxResults=50&playlistId={pl}" + (f"&pageToken={page}" if page else ""), token)
        titles.update(i["snippet"]["title"] for i in r.get("items", []))
        page = r.get("nextPageToken", "")
        if not page: break
    return titles

_playlists = None
def playlist_id(title, token):
    global _playlists
    if _playlists is None:
        _playlists, page = {}, ""
        while True:
            r = call("GET", API + "playlists?part=snippet&mine=true&maxResults=50" + (f"&pageToken={page}" if page else ""), token)
            for p in r.get("items", []): _playlists[p["snippet"]["title"]] = p["id"]
            page = r.get("nextPageToken", "")
            if not page: break
    if title not in _playlists:
        r = call("POST", API + "playlists?part=snippet,status", token,
                 {"snippet": {"title": title, "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}})
        _playlists[title] = r["id"]; print("  created playlist", title, flush=True)
    return _playlists[title]

def upload(js, token):
    with open(js, encoding="utf-8") as f: m = json.load(f)
    video = js[:-5] + ".mp4"
    when = dt.datetime.fromisoformat(m["publishAt"])
    status = {"selfDeclaredMadeForKids": True}
    if when - dt.datetime.now(dt.timezone.utc) > dt.timedelta(minutes=20):
        status.update(privacyStatus="private", publishAt=when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    else:
        status.update(privacyStatus="public")
    body = {"snippet": {"title": m["title"], "description": m["description"], "tags": m.get("tags", []),
                        "categoryId": m.get("categoryId", "27"), "defaultLanguage": m.get("defaultLanguage", "en")},
            "status": status}
    size = os.path.getsize(video)
    r = call("POST", "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", token, body,
             {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}, raw=True)
    session = r.headers["Location"]
    with open(video, "rb") as f:
        res = call("PUT", session, token, f, {"Content-Type": "video/mp4", "Content-Length": str(size)})
    vid = res["id"]
    print(f"  uploaded {vid}  {status['privacyStatus']}  {m['title']}", flush=True)
    if m.get("playlist"):
        try:
            call("POST", API + "playlistItems?part=snippet", token,
                 {"snippet": {"playlistId": playlist_id(m["playlist"], token), "resourceId": {"kind": "youtube#video", "videoId": vid}}})
        except urllib.error.HTTPError as e:
            print("  playlist step failed:", err_reason(e), flush=True)

def main():
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k, "").strip()]
    if missing:
        print("STOPPED: these repository secrets are empty or missing:", ", ".join(missing), flush=True); sys.exit(1)
    if not glob.glob(os.path.join(OUT, "*.json")):
        print("Nothing was rendered, so there is nothing to upload.", flush=True); sys.exit(1)
    try:
        token = access_token()
    except urllib.error.HTTPError as e:
        print("STOPPED: Google refused the login values:", e.read().decode()[:300], flush=True); sys.exit(1)
    have = existing_titles(token)
    files = sorted(glob.glob(os.path.join(OUT, "*.json")))
    done = skipped = failed = 0
    for js in files:
        with open(js, encoding="utf-8") as f: title = json.load(f)["title"]
        if title in have:
            skipped += 1; print("already on channel:", title, flush=True); continue
        try:
            upload(js, token); done += 1
        except urllib.error.HTTPError as e:
            reason, msg = err_reason(e); failed += 1
            print(f"FAILED {os.path.basename(js)}: {reason} {msg}", flush=True)
            if reason in ("uploadLimitExceeded", "quotaExceeded"):
                print("YouTube daily limit reached. The next run retries what is missing.", flush=True); break
    print(f"Finished: {done} uploaded, {skipped} already there, {failed} failed.", flush=True)
    sys.exit(1 if failed and not done and not skipped else 0)

if __name__ == "__main__":
    main()
