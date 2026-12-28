import json,time,urllib.request,urllib.error,urllib.parse
B="https://api.elections.kalshi.com/trade-api/v2/"
def get(p,**q):
    u=B+p+("?"+urllib.parse.urlencode(q) if q else "")
    for i in range(9):
        try:
            time.sleep(0.12)
            return json.load(urllib.request.urlopen(u,timeout=40))
        except urllib.error.HTTPError as e:
            if e.code==429 or e.code>=500: time.sleep(1.0*(i+1)); continue
            return {"error":e.code,"body":e.read()[:200].decode()}
        except Exception as e: time.sleep(2)
    return {"error":"giveup"}
def pages(p,key,**q):
    out=[]
    while True:
        r=get(p,**q)
        if key not in r: print("ERR",p,q,r); break
        out+=r[key] or []
        if not r.get("cursor") or not r[key]: break
        q["cursor"]=r["cursor"]
    return out
