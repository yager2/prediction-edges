import json,collections,random,datetime as D
s={x["ticker"]:x for x in json.load(open("series.json"))["series"]}
R=json.load(open("res_ck.json"));T=json.load(open("trades.json"))
mis=0;rows={}
for t in T:
    y=float(t["yes_price_dollars"]);n=float(t["no_price_dollars"]);side="yes" if y>n else "no";p=max(y,n)
    if p<.85 or p>=.995:continue
    r=R.get(t["ticker"])
    if not r or r[1] not in("yes","no"):mis+=1;continue
    ser=t["ticker"].split("-")[0]
    cat="Combos" if ser.startswith("KXMVE") else s.get(ser,{}).get("category","?")
    role="T" if t["taker_side"]==side else "M"
    mult=s.get(ser,{}).get("fee_multiplier",1) or 1
    w=r[1]==side
    hrs=(D.datetime.fromisoformat(r[3].replace("Z","+00:00"))-D.datetime.fromisoformat(t["created_time"].replace("Z","+00:00"))).total_seconds()/3600
    k=(t["ticker"],role,round(p,2))
    rows[k]=(cat,role,p,w,r[0],mult,hrs,ser)   # one row per ticker/role/price
rows=list(rows.values());print("rows",len(rows),"no result",mis)
def rep(name,x):
    if len(x)<40:return
    ev=collections.defaultdict(list)
    for a in x:
        fee=.07*a[2]*(1-a[2])*a[5] if a[1]=="T" else 0
        ev[a[4]].append((a[3]-a[2]-fee,a[2]))
    L=[(sum(z[0] for z in v),sum(z[1] for z in v)) for v in ev.values()]
    est=sum(l[0] for l in L)/sum(l[1] for l in L);b=[]
    for _ in range(300):
        q=random.choices(L,k=len(L));b.append(sum(l[0] for l in q)/sum(l[1] for l in q))
    b.sort();P=sum(a[2] for a in x)/len(x);W=sum(a[3] for a in x)/len(x)
    print(f"{name:42s} n={len(x):6d} ev={len(ev):5d} price={P:.3f} win={W:.3f} ROI={est*100:+.2f}% CI[{b[7]*100:+.2f},{b[292]*100:+.2f}]")
rng=[(.85,.90),(.90,.95),(.95,.98),(.98,.995)]
for ro in "TM":
    for lo,hi in rng:rep(f"ALL ex-combo {ro} {lo}-{hi}",[a for a in rows if a[1]==ro and lo<=a[2]<hi and a[0]!="Combos"])
for c in sorted({a[0] for a in rows}):
    for ro in "TM":rep(f"{c} {ro} .90-.98",[a for a in rows if a[0]==c and a[1]==ro and .9<=a[2]<.98])
print("series");cc=collections.Counter(a[7] for a in rows if .9<=a[2]<.98 and a[0]!="Combos")
for c,_ in cc.most_common(14):
    for ro in "TM":rep(f"{c} {ro}",[a for a in rows if a[7]==c and a[1]==ro and .9<=a[2]<.98])
print("=== groups")
G={"crypto15m":lambda a:a[7].endswith("15M") and a[0]=="Crypto","all 15M":lambda a:a[7].endswith("15M"),"tennis":lambda a:"MATCH" in a[7] and any(x in a[7] for x in("ITF","ATP","WTA")),"esports":lambda a:a[7].startswith("KXESOCCER") or any(x in a[7] for x in("CS2","LOL","VALORANT","DOTA")),"weather":lambda a:a[0].startswith("Climate"),"non-sport non-crypto non-comm":lambda a:a[0] not in("Sports","Crypto","Commodities","Combos"),"combos":lambda a:a[0]=="Combos"}
for g,fn in G.items():
    for ro in "TM":
        for lo,hi in((.9,.98),(.95,.995)):rep(f"{g} {ro} {lo}-{hi}",[a for a in rows if fn(a) and a[1]==ro and lo<=a[2]<hi])
print("=== by hours to close, ex-combo")
for lo,hi in((-99,.25),(.25,1),(1,6),(6,48),(48,1e9)):
    for ro in "TM":rep(f"{lo}-{hi}h {ro}",[a for a in rows if a[0]!="Combos" and a[1]==ro and .9<=a[2]<.98 and lo<=a[6]<hi])
print("=== half split")
import hashlib
for H in(0,1):
    for ro in "TM":rep(f"half{H} {ro} .95-.995",[a for a in rows if a[0]!="Combos" and a[1]==ro and .95<=a[2]<.995 and int(hashlib.md5(a[4].encode()).hexdigest(),16)%2==H])
