from k import *
import random,collections
random.seed(7)
import datetime as D
end=int(D.datetime(2026,12,22,tzinfo=D.timezone.utc).timestamp());start=int(D.datetime(2026,11,9,tzinfo=D.timezone.utc).timestamp())
T=[]
r=get("markets/trades",limit=2,min_ts=end-60,max_ts=end);print(json.dumps(r)[:700])
for i in range(260):
    t0=random.randint(start,end)
    r=get("markets/trades",limit=1000,min_ts=t0,max_ts=t0+20)
    T+=r.get("trades",[])
json.dump(T,open("trades.json","w"));print(len(T),len({t["ticker"] for t in T}))
