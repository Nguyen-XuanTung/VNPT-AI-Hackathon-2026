"""python runs/report4/exp.py   Bảng thử nghiệm B, A+, D, E cho báo cáo và cho chủ dự án, lấy từ bang4.py; ghi vào exp.json (giữ các khóa viết tay)."""
import json,pathlib,subprocess,sys,collections,statistics as st
sys.stdout.reconfigure(encoding="utf-8"); H=pathlib.Path(__file__).parent; C=json.loads(subprocess.run([sys.executable,str(H.parent/"bang4.py"),"json"],capture_output=True,text=True,encoding="utf-8").stdout)
v=lambda a,k=0:f"{a:,.{k}f}".replace(",","·").replace(".",",").replace("·","."); rows=[["Cấu hình","Đạt","Token có trọng số mỗi đề đạt","Giây, trung vị","Token V Flash / V Swift / V Pro"]]
name={"B":"B: V Pro làm hết, không rút gọn","D":"D: V Pro mở đầu, V Swift lái tiếp","E":"E: V Pro lập danh sách, V Swift bấm màn hình","Swift lái":"V Swift lái một mình","Flash lái":"V Flash lái một mình"}
g=lambda c,d:[i for i in C.get(c,[]) if not i["mang"] and i["de"]==d]; m=lambda L:sum(L)/len(L)
rows=[["So với A+ trên cùng đề","Số đề","Tỷ lệ đạt: cấu hình / A+","Token có trọng số mỗi đề: cấu hình / A+","Giây mỗi đề: cấu hình / A+"]]
for c in ("B","D","E","Swift lái","Flash lái"):
    D=sorted({i["de"] for i in C.get(c,[]) if g(c,i["de"]) and g("A+",i["de"])})
    if not D: continue
    f=lambda c,k:m([m([k(i) for i in g(c,d)]) for d in D]); ok=lambda i:i["diem"]==1
    rows.append([name[c],str(len(D)),f"{f(c,ok):.0%} / {f('A+',ok):.0%}",f"{v(f(c,lambda i:i['w'])/1000)} / {v(f('A+',lambda i:i['w'])/1000)} nghìn",f"{v(f(c,lambda i:i['s']))} / {v(f('A+',lambda i:i['s']))}"])
x=[i for i in C["A+"] if not i["mang"]]; print("A+ tất cả:",sum(i["diem"]==1 for i in x),"/",len(x),"đề",len({i["de"] for i in x}),"| đề có từ 3 lượt, đạt hết:",sorted(d for d in {i["de"] for i in x} if len(g("A+",d))>=3 and all(i["diem"]==1 for i in g("A+",d))))
p=H/"exp.json"; e=json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; e["matrix"]=rows; e["widths"]=[5.4,1.4,3.2,4.0,2.8]; p.write_text(json.dumps(e,ensure_ascii=False,indent=1),encoding="utf-8",newline="\n")
for r in rows: print(" | ".join(r))
