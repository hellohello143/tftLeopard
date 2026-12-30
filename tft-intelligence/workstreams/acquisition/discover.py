#!/usr/bin/env python3
"""Discover metadata only, never playback endpoints. API metadata is a temporary cache, not a distributable dataset."""
import argparse, datetime as dt, json, os, re, sys, time
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from urllib.error import HTTPError

UTC=dt.timezone.utc
def request_json(endpoint,params,headers):
    req=Request(endpoint+"?"+urlencode(params),headers=headers)
    for n in range(3):
        try:
            with urlopen(req,timeout=25) as r:
                raw=r.read(2_000_001)
                if len(raw)>2_000_000:raise ValueError("metadata exceeds bounded API response size")
                return json.loads(raw)
        except HTTPError as e:
            # Never echo a URL containing an API key, headers, or query.
            if e.code in (429,500,502,503,504) and n<2:
                retry=e.headers.get("Retry-After","");reset=e.headers.get("Ratelimit-Reset","")
                delay=int(retry) if retry.isdigit() else (max(1,int(reset)-int(time.time())) if reset.isdigit() else 2**(n+1))
                if delay>30:raise ValueError("rate limit; resume after provider reset") from None
                time.sleep(max(1,delay));continue
            raise ValueError(f"provider HTTP {e.code}; verify quota, credentials and authorization") from None
        except OSError:raise ValueError("provider connection failed; no credential details logged") from None
def discover(provider,selector,pages,api=request_json,now=None):
    if not 1<=pages<=50:raise ValueError("pages 1..50 only")
    if provider=="youtube" and not re.fullmatch("[A-Za-z0-9_-]{3,128}",selector):raise ValueError("provide an actual YouTube playlist ID")
    if provider=="twitch" and not re.fullmatch("[0-9]{1,20}",selector):raise ValueError("provide a Twitch game ID")
    now=now or dt.datetime.now(UTC);expire=now+dt.timedelta(hours=24)
    token=None;seen=set();tokens=set()
    if provider=="youtube":
        key=os.environ.get("YOUTUBE_API_KEY")
        if not key:raise ValueError("set YOUTUBE_API_KEY environment variable")
        base="https://www.googleapis.com/youtube/v3/playlistItems";headers={}
    elif provider=="twitch":
        t=os.environ.get("TWITCH_ACCESS_TOKEN");c=os.environ.get("TWITCH_CLIENT_ID")
        if not (t and c):raise ValueError("set TWITCH_ACCESS_TOKEN and TWITCH_CLIENT_ID environment variables")
        base="https://api.twitch.tv/helix/videos";headers={"Client-Id":c,"Authorization":"Bearer "+t}
    else:raise ValueError("unknown provider")
    for _ in range(pages):
        if provider=="youtube":
            q={"part":"contentDetails","playlistId":selector,"maxResults":50,"key":key}
            if token:q["pageToken"]=token
            obj=api(base,q,headers);rows=[(r.get("contentDetails",{}).get("videoId"),r.get("contentDetails",{}).get("videoPublishedAt")) for r in obj.get("items",[])];token=obj.get("nextPageToken")
        else:
            q={"game_id":selector,"type":"archive","first":100}
            if token:q["after"]=token
            obj=api(base,q,headers);rows=[(r.get("id"),r.get("published_at")) for r in obj.get("data",[]) if r.get("type")=="archive" and r.get("viewable")=="public"];token=obj.get("pagination",{}).get("cursor")
        for v,pub in rows:
            if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]{11}" if provider=="youtube" else r"\d{1,32}",v) or v in seen:continue
            seen.add(v)
            yield {"provider":provider,"native_id":v,"watch_url":("https://www.youtube.com/watch?v=" if provider=="youtube" else "https://www.twitch.tv/videos/")+v,"source_selector":selector,"published_at":pub,"discovered_at":now.isoformat(),"refresh_or_delete_by":expire.isoformat(),"scope":"private_temporary_discovery","rights_status":"unreviewed","data_access":"metadata_only","media_fetched":False,"match_or_completed_game_verified":False}
        if not token or token in tokens:break
        tokens.add(token)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("provider",choices=("youtube","twitch"));p.add_argument("selector",help="YouTube playlist ID or Twitch numeric TFT game ID");p.add_argument("--pages",type=int,default=1)
    a=p.parse_args()
    for record in discover(a.provider,a.selector,a.pages):print(json.dumps(record))
if __name__=="__main__":
    try:main()
    except (ValueError,TypeError,KeyError) as e:sys.exit(str(e))
