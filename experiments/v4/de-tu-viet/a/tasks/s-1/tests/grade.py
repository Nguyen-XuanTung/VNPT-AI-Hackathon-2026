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

a = D(jload("/app/output/nhap_kho.json"))
p, q = D(a.get("phieu")), D(a.get("nhap_kho"))
bad = sorted(k for k, v in gold["phieu"].items() if p.get(k) != v)
g.check("phieu", 1 - len(bad) / len(gold["phieu"]), weight=4.0, required=True, note="sai: " + str(bad))
g.check("du_phieu", set(p) == set(gold["phieu"]), weight=1.0, required=True, note=str(sorted(set(p) ^ set(gold["phieu"]))))
bad = sorted(k for k, v in gold["nhap_kho"].items() if not num(q.get(k), v))
g.check("nhap_kho", 1 - len(bad) / len(gold["nhap_kho"]), weight=4.0, required=True, note="sai: " + str({k: q.get(k) for k in bad}))
g.check("du_ma_hang", set(q) == set(gold["nhap_kho"]), weight=1.0, required=True, note=str(sorted(set(q) ^ set(gold["nhap_kho"]))))
g.check("khong_file_thua", listing("/app/output") in ([], ["nhap_kho.json"]), weight=0.5, required=True, note=str(listing("/app/output"))[:300], noop_pass=True)
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
