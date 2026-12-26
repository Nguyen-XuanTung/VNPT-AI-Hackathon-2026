"""Quét bí mật trong các gói V2.1, chỉ in số đếm và tên tệp, không bao giờ in giá trị. python runs/scan21.py <tệp|thư mục> ...
Chỉ dò theo dạng (khóa, tên tệp, đường dẫn cá nhân), không đọc tệp khóa nào; việc dò đúng khóa của đội trong gói vòng 1 do `track2 submit pack` của kit làm. Mở đệ quy zip, tar, gz và mọi lớp của image."""
import gzip,io,pathlib,re,sys,tarfile,zipfile
sys.stdout.reconfigure(encoding="utf-8"); R=pathlib.Path(__file__).resolve().parent
pat={"dạng sk-/Bearer":re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}|Bearer [A-Za-z0-9._-]{24,}"),"gán khóa":re.compile(rb"(?:VNPTAI_API_KEY|API_KEY|SECRET|PASSWORD)[\"']?\s*[=:]\s*[\"']?(?!khoa-gia)[A-Za-z0-9_.-]{16,}"),"khóa riêng":re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
     "đường dẫn cá nhân":re.compile(rb"(?i)[\\/]Users[\\/]+(?!Public|runner|user)[A-Za-z0-9_.-]{3,}")}
names=re.compile(r"(^|/)(\.env(\.\w+)?|api-keys\.json|\.git/|\.session|usage\.jsonl|id_rsa|work\.log|ledger.*\.sqlite)",re.I)
hits,count={}, [0,0]
def look(name,b,depth=0):
    count[0]+=1; count[1]+=len(b)
    if names.search(name.split("!")[-1]): hits.setdefault("tên tệp nhạy cảm",[]).append(name)
    if depth<6:
        try:
            if b[:2]==b"PK":
                z=zipfile.ZipFile(io.BytesIO(b)); [look(f"{name}!{i.filename}",z.read(i),depth+1) for i in z.infolist() if not i.is_dir()]; return
            if b[:2]==b"\x1f\x8b": return look(name+"!gz",gzip.decompress(b),depth+1)
            if b[257:262]==b"ustar":
                t=tarfile.open(fileobj=io.BytesIO(b)); [look(f"{name}!{m.name}",t.extractfile(m).read(),depth+1) for m in t if m.isfile()]; return
        except Exception as e: hits.setdefault("không mở được",[]).append(f"{name}: {type(e).__name__}")
    for k,p in pat.items():
        n=len(p.findall(b)) if p else 0
        if n: hits.setdefault(k,[]).append(f"{name} ({n})")
for a in sys.argv[1:]:
    p=pathlib.Path(a); [look(str(f.relative_to(p.parent)).replace("\\","/"),f.read_bytes()) for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file()))]
print("quét",count[0],"mục,",round(count[1]/1e6),"MB")
for k,v in hits.items(): print(f"{k}: {len(v)} mục;", "; ".join(v[:12]))
if not hits: print("SẠCH")
