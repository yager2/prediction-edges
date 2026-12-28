"""Public, read-only sources. No API keys."""
import datetime as dt
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

KALSHI = "https://api.elections.kalshi.com/trade-api/v2/"
RT = "https://www.rottentomatoes.com/m/"


def _open(url, tries=12):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            err = e
        except OSError as e:
            err = e
        time.sleep(min(0.4 * (i + 1), 3))
    raise err


def kalshi(path, **q):
    return json.loads(_open(KALSHI + path + ("?" + urllib.parse.urlencode(q) if q else "")))


def open_markets(series="KXRT"):
    out, cur = [], ""
    while True:
        r = kalshi("markets", series_ticker=series, status="open", limit=200, **({"cursor": cur} if cur else {}))
        out += r["markets"]
        cur = r.get("cursor")
        if not cur or not r["markets"]:
            return out


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def film_title(market):
    m = re.search(r"If (.+?) has a", market["rules_primary"])
    return m[1] if m else None


def slug_guesses(title, year):
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "_", t.replace("&", "and").replace("'", "")).strip("_")
    return [f"{t}_{year}", f"{t}_{year - 1}", t]


def parse_page(html):
    """Exact counts and release date, or None if the page has no critic score block."""
    m = re.search(r'"criticsScore":(\{.*?\})', html)
    if not m:
        return None
    s = json.loads(m[1])
    d = re.search(r'"dateCreated":"(\d{4}-\d\d-\d\d)', html)
    return {"fresh": int(s.get("likedCount") or 0), "rotten": int(s.get("notLikedCount") or 0),
            "shown": s.get("scorePercent", "").strip("%"), "released": d[1] if d else ""}


def rt_page(slug):
    try:
        return parse_page(_open(RT + slug, tries=3))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def right_film(page, close):
    """Reject an older movie with the same name: release must be near the market close."""
    if not page or not page["released"]:
        return False
    gap = (close.date() - dt.date.fromisoformat(page["released"])).days
    return -14 <= gap <= 150
