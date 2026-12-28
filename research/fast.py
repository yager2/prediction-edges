import json,time,threading,urllib.request,urllib.parse,urllib.error,collections,os,random
import datetime as D
from concurrent.futures import ThreadPoolExecutor
B="https://api.elections.kalshi.com/trade-api/v2/"
lock=threading.Lock();nxt=[0.0];gap=[0.07];st=collections.Counter()
def get(p,**q):
    u=B+p+"?"+urllib.parse.urlencode(q)
    for i in range(25):
        with lock:
            n=max(time.time(),nxt[0]);nxt[0]=n+gap[0]
        time.sleep(max(0,n-time.time()))
        try:
            r=json.load(urllib.request.urlopen(u,timeout=20));st["ok"]+=1
            with lock:gap[0]=max(.03,gap[0]*.98)
            return r
        except urllib.error.HTTPError as e:
            st[e.code]+=1
            if e.code==429:
                with lock:gap[0]=min(.5,gap[0]*1.15);nxt[0]=max(nxt[0],time.time()+.4)
                continue
            if e.code>=500:continue
            return {"err":e.code}
        except Exception:st["net"]+=1
    return {"err":"giveup"}
ts=lambda s:int(D.datetime.fromisoformat(s.replace("Z","+00:00")).timestamp())
f=lambda x:None if x is None else float(x)
def conv(cs,ct):
    g=lambda c,k:f((c.get(k) or {}).get("close_dollars",(c.get(k) or {}).get("close")))
    return [(c["end_period_ts"]-ct,g(c,"yes_bid"),g(c,"yes_ask"),f(c.get("volume_fp",c.get("volume",0)))) for c in cs]
CK=("rt_ck.json","res_ck.json")
RT=json.load(open(CK[0])) if os.path.exists(CK[0]) else {}
RS=json.load(open(CK[1])) if os.path.exists(CK[1]) else {}
d=json.load(open("rt_markets.json"))
F=[m for m in d.values() if m["status"]=="finalized" and m["result"] in("yes","no") and m["ticker"] not in RT]
ev=collections.defaultdict(list)
for m in F:ev[(m["event_ticker"],m["close_time"])].append(m)
jobs=[]
def rec(m):
    r=get(f"series/KXRT/markets/{m['ticker']}/candlesticks",start_ts=ts(m["close_time"])-7*86400,end_ts=ts(m["close_time"]),period_interval=60)
    if "candlesticks" not in r:r=get(f"historical/markets/{m['ticker']}/candlesticks",start_ts=ts(m["close_time"])-7*86400,end_ts=ts(m["close_time"]),period_interval=60)
    if "candlesticks" in r:RT[m["ticker"]]=conv(r["candlesticks"],ts(m["close_time"]))
def bat(ms):
    ct=ts(ms[0]["close_time"])
    r=get("markets/candlesticks",market_tickers=",".join(m["ticker"] for m in ms),start_ts=ct-7*86400,end_ts=ct,period_interval=60)
    got={y["market_ticker"]:y["candlesticks"] for y in r.get("markets",[])}
    for m in ms:
        if got.get(m["ticker"]):RT[m["ticker"]]=conv(got[m["ticker"]],ct)
        else:left.append(m)
left=[]
T=json.load(open("trades.json"))
tk=sorted({t["ticker"] for t in T if max(float(t["yes_price_dollars"]),float(t["no_price_dollars"]))>=.85})
mv=[t for t in tk if t.startswith("KXMVE")];o=[t for t in tk if not t.startswith("KXMVE")]
random.seed(1);random.shuffle(mv);L=[t for t in o+mv[:4000] if t not in RS]
def res(c):
    for m in get("markets",tickers=",".join(c),limit=1000).get("markets",[]):RS[m["ticker"]]=[m["event_ticker"],m.get("result"),m["status"],m["close_time"]]
t0=time.time();END=t0+50
def go(fn,x):
    if time.time()<END:fn(x)
with ThreadPoolExecutor(8) as e:
    list(e.map(lambda x:go(bat,x),ev.values()))
    list(e.map(lambda c:go(res,c),[L[i:i+100] for i in range(0,len(L),100)]))
    list(e.map(lambda m:go(rec,m),left))
json.dump(RT,open(CK[0],"w"));json.dump(RS,open(CK[1],"w"))
print(round(time.time()-t0),dict(st),"gap",round(gap[0],3),"RT",len(RT),"/",1652,"RES",len(RS),"/",len(L)+0)
