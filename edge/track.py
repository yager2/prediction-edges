"""Hourly: log review counts and prices, compute fair prices, log paper trades, settle them."""
import csv
import datetime as dt
import json
import pathlib
import sys

from . import model, sources as src

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
F = {
    "reviews": ["time", "event", "title", "close", "hours_left", "fresh", "rotten", "shown", "slug"],
    "prices": ["time", "ticker", "event", "strike", "hours_left", "bid", "bid_size", "ask", "ask_size", "fair_yes"],
    "paper": ["time", "strategy", "ticker", "event", "side", "price", "size_offered", "fair", "hours_left",
              "fresh", "rotten", "result", "pnl"],
}


def read(name):
    p = DATA / f"{name}.csv"
    return list(csv.DictReader(p.open())) if p.exists() else []


def write(name, rows, mode="a"):
    p = DATA / f"{name}.csv"
    new = mode == "w" or not p.exists()
    with p.open(mode, newline="") as f:
        w = csv.DictWriter(f, F[name], lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def growth(rows, hours, now):
    """One growth share per finished movie, from its snapshot nearest this horizon (within 25% or 2h)."""
    films = {}
    for r in rows:
        if src.ts(r["close"]) <= now:
            films.setdefault(r["event"], []).append((float(r["hours_left"]), int(r["fresh"]) + int(r["rotten"])))
    out = []
    for snaps in films.values():
        end = min(snaps)                       # last reading before close
        near = min(snaps, key=lambda s: abs(s[0] - hours))
        if end[0] <= 2 and near[1] >= model.MIN_REVIEWS and abs(near[0] - hours) <= max(2, hours * .25):
            out.append(max(0, end[1] - near[1]) / near[1])
    return out


def signals(m, side_rows, hours):
    """Paper rules, fixed in advance. Each fires at most once per contract side."""
    bid, ask, fair = m
    if not (0 < bid < ask < 1) or ask - bid > .05 + 1e-9:
        return
    for side, price, size, f in side_rows:
        if hours <= 24 and .90 - 1e-9 <= price <= .98 + 1e-9:
            yield "late_favorite", side, price, size, f
        if f is not None and f - price - model.fee(price) >= .05:
            yield "model_edge", side, price, size, f


def settle(paper):
    changed = False
    for r in paper:
        if r["result"]:
            continue
        try:
            res = src.kalshi("markets/" + r["ticker"])["market"].get("result")
        except Exception as e:
            print("settle", r["ticker"], e, file=sys.stderr)
            continue
        if res in ("yes", "no"):
            p = float(r["price"])
            r["result"] = "won" if res == r["side"] else "lost"
            r["pnl"] = round((res == r["side"]) - p - model.fee(p), 4)
            changed = True
    return changed


def main():
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    DATA.mkdir(exist_ok=True)
    slugs_file = ROOT / "config" / "slugs.json"
    slugs = json.loads(slugs_file.read_text())
    history = read("reviews")
    paper = read("paper")
    if settle(paper):
        write("paper", paper, "w")
    done = {(r["strategy"], r["ticker"], r["side"]) for r in paper}
    events = {}
    for m in src.open_markets():
        if now < src.ts(m["close_time"]) <= now + dt.timedelta(days=14) and m.get("floor_strike") is not None:
            events.setdefault(m["event_ticker"], []).append(m)
    failed = 0
    for ev, ms in sorted(events.items()):
        close = src.ts(ms[0]["close_time"])
        hours = (close - now).total_seconds() / 3600
        title = src.film_title(ms[0])
        page, slug = None, slugs.get(ev)
        try:
            for s in [slug] if slug else src.slug_guesses(title, close.year):
                page = src.rt_page(s)
                if page and (slug or src.right_film(page, close)):
                    slug = slugs[ev] = s
                    break
                page = None
        except Exception as e:
            print("review page", ev, e, file=sys.stderr)
            page = None
        fair, fr, ro = {}, "", ""
        if page:
            fr, ro = page["fresh"], page["rotten"]
            write("reviews", [dict(time=stamp, event=ev, title=title, close=ms[0]["close_time"], hours_left=round(hours, 2),
                                   fresh=fr, rotten=ro, shown=page["shown"], slug=slug)])
            fair = model.fair_yes(fr, ro, [m["floor_strike"] for m in ms], hours, growth(history, hours, now))
        else:
            failed += 1
            print(f"::warning::no review page for {ev} ({title}); add it to config/slugs.json")
        prices, trades = [], []
        for m in sorted(ms, key=lambda m: m["floor_strike"]):
            bid, ask = float(m["yes_bid_dollars"]), float(m["yes_ask_dollars"])
            bs, az = float(m["yes_bid_size_fp"]), float(m["yes_ask_size_fp"])
            f = fair.get(m["floor_strike"])
            prices.append(dict(time=stamp, ticker=m["ticker"], event=ev, strike=m["floor_strike"], hours_left=round(hours, 2),
                               bid=bid, bid_size=bs, ask=ask, ask_size=az, fair_yes="" if f is None else round(f, 4)))
            sides = [("yes", ask, az, f), ("no", round(1 - bid, 4), bs, None if f is None else 1 - f)]
            for strat, side, p, size, fv in signals((bid, ask, f), sides, hours):
                if (strat, m["ticker"], side) not in done:
                    trades.append(dict(time=stamp, strategy=strat, ticker=m["ticker"], event=ev, side=side, price=p,
                                       size_offered=size, fair="" if fv is None else round(fv, 4), hours_left=round(hours, 2),
                                       fresh=fr, rotten=ro, result="", pnl=""))
        write("prices", prices)
        if trades:
            write("paper", trades)
        print(f"{ev} {title}: {hours:.1f}h left, {fr} fresh {ro} rotten, {len(prices)} strikes, {len(trades)} new paper trades")
    slugs_file.write_text(json.dumps(slugs, indent=1, sort_keys=True) + "\n")
    if events and failed == len(events):
        sys.exit("No review pages loaded: Rotten Tomatoes may be blocking this machine. Prices were still saved.")


if __name__ == "__main__":
    main()
