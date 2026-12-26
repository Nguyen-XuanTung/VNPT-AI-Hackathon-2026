"""Sinh trang biểu mẫu có ô ký, có đáp án: 4 mẫu giấy khác nhau, mỗi mẫu 9 trang, khoảng 30% ô ký bỏ trống, con dấu có khi đè lên ô trống. Tự viết, không lấy từ đề nào."""
import json, math, pathlib, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H=pathlib.Path(__file__).parent; F=H.parents[1]/"v4_blind/a/_fonts"; rnd=random.Random(2612); W,HT=1240,1754
tf=lambda s,b=0,i=0: ImageFont.truetype("C:/Windows/Fonts/"+("timesbd.ttf" if b else "timesi.ttf" if i else "times.ttf"),s)
hand=ImageFont.truetype("C:/Windows/Fonts/segoesc.ttf",38)
MAU=[("CÔNG TY VẬN TẢI HOÀNG LONG","PHIẾU GIAO NHẬN HÀNG",["Người giao","Người nhận","Thủ kho"],["Số xe","Tuyến","Số kiện","Tình trạng hàng"]),
     ("BỆNH VIỆN ĐA KHOA AN BÌNH","PHIẾU BÀN GIAO THIẾT BỊ",["Bên giao","Bên nhận"],["Thiết bị","Số máy","Khoa sử dụng","Phụ kiện kèm theo"]),
     ("TRƯỜNG THPT NGUYỄN DU","GIẤY ĐỀ NGHỊ THANH TOÁN",["Người đề nghị","Kế toán trưởng","Hiệu trưởng"],["Nội dung chi","Số tiền","Hình thức","Chứng từ kèm"]),
     ("HỢP TÁC XÃ SEN VÀNG","BIÊN BẢN NGHIỆM THU LÔ HÀNG",["Đại diện HTX","Kiểm soát chất lượng"],["Mã lô","Khối lượng (kg)","Độ ẩm (%)","Phân hạng"])]
TEN=["Trần Văn Khôi","Lê Thu Hằng","Phạm Đức Anh","Ngô Thị Liên","Vũ Quốc Bảo","Đinh Mai Phương","Hoàng Minh Trí","Bùi Thanh Hà"]; GT=["29C-114.27","Hà Nội - Vinh","18","Nguyên vẹn","Máy siêu âm","SN-40217","Khoa Nội 2","Đủ, 03 món","Sửa điện lớp 11A2","2.450.000 đ","Chuyển khoản","02 hoá đơn","L-0916","1.280","13,5","Loại A"]
def ky(d,x,y,seed,mau):
    r=random.Random(seed); n=r.randint(5,9); p=[(x+i*150/n, y+r.uniform(-32,32)) for i in range(n+1)]; q=[]
    for i in range(len(p)-1):
        for t in range(12): u=(1-math.cos(math.pi*t/12))/2; q.append((p[i][0]+(p[i+1][0]-p[i][0])*t/12,p[i][1]+(p[i+1][1]-p[i][1])*u))
    d.line(q,fill=mau,width=4,joint="curve")
def dau(im,cx,cy,chu):
    s=Image.new("RGBA",(260,260),(0,0,0,0)); e=ImageDraw.Draw(s); c=(200,30,35,190); e.ellipse((6,6,254,254),outline=c,width=6); e.ellipse((22,22,238,238),outline=c,width=2)
    for i,l in enumerate(chu): f=tf(24,1); w=e.textlength(l,font=f); e.text((130-w/2,90+i*30),l,font=f,fill=c)
    s=s.rotate(rnd.uniform(-14,14),expand=0); im.paste(s,(int(cx-130),int(cy-130)),s)
A=[]
for m,(cq,td,vai,muc) in enumerate(MAU):
    nguoi=[rnd.sample(TEN,2) for _ in vai]
    for k in range(9):
        im=Image.new("RGB",(W,HT),(249,248,244)); d=ImageDraw.Draw(im); d.text((90,80),cq,font=tf(30,1),fill=(25,25,25)); d.text((900,80),f"Số: {m+1}{k+11}/2026",font=tf(28),fill=(25,25,25)); w=d.textlength(td,font=tf(42,1)); d.text(((W-w)/2,190),td,font=tf(42,1),fill=(25,25,25)); y=320
        for i,u in enumerate(muc):
            d.text((100,y),f"{i+1}. {u}:",font=tf(32),fill=(30,30,30)); d.text((470,y-14),GT[m*4+i] if k%3 else GT[(m*4+i+k)%16],font=hand,fill=(35,45,140)); d.line((460,y+44,1100,y+44),fill=(150,150,150)); y+=95
        y+=rnd.randint(30,220); n=len(vai); b=[(i+0.5)*(W-120)/n+60 for i in range(n)]; o=[]
        for i,(v,x) in enumerate(zip(vai,b)):
            co=rnd.random()>.3; who=nguoi[i][rnd.random()>.75]; w=d.textlength(v.upper(),font=tf(28,1)); d.text((x-w/2,y),v.upper(),font=tf(28,1),fill=(25,25,25)); t="(ký, ghi rõ họ tên)"; w=d.textlength(t,font=tf(22,0,1)); d.text((x-w/2,y+38),t,font=tf(22,0,1),fill=(60,60,60))
            if co: ky(d,x-75,y+125,f"{m}{who}",(30,40,130) if i%2==0 else (20,20,20))
            w=d.textlength(who,font=tf(28)); d.text((x-w/2,y+200),who,font=tf(28),fill=(25,25,25)); o.append([v,co])
        g=None
        if rnd.random()<.7: g=rnd.randrange(n) if rnd.random()<.6 else next((i for i,z in enumerate(o) if not z[1]),0); dau(im,b[g]+rnd.randint(40,110),y+140,cq.split(" ",2)[2].split(" ")[-2:] if len(cq.split())>3 else [cq])
        im=im.rotate(rnd.uniform(-1.2,1.2),fillcolor=(240,240,236),resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(.6)); px=Image.effect_noise((W,HT),14).convert("L"); im=Image.blend(im,Image.merge("RGB",(px,)*3),.06); f=f"m{m}_{k}.jpg"; im.save(H/f,quality=82); A.append({"f":f,"o":o,"dau":g})
(H/"dap.json").write_text(json.dumps(A,ensure_ascii=False),encoding="utf-8"); z=[c for a in A for _,c in a["o"]]; print(len(A),"trang",len(z),"ô ký, bỏ trống",z.count(False),"| trống mà có dấu đè:",sum(a["dau"] is not None and not a["o"][a["dau"]][1] for a in A))
