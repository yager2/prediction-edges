import json,time
exec(open("conf1.py").read().split("random.seed(4242)")[0])
T=json.load(open("trades2.json"));tk=sorted({t["ticker"] for t in T});R={}
for i in range(0,len(tk),100):
    for m in get("markets",tickers=",".join(tk[i:i+100]),limit=100).get("markets",[]):R[m["ticker"]]=[m["event_ticker"],m.get("result"),m["status"],m["close_time"]]
json.dump(R,open("res2.json","w"));print("res2",len(tk),len(R))
s=open("an.py").read().replace("res_ck.json","res2.json").replace('open("trades.json")','open("trades2.json")').replace("most_common(14)","most_common(9)")
exec(s)
