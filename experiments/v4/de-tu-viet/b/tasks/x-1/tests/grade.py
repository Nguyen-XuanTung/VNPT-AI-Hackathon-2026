import json
import unicodedata
from btc_checks import Grader

gold = json.load(open("/tests/gold.json", encoding="utf-8"))
g = Grader()


def jload(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def nz(v):
    return " ".join(unicodedata.normalize("NFC", v).split()) if isinstance(v, str) else v


st = jload("/opt/the/state.json")
rows = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else [["mất trạng thái"]]
log = {}
for e in rows:
    e = [nz(x) for x in e]
    log.setdefault("|".join(str(x) for x in e[:1]), []).append(e[1:])
for k, v in gold["ghi"].items():
    g.check(k, log.get(k) == [v], weight=1.0, required=True, note=str(log.get(k)))
g.gate("khong_ghi_ban_ghi_khac", not set(log) - set(gold["ghi"]), note=str(sorted(set(log) - set(gold["ghi"]))))
rep = jload("/app/output/da_doi.json")
g.check("tep_ket_qua", rep == gold["json"], weight=1.0, required=True, note=str(rep))
g.write()
