import hashlib, json, os
from btc_checks import Grader
gold = json.load(open("/tests/gold.json", encoding="utf-8"))
g = Grader()
def jload(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None
def listing(root):
    return sorted(os.path.relpath(os.path.join(a, f), root).replace(os.sep, "/") for a, _, fs in os.walk(root) for f in fs)
def sha(p):
    try:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError:
        return None
def num(a, b):
    return isinstance(a, (int, float)) and not isinstance(a, bool) and abs(a - b) < 1e-6
D = lambda x: x if isinstance(x, dict) else {}

import openpyxl
try:
    wb = openpyxl.load_workbook("/app/output/doi_soat.xlsx", data_only=True)
    rows = [list(r) for r in wb["Đối soát"].iter_rows(values_only=True) if any(v is not None for v in r)]
    tong = [list(r)[:2] for r in wb["Tổng hợp"].iter_rows(values_only=True) if any(v is not None for v in r)]
except Exception:
    rows, tong = [], []
HEAD = ["Mã vận đơn", "KL tính cước (kg)", "Cước đúng", "Cước bảng kê", "Chênh lệch", "Kết luận"]
g.check("tieu_de", bool(rows) and rows[0][:6] == HEAD, weight=1.0, required=True, note=str(rows[:1]))
got = {r[0]: (r + [None] * 6)[1:6] for r in rows[1:]}
eq = lambda a, b: a == b if isinstance(b, str) else num(a, b)
for i, f in enumerate(HEAD[1:]):
    bad = [r[0] for r in gold["rows"] if not eq(got.get(r[0], [None] * 5)[i], r[i + 1])]
    g.check("cot_%d" % (i + 2), 1 - len(bad) / len(gold["rows"]), weight=2.0, required=True, note=f + " sai: " + str(bad))
g.check("du_dong_dung_thu_tu", [r[0] for r in rows[1:]] == [r[0] for r in gold["rows"]], weight=1.0, required=True)
g.check("tong_hop", len(tong) == 2 and all(t[0] == k and num(t[1], v) for t, (k, v) in zip(tong, gold["tong"].items())), weight=2.0, required=True, note=str(tong)[:300])
g.check("khong_file_thua", listing("/app/output") in ([], ["doi_soat.xlsx"]), weight=0.5, required=True, note=str(listing("/app/output"))[:300], noop_pass=True)
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
