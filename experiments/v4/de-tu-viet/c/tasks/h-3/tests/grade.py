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


wb = book("/app/output/phi_qua_han.xlsx")
for sheet, khoa, gd in (("Lượt mượn", "Mã lượt", gold["bang"]["luot"]), ("Bạn đọc", "Mã bạn đọc", gold["bang"]["ban_doc"])):
    head, rows = table(wb, sheet) if wb else ([], None)
    got = {}
    for r in rows or []:
        got.setdefault(nz(r.get(khoa)).upper(), []).append(r)
    for ma, v in gd.items():
        r = got.get(ma, [])
        ok = len(r) == 1
        if ok and sheet == "Lượt mượn":
            ok = day(r[0].get("Hạn trả")) == v[0] and eq(r[0].get("Số ngày quá hạn"), v[1]) and eq(r[0].get("Phải nộp"), v[2])
        elif ok:
            ok = eq(r[0].get("Tổng phải nộp"), v[0]) and nz(r[0].get("Khoá thẻ") or r[0].get("Khóa thẻ")).lower() == v[1].lower()
        g.check(ma, ok, required=True, note="" if ok else str(r)[:200])
    thua = sorted(set(got) - set(gd))
    g.check("khong_thua_" + khoa, bool(got) and not thua, weight=2, required=True, note=str(thua)[:200])
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
