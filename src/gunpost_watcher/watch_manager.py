import asyncio
from .scraper import fetch_html, parse_ads

async def check_watch(url: str, seen: set):
    html = await asyncio.to_thread(fetch_html, url)
    ads = parse_ads(html)
    return [a for a in ads if a.key and a.key not in seen]

def chunk(lst,n):
    for i in range(0,len(lst),n):
        yield lst[i:i+n]
