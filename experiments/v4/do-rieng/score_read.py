"""Chấm bản đọc trang scan của đề s-1 so với thứ đã vẽ: python runs/v4_dev/score_read.py <job> ...   Đếm lỗi ở số nhận, dấu tích, chữ ký, con dấu, số phiếu, ngày."""
import json,glob,sys,re,pathlib,collections
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parents[1]
P=json.load(open(R/"v4_blind/a/check/s-1/pages.json",encoding="utf-8")); F=P["file"]; pages=P["pages"]
so={p["so"]:p for p in pages}; by={f:so[v] for f,v in F.items()}
by["quet_13.pdf"]=next(p for p in pages if p["so"]=="PN-2114" and not p["ky"]["kcs"])      # hai bản quét cùng số phiếu; đã xem ảnh: quet_13 thiếu chữ ký KCS, quet_15 đủ ba
assert sorted(map(id,by.values()))==sorted(map(id,pages)), "mỗi trang phải ứng với đúng một tệp"
def tick(s):
    if "~~" in s: return "gach"
    return {"[✓]":1,"[ ]":0,"[✗]":"x"}.get(re.sub(r"\s+"," ",s.strip()),s.strip())
thieu=[]                                                   # đủ số chữ ký thật nhưng có chỗ trống không ghi rõ <no signature>
def nhay(o,moi):
    """Sau giá trị mới có ghi một dấu bút nào không."""
    return bool(re.sub(r"[\s>|]","",o.split(moi)[-1]))
def read(t,p):
    bad=[]
    if p["so"] not in t: bad.append(f"số {p['so']}")
    ng=p["ngay"]; l=next((x for x in t.split("\n") if x.strip().startswith("Ngày nhập")),"")
    if isinstance(ng,dict):
        if f"~~{ng['cu']}~~" not in l or ng["moi"] not in l: bad.append(f"ngày sửa {ng}: {l}")
        elif nhay(l,ng["moi"])!=bool(ng["nhay"]): bad.append(f"ngày, ký nháy {ng['nhay']}: {l}")
    elif ng not in l: bad.append(f"ngày {ng}: {l}")
    for d in p["dong"]:
        l=next((x for x in t.split("\n") if x.strip().startswith(d["ma"])),"")
        c=[x.strip() for x in l.split("|")]
        if len(c)<7: bad.append(f"{d['ma']} thiếu cột: {l[:60]}"); continue
        tn=d["tn"]; c[4]=re.sub(r"<handwritten: ?([^<>]*)>",r"\1",c[4]); v=re.sub(r"~~\^?~~|\(\?\)","",c[4]).strip()
        if isinstance(tn,dict):
            if f"~~{tn['cu']}~~" not in c[4] or str(tn["moi"]) not in v.replace(f"~~{tn['cu']}~~",""): bad.append(f"{d['ma']} số sửa {tn}: {c[4]}")
            whole=t; co=nhay(c[4],str(tn["moi"]))
            if co!=bool(tn["nhay"]): bad.append(f"{d['ma']} ký nháy {tn['nhay']}: {c[4]}")
        elif v!=str(tn): bad.append(f"{d['ma']} thực nhận {tn}: {c[4]}")
        for k,name in ((5,"dat"),(6,"kd")):
            w=d[name]; g=tick(c[k]); ok=(g==w) if w in (0,1) else (g=="gach" or g=="x")
            if not ok: bad.append(f"{d['ma']} {name} {w}: {c[k]}")
    sig=re.findall(r"<(no signature|signature|handwritten|pen mark)[^>]*>",t.split("Người giao hàng")[-1]); want=[bool(p["ky"][k]) for k in ("nguoi_giao","thu_kho","kcs")]
    if [not s.startswith("no") for s in sig][:3]!=want:
        n=sum(not s.startswith("no") for s in sig); (bad if n!=sum(want) else thieu).append(f"chữ ký {want}: {sig}")
    for s in p["dau"]:
        if s.lower() not in t.lower(): bad.append(f"dấu {s}")
    if not p["dau"] and "<stamp" in t: bad.append("dấu thừa")
    return bad
tot=collections.Counter()
for job in sys.argv[1:]:
    for f in sorted(glob.glob(str(R/f"kit/jobs/{job}/*__*/agent/read_*.json"))):
        r=json.load(open(f,encoding="utf-8")); n=pathlib.Path(f).stem; e=0
        for k,t in sorted(r.items()):
            fn=k.split("/")[-1].split("#")[0]; p=by.get(fn) or by.get("phieu_quet/"+fn)
            if p is None: print("không khớp",k,list(by)[:3]); break
            b=read(t,p); e+=len(b)
            if b: print(f"  {n} {fn}: {'; '.join(b)}")
        print(f"{job} {n}: {e} lỗi trên {len(r)} trang, {len(thieu)} chỗ trống không ghi rõ"); thieu.clear()
