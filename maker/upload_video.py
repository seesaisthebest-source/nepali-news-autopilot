import argparse, glob, json, os, sys, datetime as dt
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

NPT = dt.timezone(dt.timedelta(hours=5, minutes=45))

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="out")
ap.add_argument("--at", default="")
a = ap.parse_args()

videos = sorted(glob.glob(os.path.join(a.dir, "*.mp4")))
if not videos:
    sys.exit("mp4 bhetiyena")
video = videos[0]
meta_path = video[:-4] + ".meta.json"
meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}

status = {"selfDeclaredMadeForKids": False}
if a.at.strip():
    h, m = [int(x) for x in a.at.strip().split(":")]
    now = dt.datetime.now(NPT)
    when = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if when <= now + dt.timedelta(minutes=15):
        when += dt.timedelta(days=1)
    status["privacyStatus"] = "private"
    status["publishAt"] = when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("Schedule:", when.strftime("%Y-%m-%d %H:%M"), "NPT")
else:
    status["privacyStatus"] = "public"

creds = Credentials(
    None,
    refresh_token=os.environ["GOOGLE_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    scopes=["https://www.googleapis.com/auth/youtube.upload"],
)
creds.refresh(Request())
yt = build("youtube", "v3", credentials=creds)

body = {
    "snippet": {
        "title": meta.get("title", os.path.basename(video))[:100],
        "description": meta.get("description", "")[:4900],
        "tags": meta.get("tags", []),
        "categoryId": "22",
    },
    "status": status,
}
try:
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video, chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
except HttpError as e:
    sys.exit(f"YouTube error: {e.status_code} {e.content.decode('utf-8', 'ignore')[:500]}")
print("UPLOADED: https://youtube.com/watch?v=" + resp["id"])
