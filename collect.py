import json
import re
import time
from datetime import timedelta
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def clean(value):
    return " ".join(unescape(re.sub("<[^>]+>", " ", value or "")).split())


def fetch(url):
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers={"User-Agent": "GlobalTechRadar/1.0"}), timeout=12) as response:
                data = response.read(4_000_001)
                if len(data) > 4_000_000:
                    raise ValueError("response exceeds size limit")
                return data
        except HTTPError as error:
            if error.code not in (502, 503, 504) or attempt:
                raise
        except (TimeoutError, URLError):
            if attempt:
                raise
        time.sleep(2)


def read(source, today):
    name, group, kind, url = source
    if kind == "repos":
        url += "?sort=stars&per_page=40&q=created:>" + str(today - timedelta(days=30))
    raw = fetch(url)
    if kind == "repos":
        rows = [(x["name"], x["html_url"], x.get("description"), x["stargazers_count"]) for x in json.loads(raw)["items"]]
    elif kind == "hn":
        rows = [(x["title"], x.get("url") or "https://news.ycombinator.com/item?id=" + x["objectID"], "", None) for x in json.loads(raw)["hits"]]
    elif kind == "advisories":
        rows = [(x["summary"], x["html_url"], "", None) for x in json.loads(raw)]
    elif kind == "papers":
        rows = [(x["title"], "https://arxiv.org/abs/" + x["paper"]["id"], x.get("summary"), None) for x in json.loads(raw)]
    else:
        import feedparser
        feed = feedparser.parse(raw)
        if not feed.entries:
            raise ValueError("empty or unreadable feed")
        rows = [(x.get("title",""), x.get("link",""), x.get("summary",""), None) for x in feed.entries]
    for title, link, summary, stars in rows[:60]:
        if title and urlsplit(link).scheme in ("http", "https") and urlsplit(link).hostname:
            yield dict(title=clean(title)[:180], url=link.split("#")[0][:900], summary=clean(summary)[:280],
                       stars=stars, source=name, group=group, day=str(today))

