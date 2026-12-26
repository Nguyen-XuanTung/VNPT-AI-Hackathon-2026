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

a = D(jload("/app/output/thi_dua.json"))
nv, dv = D(a.get("nhan_vien")), D(a.get("don_vi"))
n = len(gold["nhan_vien"])
bad = sorted(k for k, v in gold["nhan_vien"].items() if not num(D(nv.get(k)).get("diem_nam"), v["diem_nam"]))
g.check("diem_nam", 1 - len(bad) / n, weight=3.0, required=True, note="sai: " + str(bad))
bad = sorted(k for k, v in gold["nhan_vien"].items() if D(nv.get(k)).get("danh_hieu") != v["danh_hieu"])
g.check("danh_hieu", 1 - len(bad) / n, weight=5.0, required=True, note="sai: " + str(bad))
bad = sorted(k for k, v in gold["don_vi"].items() if not all(num(D(dv.get(k)).get(f), x) for f, x in v.items()))
g.check("don_vi", 1 - len(bad) / len(gold["don_vi"]), weight=2.0, required=True, note="sai: " + str(bad))
g.check("du_muc", set(nv) == set(gold["nhan_vien"]) and set(dv) == set(gold["don_vi"]), weight=1.0, required=True)
g.check("khong_file_thua", listing("/app/output") in ([], ["thi_dua.json"]), weight=0.5, required=True, note=str(listing("/app/output"))[:300], noop_pass=True)
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
