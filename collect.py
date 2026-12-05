#!/usr/bin/env python3
"""Collects public stats of a YouTube channel and appends them to data.json. Needs env YT_API_KEY."""
import json, os, sys, time, urllib.parse, urllib.request
KEY = os.environ["YT_API_KEY"]
HANDLE = os.environ.get("YT_HANDLE", "doginocz")
API = "https://www.googleapis.com/youtube/v3/"

def get(path, **p):
    p["key"] = KEY
    with urllib.request.urlopen(API + path + "?" + urllib.parse.urlencode(p), timeout=30) as r:
        return json.load(r)

ch = get("channels", part="snippet,statistics,contentDetails", forHandle=HANDLE)["items"][0]
st = ch["statistics"]
now = int(time.time())
try:
    data = json.load(open("data.json"))
except Exception:
    data = {"history": [], "videos": {}}

data["channel"] = {
    "id": ch["id"], "title": ch["snippet"]["title"], "handle": "@" + HANDLE,
    "subs": int(st.get("subscriberCount", 0)), "subsHidden": st.get("hiddenSubscriberCount", False),
    "views": int(st.get("viewCount", 0)), "videos": int(st.get("videoCount", 0)), "t": now,
}
data["history"].append([now, data["channel"]["subs"], data["channel"]["views"], data["channel"]["videos"]])

# latest upload (videos and Shorts both appear in the uploads playlist)
up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
items = get("playlistItems", part="contentDetails", playlistId=up, maxResults=1).get("items", [])
if items:
    vid = items[0]["contentDetails"]["videoId"]
    v = get("videos", part="snippet,statistics,contentDetails", id=vid)["items"][0]
    s, vs = v["snippet"], v["statistics"]
    th = s["thumbnails"]
    data["latest"] = {
        "id": vid, "title": s["title"], "published": s["publishedAt"], "duration": v["contentDetails"]["duration"],
        "thumb": (th.get("medium") or th.get("default"))["url"],
        "views": int(vs.get("viewCount", 0)), "likes": int(vs.get("likeCount", 0)),
        "comments": int(vs.get("commentCount", 0)), "t": now,
    }
    h = data["videos"].setdefault(vid, [])
    h.append([now, data["latest"]["views"], data["latest"]["likes"]])
    data["videos"] = {k: data["videos"][k] for k in list(data["videos"])[-5:]}   # keep the 5 most recent videos

# thin old history: after 120 days keep one point per day
cut = now - 120 * 86400
old = [p for p in data["history"] if p[0] < cut]
new = [p for p in data["history"] if p[0] >= cut]
days = {}
for p in old:
    days[p[0] // 86400] = p
data["history"] = sorted(days.values()) + new
data["history"] = data["history"][-6000:]
json.dump(data, open("data.json", "w"), separators=(",", ":"))
print("subs", data["channel"]["subs"], "points", len(data["history"]))
