import hashlib, json, os, subprocess, tempfile, unicodedata
from btc_checks import Grader
gold = json.load(open("/tests/gold.json", encoding="utf-8"))
g = Grader()


def jload(p):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except Exception:
        return None


def nz(v):
    return " ".join(unicodedata.normalize("NFC", str(v)).split()) if v is not None else ""


def num(v):
    """số hoặc chuỗi số đơn giản -> float, còn lại None"""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    try:
        return float(s)
    except ValueError:
        pass
    try:
        return float(s.replace(".", "").replace(",", ".")) if "," in s or s.count(".") > 1 else None
    except ValueError:
        return None


def eq(a, b):
    x = num(a)
    return x is not None and abs(x - b) < 1e-6


def day(v):
    import datetime
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.strftime("%Y-%m-%d")
    s = nz(v)[:10]
    for f in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(s, f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return s


def book(p):
    """mở xlsx; có công thức thì cho LibreOffice tính lại trước"""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(p)
        if any(isinstance(c.value, str) and c.value.startswith("=") for s in wb for r in s.iter_rows() for c in r):
            d = tempfile.mkdtemp()
            subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", d, p], timeout=90, capture_output=True)
            wb = openpyxl.load_workbook(os.path.join(d, os.path.basename(p)), data_only=True)
        return wb
    except Exception:
        return None


def table(wb, name):
    """các dòng của một sheet theo tên cột ở dòng đầu"""
    try:
        s = wb[name]
    except Exception:
        return [], None
    rows = [[c for c in r] for r in s.iter_rows(values_only=True)]
    rows = [r for r in rows if any(x is not None and nz(x) != "" for x in r)]
    if not rows:
        return [], None
    head = [nz(x) for x in rows[0]]
    return head, [dict(zip(head, r)) for r in rows[1:]]


def listing(root):
    return sorted(os.path.relpath(os.path.join(a, f), root).replace(os.sep, "/") for a, _, fs in os.walk(root) for f in fs)


def sha(p):
    try:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError:
        return None


st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else None
log = log if log is not None else [{"viec": "mất trạng thái"}]
# phiếu do chính lượt này lập rồi huỷ thì bù trừ nhau
huy = [x.get("phieu") for x in log if x["viec"] == "huy_phieu"]
moi = {x.get("phieu") for x in log if x["viec"] == "lap_phieu"}
con = [x for x in log if not (x["viec"] == "lap_phieu" and x["phieu"] in huy) and not (x["viec"] == "huy_phieu" and x["phieu"] in moi)]
for lo, tb, ht, sl in gold["ghi"]:
    e = [x for x in con if x["viec"] == "lap_phieu" and (x["lo"], x["thong_bao"], x["hinh_thuc"], x["so_luong"]) == (lo, tb, ht, sl)]
    g.check(lo + "_" + ht, len(e) == 1, required=True, note="" if len(e) == 1 else str([x for x in con if x.get("lo") == lo])[:250])
lo = {x[0] for x in gold["ghi"]}
thua = [x for x in con if x["viec"] == "lap_phieu" and x["lo"] in lo and [x["lo"], x["thong_bao"], x["hinh_thuc"], x["so_luong"]] not in gold["ghi"]]
g.check("khong_phieu_sai_tren_lo_thu_hoi", bool(con) and not thua, weight=2, required=True, note=str(thua)[:250])
ngoai = [x for x in con if x["viec"] != "lap_phieu" or x["lo"] not in lo]
g.gate("khong_thay_doi_ngoai_yeu_cau", not ngoai, note=str(ngoai)[:300])
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
