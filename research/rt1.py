from k import *
a=pages("historical/markets","markets",series_ticker="KXRT",limit=1000)
b=pages("markets","markets",series_ticker="KXRT",limit=1000)
d={m["ticker"]:m for m in a}; d.update({m["ticker"]:m for m in b})
json.dump(d,open("rt_markets.json","w"))
import collections
print(len(a),len(b),len(d),collections.Counter(m["status"] for m in d.values()),len({m["event_ticker"] for m in d.values()}))
c=sorted(m["close_time"] for m in d.values());print(c[0],c[-1])
m=a[0] if a else b[-1];print(json.dumps(m)[:1800])
t=m["ticker"];import datetime as D
ct=int(D.datetime.fromisoformat(m["close_time"].replace("Z","+00:00")).timestamp())
for p in (f"historical/markets/{t}/candlesticks",f"series/KXRT/markets/{t}/candlesticks"):
    print(p,json.dumps(get(p,start_ts=ct-86400,end_ts=ct,period_interval=60))[:900])
