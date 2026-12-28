import json,time,random,urllib.request,urllib.parse,urllib.error,datetime as D
B="https://api.elections.kalshi.com/trade-api/v2/"
def get(p,**q):
    for i in range(80):
        try:return json.load(urllib.request.urlopen(B+p+"?"+urllib.parse.urlencode(q),timeout=20))
        except urllib.error.HTTPError as e:
            if e.code==429 or e.code>=500:time.sleep(.3);continue
            return {}
        except Exception:pass
    return {}
random.seed(4242)
e=int(D.datetime(2026,12,22,tzinfo=D.timezone.utc).timestamp());s=int(D.datetime(2026,11,9,tzinfo=D.timezone.utc).timestamp())
T=[];t0=time.time();n=0
while time.time()-t0<55:
    a=random.randint(s,e);x=get("markets/trades",limit=1000,min_ts=a,max_ts=a+20).get("trades",[]);n+=1
    T+=[t for t in x if not t["ticker"].startswith("KXMVE") and max(float(t["yes_price_dollars"]),float(t["no_price_dollars"]))>=.85]
json.dump(T,open("trades2.json","w"));print(n,len(T),len({t["ticker"] for t in T}))
