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

a = D(jload("/app/output/bao_hanh.json"))
y = D(a.get("yeu_cau"))
bad = sorted(k for k, v in gold["yeu_cau"].items() if D(y.get(k)).get("ket_luan") != v["ket_luan"])
g.check("ket_luan", 1 - len(bad) / len(gold["yeu_cau"]), weight=4.0, required=True, note="sai: " + str(bad))
bad = sorted(k for k, v in gold["yeu_cau"].items() if not num(D(y.get(k)).get("khach_tra"), v["khach_tra"]))
g.check("khach_tra", 1 - len(bad) / len(gold["yeu_cau"]), weight=4.0, required=True, note="sai: " + str(bad))
g.check("du_yeu_cau", set(y) == set(gold["yeu_cau"]), weight=1.0, required=True, note=str(sorted(set(y) ^ set(gold["yeu_cau"])))[:300])
for k in ("tong_khach_tra", "so_mien_phi"):
    g.check(k, num(a.get(k), gold[k]), weight=1.0, required=True, note=str(a.get(k)))
g.check("khong_file_thua", listing("/app/output") in ([], ["bao_hanh.json"]), weight=0.5, required=True, note=str(listing("/app/output"))[:300], noop_pass=True)
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
