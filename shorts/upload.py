"""YouTube upload with a scheduled publish time (private + publishAt) and custom thumbnail."""
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def next_slot(cfg, slot="auto", now=None):
    sch = cfg["schedule"]
    tz = ZoneInfo(sch["timezone"])
    now = now or datetime.now(tz)
    lead = timedelta(minutes=sch.get("min_lead_minutes", 20))
    slots = [slot] if slot not in (None, "auto") else sorted(sch["slots"])
    for day in range(0, 3):
        for s in slots:
            hh, mm = map(int, s.split(":"))
            cand = (now + timedelta(days=day)).replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand > now + lead:
                return cand
    raise RuntimeError("no slot found")


def _service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(video_path, thumb_path, meta, cfg, publish_at):
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    yt = _service()
    c = cfg["youtube"]
    status = {"privacyStatus": c["privacy"], "selfDeclaredMadeForKids": c["madeForKids"]}
    if publish_at:
        status["privacyStatus"] = "private"  # required for scheduled publishing
        status["publishAt"] = publish_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    body = {
        "snippet": {"title": meta["title"][:100], "description": meta["description"], "tags": meta.get("tags", []),
                    "categoryId": c["categoryId"], "defaultLanguage": c.get("language", "ne"),
                    "defaultAudioLanguage": c.get("language", "ne")},
        "status": status,
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video_path), chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st:
            print(f"[upload] {int(st.progress() * 100)}%", flush=True)
    vid = resp["id"]
    print(f"[upload] done: https://youtube.com/watch?v={vid}  (publishAt={status.get('publishAt')})")
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path))).execute()
        print("[upload] thumbnail set")
    except HttpError as e:  # channel must be verified for custom thumbnails
        print(f"[upload] thumbnail failed: {e}")
    return vid
