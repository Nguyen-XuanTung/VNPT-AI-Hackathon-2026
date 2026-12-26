"""429 của từng model so với phần ta đã dùng trong phút đồng hồ và trong 60 giây trượt: python r429.py [lọc job]"""
import json,glob,sys,collections,datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
T={"v-flash":80000,"v-swift":66700,"v-pro":53300}; R=[]
for f in glob.glob("kit/jobs/*/*/agent/usage.jsonl"):
    j=f.replace("\\","/").split("/")[2]
    if not j.startswith(("t4-","l4-","v3-2026")): continue
    for l in open(f,encoding="utf-8"):
        r=json.loads(l); t=dt.datetime.fromisoformat(r["ts"]).timestamp(); k=r["model"].split("/")[-1]; R.append((t,t+(r["sec"] or 0),k,r["status"],r.get("prompt") or 0,r.get("completion") or 0,r.get("est") or 0,j,r.get("attempt")))
R.sort(); C=collections.defaultdict(list)
for x in R:
    if x[3]!=429: continue
    t,k=x[0],x[2]; m=t//60
    clock=sum(y[4] for y in R if y[2]==k and y[3]==200 and y[0]//60==m and y[0]<t)+sum(y[5] for y in R if y[2]==k and y[3]==200 and y[1]//60==m and y[1]<t)
    roll=sum(y[4]+y[5] for y in R if y[2]==k and y[3]==200 and t-60<y[1]<t)+sum(y[6] for y in R if y[2]==k and y[0]<t<y[1])
    n=sum(1 for y in R if y[0]//60==m and y[0]<t); nr=sum(1 for y in R if t-60<y[0]<t)
    C[x[7][:9]].append((dt.datetime.fromtimestamp(t).strftime("%d %H:%M:%S"),k,x[6],round(clock/T[k],2),round((clock+x[6])/T[k],2),round((roll+x[6])/T[k],2),n,nr))
for j,v in C.items():
    print(f"== {j}: {len(v)} lần 429 | phút đồng hồ chưa tới 0.6: {sum(x[3]<.6 for x in v)} | trong số đó cửa sổ trượt cũng dưới 0.9: {sum(x[3]<.6 and x[5]<.9 for x in v)}")
    for x in ([y for y in v if y[3]<.6][-12:]): print("  ",*x)
S=collections.Counter(); same=collections.Counter(); wait=[]
bj=collections.defaultdict(list)
for x in R: bj[x[7]].append(x)
for j,v in bj.items():
    for a,b in zip(v,v[1:]):
        if a[3]==429 and b[2]==a[2] and (b[8] or 0)>(a[8] or 0):
            q=int(a[0]%60)//10*10; S[q]+=1
            same[("cùng phút" if b[0]//60==a[0]//60 else "phút sau",min(30,int(b[0]-a[0])//5*5),"được" if b[3]==200 else b[3])]+=1; wait.append(b[0]-a[0])
print("429 theo giây trong phút",sorted(S.items())); print("lần gửi lại kế tiếp:"); [print("  ",*k,n) for k,n in sorted(same.items(),key=str)]
