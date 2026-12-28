import json,random,collections
s={x["ticker"]:x for x in json.load(open("series.json"))["series"]}
R=json.load(open("res_ck.json"));R.update({k:v for k,v in json.load(open("res2.json")).items() if v[1] in("yes","no")})
rows={}
for t in json.load(open("trades.json"))+json.load(open("trades2.json")):
    if t["ticker"].startswith("KXMVE"):continue
    y=float(t["yes_price_dollars"]);n=1-y if 0 else float(t["no_price_dollars"]);side="yes" if y>n else "no";p=max(y,n);r=R.get(t["ticker"])
    if p<.90 or p>=.995 or not r or r[1] not in("yes","no"):continue
    x=s.get(t["ticker"].split("-")[0],{});role="taker" if t["taker_side"]==side else "maker"
    fee=(.07 if role=="taker" else .0175 if "maker" in x.get("fee_type","") else 0)*p*(1-p)*(x.get("fee_multiplier") if x.get("fee_multiplier") is not None else 1)
    rows[(t["ticker"],role,round(p,2))]=(x.get("category","?"),role,p,r[1]==side,r[0],fee)
random.seed(1)
def rep(n,f):
    a=[r for r in rows.values() if f(r)];g=collections.defaultdict(lambda:[0,0])
    for r in a:g[r[4]][0]+=r[3]-r[2]-r[5];g[r[4]][1]+=r[2]
    L=list(g.values());e=sum(x for x,_ in L)/sum(y for _,y in L);b=sorted((lambda q:sum(x for x,_ in q)/sum(y for _,y in q))(random.choices(L,k=len(L))) for _ in range(500))
    print(f"{n:34s} obs={len(a)} events={len(L)} price={sum(r[2] for r in a)/len(a):.3f} win={sum(r[3] for r in a)/len(a):.4f} losses={sum(not r[3] for r in a)} ROI={e*100:+.2f} [{b[12]*100:+.2f},{b[487]*100:+.2f}]")
for ro in("taker","maker"):
    for lo,hi in((.9,.95),(.95,.995)):
        rep(f"{ro} {lo} all",lambda r:r[1]==ro and lo<=r[2]<hi)
        for c in("Sports","Crypto","Commodities","Climate and Weather"):rep(f"{ro} {lo} {c}",lambda r:r[1]==ro and lo<=r[2]<hi and r[0]==c)
        rep(f"{ro} {lo} slow news",lambda r:r[1]==ro and lo<=r[2]<hi and r[0] not in("Sports","Crypto","Commodities","Climate and Weather"))
