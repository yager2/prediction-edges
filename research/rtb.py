import json,collections,random,statistics as S,csv
random.seed(5)
RT=json.load(open("rt_ck.json"));d=json.load(open("rt_markets.json"))
F=[m for m in d.values() if m["ticker"] in RT and m["status"]=="finalized" and m["result"] in("yes","no")]
def boot(L):
    if len(L)<5:return 0,0,0
    est=sum(a for a,_ in L)/sum(b for _,b in L);b=sorted((lambda q:sum(a for a,_ in q)/sum(b for _,b in q))(random.choices(L,k=len(L))) for _ in range(800))
    return est,b[20],b[779]
def med(ms,h):
    pts=[]
    for m in ms:
        x=[r for r in RT[m["ticker"]] if -h*3600-3*3600<=r[0]<=-h*3600 and r[1] is not None and r[2] is not None]
        if x and x[-1][2]-x[-1][1]<=.15:pts.append((m["floor_strike"],(x[-1][1]+x[-1][2])/2))
    pts.sort()
    for a,b in zip(pts,pts[1:]):
        if a[1]>=.5>b[1]:return a[0]+(a[1]-.5)/(a[1]-b[1])*(b[0]-a[0])
ev=collections.defaultdict(list)
for m in F:ev[m["event_ticker"]].append(m)
mids=sorted(m["close_time"] for m in F);cut=mids[len(mids)//2]
def run(hi_h,lo_h,plo,phi,spr=.05,cond=None):
    T=[]
    for m in F:
        c=[r for r in RT[m["ticker"]] if -hi_h*3600<=r[0]<=-lo_h*3600 and r[1] is not None and r[2] is not None and r[2]-r[1]<=spr+1e-9]
        for side in("yes","no"):
            for r in c:
                p=r[2] if side=="yes" else 1-r[1]
                if plo-1e-9<=p<=phi+1e-9:
                    w=m["result"]==side;T.append((m["event_ticker"],m["ticker"],side,round(p,2),w,w-p-.07*p*(1-p),r[0]/3600,m["expiration_value"],m["close_time"]));break
    return T
def show(n,T):
    g=collections.defaultdict(lambda:[0,0])
    for t in T:g[t[0]][0]+=t[5];g[t[0]][1]+=t[3]
    x=boot([tuple(v) for v in g.values()])
    nl=sum(not t[4] for t in T);print(f"{n:34s} films={len(g):3d} bets={len(T):4d} avg={S.mean(t[3] for t in T):.3f} win={1-nl/len(T):.3f} lost bets={nl} lost films={len({t[0] for t in T if not t[4]})} ROI={x[0]*100:+.2f}% CI[{x[1]*100:+.1f},{x[2]*100:+.1f}]")
print("films",len(ev),"cut",cut)
W=[(168,120),(120,96),(96,72),(72,48),(48,24),(24,12),(12,6),(6,1),(24,1)]
for a,b in W:show(f"first touch 90-98c T-{a}..{b}h",run(a,b,.90,.98))
for lo,hi in((.85,.89),(.90,.93),(.94,.96),(.97,.98)):show(f"T-24..1h price {lo}-{hi}",run(24,1,lo,hi))
A=run(24,1,.9,.98);show(" 1st half films",[t for t in A if t[8]<cut]);show(" 2nd half films",[t for t in A if t[8]>=cut])
print([t[1:8] for t in A if not t[4]])
E={}
def fin(ms):
    import re
    for m in ms:
        if re.fullmatch(r"\d+(\.0+)?%?",m["expiration_value"].strip()):return float(m["expiration_value"].strip().strip("%"))
for h in(144,120,96,72,60,48,36,24,12,6):
    e=[]
    for k,ms in ev.items():
        q=med(ms,h)
        if q is not None:V=fin(ms);e.append(V-(q+.5)) if V is not None else None
    a=sorted(abs(x) for x in e);E[h]=dict(n=len(e),mean=round(S.mean(e),2),p50=round(S.median(a),1),p90=round(a[int(.9*len(a))],1),p95=round(a[int(.95*len(a))],1),max=round(a[-1],1));print(h,E[h])
json.dump(E,open("drift.json","w"))
v=[]
for m in F:
    for r in RT[m["ticker"]]:pass
A=run(24,1,.9,.98)
idx={(m["ticker"]):m for m in F}
for t in A:
    c=[r for r in RT[t[1]] if t[6]*3600<=r[0]<=0];v.append(sum((r[3] or 0) for r in c))
v.sort();print("contracts traded in strike from signal to close: p25/50/75",[round(v[int(q*len(v))]) for q in(.25,.5,.75)],"none",sum(x==0 for x in v))
for sp in(.01,.02,.03,.05):show(f"24-1h spread<={sp}",run(24,1,.9,.98,sp))
json.dump([list(t) for t in A],open("rt_trades.json","w"))
w=csv.writer(open("rt_bets.csv","w"));w.writerow("event,ticker,side,ask,won,net_pnl_per_contract,hours_to_close,final_score,close_time".split(","));w.writerows(A)
