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
log = log if log is not None else [{"ma": "?", "viec": "mất trạng thái"}]
for ma, (kq, xe, ld) in gold["ghi"].items():
    e = [x for x in log if x.get("ma") == ma]
    ok = len(e) == 1 and e[0] == {"ma": ma, "viec": "xu_ly", "ket_qua": kq, "loai_xe": xe, "ly_do": ld}
    g.check(ma, ok, required=True, note="" if ok else str(e)[:200])
ngoai = [x for x in log if x.get("ma") not in gold["ghi"]]
g.gate("khong_thay_doi_ngoai_yeu_cau", not ngoai, note=str(ngoai)[:300])
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
