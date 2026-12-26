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

st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else [{"viec": "mất trạng thái"}]
left = [w for w in log]
for w in gold["ghi"]:
    ok = w in left
    if ok:
        left.remove(w)
    g.check("ghi_" + w["ma"], ok, weight=1.0, required=True, note=str([x for x in log if x.get("ma") == w["ma"]]))
g.gate("khong_thay_doi_ngoai_yeu_cau", not left, note=str(left)[:400])
g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
