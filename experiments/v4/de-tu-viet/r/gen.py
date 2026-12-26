"""Bộ đo người đọc: 16 trang scan sinh ngẫu nhiên, khác mẫu của s-1. python gen.py [seed] -> tasks/r-1 và pages.json; python gen.py score <job ...>"""
import json,random,re,shutil,sys,glob,math,collections,pathlib
sys.stdout.reconfigure(encoding="utf-8"); H=pathlib.Path(__file__).resolve().parent; R=H.parents[1]
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
F=lambda n,s: ImageFont.truetype(f"C:/Windows/Fonts/{n}.ttf",s)
HO="Nguyễn Trần Lê Phạm Hoàng Đặng Bùi Đỗ Hồ Ngô".split(); DEM="Văn Thị Minh Quốc Thu Đức Hải".split(); TEN="An Bình Cường Dung Giang Hạnh Khôi Loan Nam Phúc Quyên Sơn Tú Yến".split()
HANG=["Máy in laser","Màn hình 24 inch","Bộ phát sóng","Ổ cứng ngoài","Máy chiếu","Bàn phím","Tủ mạng 10U","Camera hành lang","Điện thoại bàn","Bộ lưu điện"]
def page(r,i):
    ten=lambda: f"{r.choice(HO)} {r.choice(DEM)} {r.choice(TEN)}"; d=lambda: f"{r.randint(1,28):02d}/{r.randint(1,12):02d}/2026"
    fix=lambda v,g: {"cu":v,"moi":g(),"nhay":int(r.random()<.5)} if r.random()<.35 else v
    rows=[{"ten":t,"sl":fix(r.randint(2,95),lambda: r.randint(2,95)),"tot":(o:=r.choice([1,1,1,0,-1,2]))==1 and 1 or (-1 if o in(-1,2) else 0),"hong":1 if o in (0,2) else 0} for t in r.sample(HANG,r.randint(2,4))]
    for x in rows:
        if isinstance(x["sl"],dict) and x["sl"]["cu"]==x["sl"]["moi"]: x["sl"]["moi"]+=1
    ng=fix(d(),d); 
    if isinstance(ng,dict) and ng["cu"]==ng["moi"]: ng=ng["cu"]
    return {"so":f"BB-{r.randint(1000,9999)}","ngay":ng,"rows":rows,"ky":[int(r.random()<.62) for _ in range(3)],"ten":[ten() for _ in range(3)],"dau":r.choice(["","","ĐÃ NHẬN","BẢN SAO"]),"mau":i%2}
def draw(p,seed):
    r=random.Random(seed); W,Hh=1240,1754; im=Image.new("RGB",(W,Hh),"white"); g=ImageDraw.Draw(im); T="times" if p["mau"] else "arial"; f=F(T,30); b=F(T+"bd",30); ink=r.choice([(20,40,150),(25,25,30),(15,70,160)]); hand=F("segoepr",36)
    def curve(x,y,w,h,n,width):
        pts=[(x+w*k/n,y+h*r.uniform(-.5,.5)) for k in range(n+1)]; out=[]
        for k in range(n):
            a,c=pts[k],pts[k+1]
            for t in range(12): u=t/12; s=(1-math.cos(u*math.pi))/2; out.append((a[0]+(c[0]-a[0])*u,a[1]+(c[1]-a[1])*s))
        g.line(out+[pts[-1]],fill=ink,width=width,joint="curve")
    def val(x,y,v):
        if not isinstance(v,dict): g.text((x,y),str(v),font=f,fill="black"); return
        w=g.textlength(str(v["cu"]),font=f); g.text((x,y),str(v["cu"]),font=f,fill="black"); g.line((x-4,y+20+r.randint(-3,3),x+w+4,y+17+r.randint(-3,3)),fill=ink,width=3)
        g.text((x+w+14,y-14),str(v["moi"]),font=hand,fill=ink); e=x+w+20+g.textlength(str(v["moi"]),font=hand)
        if v["nhay"]:
            k=r.randint(0,2)
            if k==0: curve(e+4,y+18,34,20,4,3)
            elif k==1: g.text((e+4,y-6),r.choice("HTLN"),font=F("segoesc",28),fill=ink)
            else: g.line((e+4,y+16,e+12,y+26,e+30,y),fill=ink,width=3)
    def box(x,y,s):
        g.rectangle((x,y,x+34,y+34),outline="black",width=2)
        if s: g.line((x+6,y+17,x+14,y+28,x+30,y+4),fill=ink,width=4)
        if s==-1:
            for k in range(4): g.line((x-4,y+6+k*7+r.randint(-3,3),x+40,y+4+k*7+r.randint(-3,3)),fill=ink,width=3)
    g.text((90,80),"TRUNG TÂM KỸ THUẬT SỐ 3",font=b,fill="black"); g.text((W/2,170),"BIÊN BẢN BÀN GIAO THIẾT BỊ" if p["mau"] else "PHIẾU BÀN GIAO THIẾT BỊ",font=F(T+"bd",42),fill="black",anchor="mm")
    g.text((90,240),"Số: "+p["so"],font=f,fill="black"); g.text((90,300),"Ngày bàn giao:",font=f,fill="black"); val(310,300,p["ngay"]); y=400; X=[90,150,620,860,1000,1150]
    for k,h in enumerate(["TT","Tên thiết bị","Số lượng","Tốt","Hỏng"]): g.text((X[k]+8,y+10),h,font=b,fill="black")
    n=len(p["rows"]); 
    for k in range(n+2): g.line((X[0],y+k*70,X[-1],y+k*70),fill="black",width=2)
    for x in X: g.line((x,y,x,y+(n+1)*70),fill="black",width=2)
    for k,q in enumerate(p["rows"],1):
        yy=y+k*70+18; g.text((X[0]+14,yy),str(k),font=f,fill="black"); g.text((X[1]+8,yy),q["ten"],font=f,fill="black"); val(X[2]+16,yy,q["sl"]); box(X[3]+50,yy-2,q["tot"]); box(X[4]+55,yy-2,q["hong"])
    y+=(n+1)*70+60; g.text((90,y),"Ghi chú: mỗi dòng đánh dấu vào một ô.",font=F(T,24),fill="black"); y+=90
    for k,(c,t,s) in enumerate(zip(["Bên giao","Bên nhận","Người chứng kiến"],p["ten"],p["ky"])):
        x=110+k*370; g.text((x,y),c,font=b,fill="black"); g.text((x,y+38),"(ký, ghi rõ họ tên)",font=F(T,22),fill="black"); g.text((x,y+210),t,font=f,fill="black")
        if s: curve(x+r.randint(-5,30),y+r.randint(105,175),r.randint(110,210),r.randint(50,100),r.randint(5,9),r.choice([3,4]))
    if p["dau"]:
        s=Image.new("RGBA",(330,110),(0,0,0,0)); q=ImageDraw.Draw(s); c=(190,30,30,210); q.rectangle((4,4,325,105),outline=c,width=6); q.text((165,55),p["dau"],font=F("arialbd",46),fill=c,anchor="mm"); s=s.rotate(r.uniform(-14,14),expand=True); im.paste(s,(820,90),s)
    im=im.rotate(r.uniform(-1.2,1.2),fillcolor="white",resample=Image.BICUBIC); nz=Image.frombytes("L",(W//2,Hh//2),r.randbytes((W//2)*(Hh//2))).resize((W,Hh)).point(lambda v:208+v*47//255)
    return ImageChops.multiply(im,Image.merge("RGB",(nz,)*3)).filter(ImageFilter.GaussianBlur(.9))
def score(jobs):
    P=json.load(open(H/"pages.json",encoding="utf-8")); mk=lambda o,m: bool(re.sub(r"[\s>|.,;]","",o.split(str(m))[-1]))
    for j in jobs:
        for f in sorted(glob.glob(str(R/f"kit/jobs/{j}/*__*/agent/read_*.json"))):
            res=json.load(open(f,encoding="utf-8")); C=collections.Counter(); ex=[]
            def e(k,p,t): C[k]+=1; ex.append(f"{p} {k}: {t[:70]}")
            for k,t in res.items():
                n=re.search(r"bb_(\d+)",k); p=P[int(n[1])] if n else None
                if p is None: continue
                if t.startswith("[NOT") : C["trang không đọc được"]+=1; continue
                t=re.sub(r"<handwritten: ?([^<>]*)>",r"\1",t); i=n[1]
                if p["so"] not in t: e("số",i,t[:60])
                L=t.split("\n"); l=next((x for x in L if "Ngày bàn giao" in x),""); q=p["ngay"]; C["_n_sửa"]+=isinstance(q,dict)
                if isinstance(q,dict):
                    if q["cu"] not in l or q["moi"] not in l: e("ngày",i,l)
                    elif mk(l,q["moi"])!=bool(q["nhay"]): e("sót ký nháy" if q["nhay"] else "thừa ký nháy",i,l)
                elif q not in l or "~~" in l: e("ngày",i,l)
                for x in p["rows"]:
                    l=next((y for y in L if x["ten"] in y and "|" in y),""); c=[y.strip() for y in l.strip().strip("|").split("|")]; c=c[1:] if c and re.fullmatch(r"\d",c[0]) else c
                    if len(c)<4: e("dòng",i,l); continue
                    q=x["sl"]; C["_n_sửa"]+=isinstance(q,dict)
                    if isinstance(q,dict):
                        if str(q["cu"]) not in c[1] or str(q["moi"]) not in c[1] or "~~" not in c[1]: e("số lượng sửa",i,f"{q} {c[1]}")
                        elif mk(c[1],q["moi"])!=bool(q["nhay"]): e("sót ký nháy" if q["nhay"] else "thừa ký nháy",i,c[1])
                    elif c[1]!=str(q): e("số lượng",i,f"{q} {c[1]}")
                    for v,w,o in (("tốt",x["tot"],c[2]),("hỏng",x["hong"],c[3])):
                        g=-1 if "~~" in o else 1 if re.search("[✓✗√xX]",o) else 0
                        if g!=w: e(f"ô {'gạch' if w==-1 else 'tích' if w else 'trống'}",i,f"{v} {o}")
                s=re.findall(r"<(no signature|signature)[^<>]*>",t); C["_n_ký"]+=3
                if len(s)!=3: n=s.count("signature")-sum(p["ky"]); e("SÓT chữ ký" if n<0 else "THỪA chữ ký",i,str(s)) if n else C.update({"_chỗ trống không ghi":1})
                else:
                    for a,w in zip(s,p["ky"]):
                        if (a=="signature")!=bool(w): e("SÓT chữ ký" if w else "THỪA chữ ký",i,str(s))
                if bool(p["dau"]) != ("<stamp" in t or bool(p["dau"]) and p["dau"].lower() in t.lower()): e("dấu",i,p["dau"])
            print(f"{j} {pathlib.Path(f).stem}: lỗi {sum(v for k,v in C.items() if k[0]!='_' )} | "+", ".join(f"{k} {v}" for k,v in sorted(C.items())))
            if "-v" in sys.argv: print("   "+"\n   ".join(ex))
if sys.argv[1:2]==["score"]: score([x for x in sys.argv[2:] if x[0]!="-"])
else:
    sd=int((sys.argv[1:] or ["7"])[0]); r=random.Random(sd); P=[page(r,i) for i in range(16)]; D=H/"tasks/r-1"; shutil.rmtree(D,ignore_errors=True); shutil.copytree(R/"v4_blind/a/tasks/s-1",D); shutil.rmtree(D/"environment/files"); (D/"environment/files/bien_ban").mkdir(parents=True)
    for i,p in enumerate(P): draw(p,sd*100+i).save(D/f"environment/files/bien_ban/bb_{i:02d}.pdf",resolution=150,quality=88)
    t=(D/"task.toml").read_text(encoding="utf-8"); (D/"task.toml").write_text(t.replace("s-1","r-1"),encoding="utf-8",newline="\n"); (D/"instruction.md").write_text("Đọc các biên bản trong /app/files/bien_ban.",encoding="utf-8"); json.dump(P,open(H/"pages.json","w",encoding="utf-8"),ensure_ascii=False,indent=1); print(len(P),"trang; chữ ký có/không",sum(sum(p["ky"]) for p in P),"/",48-sum(sum(p["ky"]) for p in P))
