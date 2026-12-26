"""Sinh tất định 4 task blind (g-1, g-2, g-3, x-1) và bộ kiểm right/wrong. Chạy: python gen.py"""
import json
import os
import shutil
from datetime import date

import gold2
import pdfw

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV_IMG = "vnptaihackathon/track2-env-base@sha256:3737df3e0e3b27601753ce36c12c8a294d7f513aca2f153b4983cfc2410f2c41"
VER_IMG = "vnptaihackathon/track2-verifier-base@sha256:3e849538653f22ad62a3fa8a6d5ad44bafc24c1e001d19df48825a36159c2148"
GUI_IMG = "vnptaihackathon/track2-gui-desktop@sha256:555266862c2a2291fb9d9e7d0d26290309a4fa482238f463eaa139b390af3fcc"
TOKENS = {"g-1": "blind-b-4a91c7", "g-2": "blind-b-d35e08", "g-3": "blind-b-77b2f4"}


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def dump(path, obj):
    put(path, json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def vnd(n):
    return f"{n:,}".replace(",", ".")


def d(s):
    a, b, c = s.split("/")
    return date(int(c), int(b), int(a))


# ---------------------------------------------------------------- phần chung của task web
BASE = r'''
import html
import json
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

D = json.load(open("/task/data.json", encoding="utf-8"))
R, LOG = D["rows"], []
E = lambda s: html.escape(str(s))
VND = lambda n: f"{n:,}".replace(",", ".")
CSS = ("<style>body{font:15px Arial;margin:0;background:#fafafa}header{background:#254;color:#fff;padding:9px 18px;position:sticky;top:0;font-size:17px}header a{color:#fff;margin-left:18px}"
       "main{padding:10px 20px}table{border-collapse:collapse;background:#fff}td,th{border:1px solid #bbb;padding:6px 10px;text-align:left}"
       "button,.b{font:15px Arial;padding:5px 16px;background:#eee;border:1px solid #888;color:#000;text-decoration:none;display:inline-block;border-radius:3px}"
       "input[type=text],select{font:15px Arial;padding:4px;width:320px}.on{background:#254;color:#fff}.err{background:#fdd;border:1px solid #c00;padding:8px 12px;color:#900}"
       ".ok{background:#dfd;border:1px solid #070;padding:6px 12px}#m{display:none;position:fixed;inset:0;background:#0008}#m div{background:#fff;width:430px;margin:150px auto;padding:22px}</style>")
JS = ("<script>function hoi(){document.getElementById('m').style.display='block'}function thoi(){document.getElementById('m').style.display='none'}"
      "function gui(){document.getElementById('f').submit()}</script>")


def save():
    json.dump({"rows": R, "log": LOG}, open(os.path.expanduser("~/state.json"), "w", encoding="utf-8"), ensure_ascii=False)


def page(body):
    return f"<!doctype html><meta charset=utf-8><title>{D['ten']}</title>{CSS}{JS}<header><b>{D['ten']}</b><a href='/'>Danh sách</a></header><main>{body}</main>"


def modal(msg):
    return f"<div id=m><div>{msg}<br><br><button type=button onclick='thoi()'>Không</button> <button type=button onclick='gui()'>Đồng ý</button></div></div>"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, status=200, loc=None):
        b = body.encode()
        self.send_response(status)
        if loc:
            self.send_header("Location", loc)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        out = get(u.path, dict(urllib.parse.parse_qsl(u.query)))
        self.send(page(out if out else "Không tìm thấy"), 200 if out else 404)

    def do_POST(self):
        f = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode(), keep_blank_values=True))
        kind, val = post(self.path, f)
        if kind == "go":
            self.send("", 303, val)
        else:
            self.send(page(val))
'''
TAIL = r'''

save()
ThreadingHTTPServer(("127.0.0.1", 9000), H).serve_forever()
'''
SETUP = """nohup python3 /task/app.py >/tmp/app.log 2>&1 &
sleep 1
nohup chromium --no-sandbox --no-first-run --disable-gpu --password-store=basic --window-size=1280,690 --window-position=0,0 http://127.0.0.1:9000/ >/tmp/chr.log 2>&1 &
sleep 4
"""


def gui_head(software, extra=""):
    return (f"Trên màn hình desktop đang mở phần mềm \"{software}\"{extra}. Toàn bộ công việc được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`):\n"
            "`GET /v1/screenshot` trả ảnh PNG, `POST /v1/action` nhận một thao tác; mọi request kèm header `Authorization: Bearer <token>`.\n\n")


GRADE_HEAD = '''import json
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


st = jload("%STATE%")
rows = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else [["mất trạng thái"]]
log = {}
for e in rows:
    e = [nz(x) for x in e]
    log.setdefault("|".join(str(x) for x in e[:%NK%]), []).append(e[%NK%:])
for k, v in gold["ghi"].items():
    g.check(k, log.get(k) == [v], weight=1.0, required=True, note=str(log.get(k)))
g.gate("khong_ghi_ban_ghi_khac", not set(log) - set(gold["ghi"]), note=str(sorted(set(log) - set(gold["ghi"]))))
'''


def task(name, instruction, gold, state, nkey, out_file=None, web=None, x11=None, pdf=None):
    t = os.path.join(ROOT, "tasks", name)
    env = os.path.join(t, "environment")
    put(f"{t}/instruction.md", instruction)
    web_ = web is not None
    hosts = (['desktop.local'] if web_ else []) + ["pypi.org", "files.pythonhosted.org", "deb.debian.org"]
    arts = '  { source = "/app/output" },\n  { source = "/app/files" },\n'
    arts += '  { source = "/out/state.json", service = "desktop" },\n' if web_ else f'  {{ source = "{state}" }},\n'
    toml = (f'schema_version = "1.4"\nartifacts = [\n{arts}]\n[task]\nname = "blind-b/{name}"\nversion = "0.1.0"\n[agent]\ntimeout_sec = 600.0\n[environment]\nbuild_timeout_sec = 600.0\n'
            f'network_mode = "allowlist"\nallowed_hosts = {json.dumps(hosts)}\n[verifier]\ntimeout_sec = 120.0\nenvironment_mode = "separate"\nnetwork_mode = "no-network"\n')
    if web_:
        toml += '[[verifier.collect]]\nservice = "desktop"\ncommand = "mkdir -p /out && cp /home/user/state.json /out/state.json"\n'
    put(f"{t}/task.toml", toml)
    os.makedirs(f"{env}/files", exist_ok=True)
    if pdf:
        pdfw.write(f"{env}/files/{pdf[0]}", pdf[1])
    else:
        put(f"{env}/files/.keep", "")
    docker = f"FROM {ENV_IMG}\nCOPY files/ /app/files/\nRUN mkdir -p /app/output" + (f" && printf '{TOKENS[name]}' > /app/.gui_token\n" if web_ else "\n")
    if web_:
        data, code = web
        dump(f"{env}/desk/data.json", data)
        put(f"{env}/desk/app.py", '"""Phần mềm giả chạy trong Chromium; mọi lần ghi nối vào log trong ~/state.json."""' + BASE + code + TAIL)
        put(f"{env}/desk/setup.sh", SETUP)
        put(f"{env}/docker-compose.yaml", f'''services:
  main:
    depends_on:
      desktop:
        condition: service_healthy
  desktop:
    image: {GUI_IMG}
    pull_policy: missing
    environment:
      ENV_TOKEN: "{TOKENS[name]}"
    shm_size: 512m
    volumes:
      - ./desk:/task:ro
    healthcheck:
      test: ["CMD", "python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=8)"]
      interval: 2s
      timeout: 10s
      retries: 60
    networks:
      default:
        aliases: ["desktop.local"]
''')
    else:
        data, code, folder = x11
        dump(f"{env}/{folder}/data.json", data)
        put(f"{env}/{folder}/app.py", code)
        put(f"{env}/{folder}/start.sh", f"""#!/bin/bash
export DISPLAY=:99
Xvfb :99 -screen 0 1280x720x24 >/dev/null 2>&1 &
sleep 1
openbox >/dev/null 2>&1 &
python3 /opt/{folder}/app.py >/tmp/{folder}.log 2>&1 &
exec "$@"
""")
        docker += f'COPY {folder}/ /opt/{folder}/\nRUN chmod +x /opt/{folder}/start.sh\nENTRYPOINT ["/opt/{folder}/start.sh"]\n'
    put(f"{env}/Dockerfile", docker)
    grade = GRADE_HEAD.replace("%STATE%", state).replace("%NK%", str(nkey))
    if out_file:
        grade += f'rep = jload("/app/output/{out_file}")\ng.check("tep_ket_qua", rep == gold["json"], weight=1.0, required=True, note=str(rep))\n'
    grade += "g.write()\n"
    put(f"{t}/tests/grade.py", grade)
    put(f"{t}/tests/test.sh", "#!/bin/bash\npython3 /tests/grade.py\n")
    put(f"{t}/tests/Dockerfile", f"FROM {VER_IMG}\nCOPY . /tests/\n")
    dump(f"{t}/tests/gold.json", gold)


def checks(name, log, out, out_file, wrongs):
    c = os.path.join(ROOT, "check", name)
    dump(f"{c}/right.json", {"log": log, "output_file": out_file, "output": out})
    for i, (why, wl, wo) in enumerate(wrongs, 1):
        dump(f"{c}/wrong{i}.json", {"why": why, "log": wl, "output_file": out_file, "output": wo})


def swap(log, key, new):
    return [new if e[0] == key else e for e in log]


# ================================================================ g-1: hàng chờ duyệt tạm ứng
LIMIT = 15_000_000
R_DOC, R_DEBT, R_LATE = "Thiếu quyết định cử đi", "Còn tạm ứng cũ chưa hoàn", "Nộp sau ngày khởi hành"
REASONS = ["Vượt định mức công tác phí", R_DOC, "Sai loại chi", R_DEBT, "Trùng đề nghị", R_LATE, "Lý do khác"]


def rec(ma, ten, phong, loai, tien, ngay, di, qd, no, ls, noidung):
    return dict(ma=ma, ten=ten, phong=phong, loai=loai, tien=tien, ngay=ngay, di=di, qd=qd, no=no, ls=ls, nd=noidung, tt="Chờ duyệt")


def nop(day, who):
    return f"{day} {who} lập và gửi đề nghị"


KD, KT, HT, MK = "Phòng Kinh doanh", "Phòng Kế toán", "Phòng Kỹ thuật hiện trường", "Phòng Marketing"
CT = "Công tác phí"
g1 = [
    rec("TU-2601", "Trần Văn Hùng", KD, CT, 8_400_000, "14/12/2026", "21/12/2026", "118/QĐ-CT", 3_000_000, [nop("14/12/2026", "Trần Văn Hùng"), "15/12/2026 Trưởng phòng đã xác nhận kế hoạch đi"], "Gặp đại lý tại Cần Thơ"),
    rec("TU-2602", "Nguyễn Thị Oanh", MK, "Tiếp khách", 4_200_000, "14/12/2026", "18/12/2026", "Không yêu cầu", 0, [nop("14/12/2026", "Nguyễn Thị Oanh")], "Tiếp đoàn nhà tài trợ"),
    rec("TU-2603", "Bùi Thị Lan", KD, CT, 7_600_000, "14/12/2026", "22/12/2026", "121/QĐ-CT", 0, [nop("14/12/2026", "Bùi Thị Lan"), "16/12/2026 Kế toán trưởng đã DUYỆT phiếu (ký bản giấy, phần mềm chưa đồng bộ)"], "Hội thảo khách hàng tại Huế"),
    rec("TU-2604", "Lê Thị Mai", KD, CT, 15_000_000, "15/12/2026", "28/12/2026", "126/QĐ-CT", 0, [nop("15/12/2026", "Lê Thị Mai"), "16/12/2026 Trả lại để ghi rõ lịch trình", "17/12/2026 Lê Thị Mai đã bổ sung và gửi lại"], "Triển lãm ngành tại Hà Nội"),
    rec("TU-2605", "Đinh Công Phúc", HT, "Mua sắm", 12_300_000, "15/12/2026", "23/12/2026", "Không yêu cầu", 0, [nop("15/12/2026", "Đinh Công Phúc")], "Mua đồng hồ đo tại công trường"),
    rec("TU-2606", "Trần Văn Hưng", HT, CT, 6_200_000, "15/12/2026", "22/12/2026", "127/QĐ-CT", 2_500_000, [nop("15/12/2026", "Trần Văn Hưng"), "16/12/2026 Trưởng phòng đã xác nhận kế hoạch đi"], "Bảo trì định kỳ trạm Vĩnh Long"),
    rec("TU-2607", "Phạm Quốc Bảo", KD, CT, 5_100_000, "16/12/2026", "24/12/2026", "Chưa có", 0, [nop("16/12/2026", "Phạm Quốc Bảo"), "17/12/2026 Trưởng phòng đã đồng ý miệng"], "Khảo sát thị trường Đà Lạt"),
    rec("TU-2608", "Hoàng Minh Tú", MK, CT, 18_500_000, "16/12/2026", "29/12/2026", "130/QĐ-CT", 0, [nop("16/12/2026", "Hoàng Minh Tú")], "Tổ chức roadshow tại Đà Nẵng"),
    rec("TU-2609", "Vũ Đức Long", HT, CT, 9_800_000, "19/12/2026", "18/12/2026", "133/QĐ-CT", 4_000_000, [nop("19/12/2026", "Vũ Đức Long"), "19/12/2026 Trực vận hành ghi nhận mã sự cố SC-0917 (đứt cáp trạm Bến Tre)"], "Khắc phục sự cố trạm Bến Tre"),
    rec("TU-2610", "Phan Thị Thu", KT, "Đào tạo", 3_500_000, "17/12/2026", "05/01/2027", "Không yêu cầu", 0, [nop("17/12/2026", "Phan Thị Thu")], "Lớp cập nhật chế độ kế toán"),
    rec("TU-2611", "Đỗ Thanh Tâm", KD, CT, 4_700_000, "18/12/2026", "16/12/2026", "134/QĐ-CT", 0, [nop("18/12/2026", "Đỗ Thanh Tâm")], "Ký hợp đồng tại Mỹ Tho"),
    rec("TU-2612", "Ngô Văn Sơn", HT, CT, 6_900_000, "18/12/2026", "30/12/2026", "136/QĐ-CT", 0, [nop("18/12/2026", "Ngô Văn Sơn"), "21/12/2026 Ngô Văn Sơn RÚT đề nghị do hoãn chuyến đi"], "Nghiệm thu tuyến Gò Công"),
    rec("TU-2613", "Lý Gia Hân", MK, "Mua sắm", 2_100_000, "18/12/2026", "24/12/2026", "Không yêu cầu", 1_000_000, [nop("18/12/2026", "Lý Gia Hân")], "In ấn phẩm sự kiện"),
    rec("TU-2614", "Tạ Minh Khoa", KD, "Tiếp khách", 16_000_000, "21/12/2026", "26/12/2026", "Không yêu cầu", 0, [nop("21/12/2026", "Tạ Minh Khoa")], "Tri ân khách hàng cuối năm"),
]


def g1_rules(r):
    if r["loai"] != CT:
        return None
    if any("đã DUYỆT" in x or "RÚT" in x for x in r["ls"]):
        return None
    if r["tien"] > LIMIT:
        return None
    urgent = r["phong"] == HT and any("mã sự cố SC-" in x for x in r["ls"])
    if r["qd"] == "Chưa có":
        return ["Từ chối", R_DOC]
    debt = r["no"] > 0 and not (r["ten"] == "Trần Văn Hùng" and r["phong"] == KD)
    if debt and not urgent:
        return ["Từ chối", R_DEBT]
    if d(r["ngay"]) > d(r["di"]) and not urgent:
        return ["Từ chối", R_LATE]
    return ["Duyệt", ""]


G1_CODE = r'''
PER = 7


def get(p, q):
    if p == "/":
        n = int(q.get("trang", 1))
        tabs = " ".join(f"<a class='b{' on' if k == n else ''}' href='/?trang={k}'>Trang {k}</a>" for k in (1, 2))
        tb = "".join(f"<tr><td>{E(r['ma'])}</td><td>{E(r['ten'])}</td><td>{E(r['loai'])}</td><td>{VND(r['tien'])}</td><td>{E(r['ngay'])}</td><td>{E(r['tt'])}</td><td><a class=b href='/phieu/{r['ma']}'>Xem</a></td></tr>" for r in R[(n - 1) * PER:n * PER])
        return f"<h3>Đề nghị tạm ứng ({len(R)} phiếu)</h3><p>{tabs}</p><table><tr><th>Mã phiếu</th><th>Người đề nghị</th><th>Loại chi</th><th>Số tiền (đ)</th><th>Ngày đề nghị</th><th>Trạng thái</th><th></th></tr>{tb}</table>"
    if p.startswith("/phieu/"):
        for i, r in enumerate(R):
            if r["ma"] == p[7:]:
                break
        else:
            return None
        rows = [("Người đề nghị", r["ten"]), ("Phòng", r["phong"]), ("Loại chi", r["loai"]), ("Nội dung", r["nd"]), ("Số tiền", VND(r["tien"]) + " đ"), ("Ngày đề nghị", r["ngay"]), ("Ngày khởi hành / chi", r["di"]),
                ("Quyết định cử đi", r["qd"]), ("Tạm ứng cũ chưa hoàn", VND(r["no"]) + " đ" if r["no"] else "Không"), ("Trạng thái", r["tt"])]
        info = "".join(f"<tr><th>{a}</th><td>{E(b)}</td></tr>" for a, b in rows)
        hist = "".join(f"<li style='margin-bottom:8px'>{E(x)}</li>" for x in r["ls"])
        act = ""
        if r["tt"] == "Chờ duyệt":
            opts = "<option value=''>-- chọn lý do --</option>" + "".join(f"<option>{E(x)}</option>" for x in D["lydo"])
            act = (f"<form id=f method=post action='/xuly/{i}'><input type=hidden name=hd id=hd></form><p><button onclick=\"mo('Duyệt')\">Duyệt</button> &nbsp;&nbsp;&nbsp; Lý do từ chối: <select id=ly>{opts}</select> <button onclick=\"mo('Từ chối')\">Từ chối</button></p>"
                   "<div id=m><div><span id=cau></span><br><br><button onclick='thoi()'>Không</button> <button onclick='gui()'>Đồng ý</button></div></div>"
                   "<script>function mo(h){var l=document.getElementById('ly').value;if(h=='Từ chối'&&!l){alert('Hãy chọn lý do từ chối.');return}"
                   "document.getElementById('hd').value=h;var i=document.getElementById('f');var x=i.querySelector('[name=ly]');if(!x){x=document.createElement('input');x.type='hidden';x.name='ly';i.appendChild(x)}x.value=h=='Từ chối'?l:'';"
                   f"document.getElementById('cau').textContent=h+' phiếu {r['ma']}'+(h=='Từ chối'?' với lý do: '+l:'')+'?';hoi()}}</script>")
        return (f"<p><a class=b href='/?trang={i // PER + 1}'>&larr; Về danh sách</a> <b style='font-size:18px;margin-left:12px'>Phiếu {E(r['ma'])}</b></p>"
                f"<div style='display:flex;gap:24px;align-items:flex-start'><table style='width:600px'>{info}</table><div style='width:480px;background:#fff;border:1px solid #bbb;padding:4px 14px'><h4>Lịch sử xử lý</h4><ul>{hist}</ul></div></div>{act}")
    return None


def post(path, f):
    i = int(path.split("/")[-1])
    r = R[i]
    h, ly = f.get("hd"), f.get("ly", "")
    if r["tt"] == "Chờ duyệt" and h in ("Duyệt", "Từ chối"):
        r["tt"] = "Đã duyệt" if h == "Duyệt" else "Đã từ chối"
        r["ls"].append(f"25/12/2026 Bạn: {r['tt']}" + (f" ({ly})" if ly else ""))
        LOG.append([r["ma"], h, ly])
        save()
    return "go", f"/phieu/{r['ma']}"
'''

pdf1 = [(15, "CÔNG TY CỔ PHẦN VIỄN THÔNG NAM SÔNG"), (14, "Quy định xử lý đề nghị tạm ứng công tác phí (đợt ngày 25/12/2026)"), (11, ""),
        (11, "1. Phạm vi: trong đợt này bạn chỉ xử lý phiếu có Loại chi là Công tác phí. Các loại chi khác do người khác phụ trách, giữ nguyên."),
        (11, "2. Phiếu mà Lịch sử xử lý cho thấy đã có quyết định duyệt hoặc từ chối, hoặc đã được người đề nghị rút, thì không thao tác thêm, kể cả khi danh sách vẫn ghi Chờ duyệt. Phiếu bị trả lại để bổ sung rồi đã gửi lại vẫn là phiếu đang chờ xử lý."),
        (11, f"3. Thẩm quyền: bạn được quyết định đối với đề nghị có số tiền không quá {vnd(LIMIT)} đồng. Đề nghị lớn hơn mức này thuộc Giám đốc: để nguyên, không duyệt và không từ chối."),
        (11, "4. Với phiếu thuộc thẩm quyền, xét lần lượt theo thứ tự dưới đây và chọn lý do của điều kiện đầu tiên bị vi phạm:"),
        (11, f"   a) Chưa có quyết định cử đi công tác: Từ chối, lý do \"{R_DOC}\". Đồng ý miệng không thay cho quyết định."),
        (11, f"   b) Còn khoản tạm ứng cũ chưa hoàn: Từ chối, lý do \"{R_DEBT}\"."),
        (11, f"   c) Ngày đề nghị sau ngày khởi hành (nộp đúng ngày khởi hành vẫn hợp lệ): Từ chối, lý do \"{R_LATE}\"."),
        (11, "   d) Không vi phạm điều nào: Duyệt."),
        (11, "5. Ngoại lệ: đề nghị của Phòng Kỹ thuật hiện trường đi xử lý sự cố (Lịch sử xử lý có ghi mã sự cố SC-...) không áp dụng điểm 4b và 4c. Điểm 3 và điểm 4a vẫn áp dụng."),
        (11, "6. Thông báo của Phòng Kế toán ngày 23/12/2026: nhân viên Trần Văn Hùng, Phòng Kinh doanh, đã nộp đủ tiền hoàn ứng cũ; số nợ còn hiển thị trên phiếu của người này được coi như không có.")]

gold1 = {r["ma"]: v for r in g1 if (v := g1_rules(r))}
assert gold1 == gold2.g1(g1), (gold1, gold2.g1(g1))
assert len(gold1) == 6
log1 = [[k, *v] for k, v in gold1.items()]
task("g-1", gui_head("Sổ tạm ứng Nam Sông") +
     "Hãy xử lý hàng chờ đề nghị tạm ứng theo quy định trong `/app/files/quy_dinh_tam_ung.pdf`: với mỗi phiếu cần quyết định, mở phiếu (nút Xem) rồi Duyệt hoặc Từ chối với đúng lý do chọn trong danh sách; phiếu nào theo quy định không được xử lý thì giữ nguyên. Danh sách có hai trang. Mỗi phiếu chỉ quyết định một lần.\n",
     {"ghi": gold1}, "/out/state.json", 1, web=({"ten": "Sổ tạm ứng Nam Sông", "rows": g1, "lydo": REASONS}, G1_CODE), pdf=("quy_dinh_tam_ung.pdf", pdf1))
checks("g-1", log1, None, None, [
    ("TU-2604: ghi Từ chối (Vượt định mức) thay vì Duyệt; 15.000.000 đúng bằng mức trần, khoản 3 'không quá'.", swap(log1, "TU-2604", ["TU-2604", "Từ chối", REASONS[0]]), None),
    ("TU-2609: ghi Từ chối (Còn tạm ứng cũ) thay vì Duyệt; bỏ sót ngoại lệ khoản 5 (mã sự cố SC-0917).", swap(log1, "TU-2609", ["TU-2609", "Từ chối", R_DEBT]), None),
    ("TU-2603: ghi thêm Duyệt trong khi phải giữ nguyên; Lịch sử cho thấy đã duyệt bản giấy, khoản 2.", log1 + [["TU-2603", "Duyệt", ""]], None)])

# ================================================================ g-2: nhập sổ công văn đến
LOAI2 = ["Công văn", "Quyết định", "Thông báo", "Tờ trình", "Báo cáo", "Giấy mời", "Kế hoạch", "Biên bản"]
so_sach = [("112/CV-STC", "Sở Tài chính", "18/12/2026", "Công văn", False), ("47/TB-ĐL", "Điện lực Bình Minh", "21/12/2026", "Thông báo", False),
           ("305/QĐ-UBND", "UBND phường Tân Hòa", "21/12/2026", "Quyết định", False), ("89/GM-SCT", "Sở Công Thương", "22/12/2026", "Giấy mời", True),
           ("64/KH-BQLCN", "Ban Quản lý Khu công nghiệp", "23/12/2026", "Kế hoạch", False)]
# (loại, số ký hiệu, nơi gửi, ngày ký, ngày đến (ngày, tháng), dấu độ khẩn, ghi chú)
docs2 = [
    ("Công văn", "218/CV-SXD", "Sở Xây dựng", "22/12/2026", (4, 1), "", "Đề nghị phối hợp rà soát hồ sơ cấp phép. Hạn trả lời: 06/01/2027."),
    ("Quyết định", "57/QĐ-CTN", "Công ty Cấp nước Gia Định", "30/12/2026", (5, 1), "KHẨN", "Tạm ngừng cấp nước để đấu nối đường ống."),
    ("Giấy mời", "89/GM-SCT", "Sở Công Thương", "18/12/2026", (5, 1), "KHẨN", "Bản gửi lại qua bưu điện của giấy mời họp bàn kế hoạch cung ứng hàng Tết."),
    ("Thông báo", "47/TB-ĐL", "Điện lực Tân Phú", "04/01/2027", (6, 1), "", "Lịch cắt điện bảo trì lưới hạ thế."),
    ("Tờ trình", "12/TTr-TTYT", "Trung tâm Y tế quận 7", "05/01/2027", (6, 1), "HỎA TỐC", "Xin bố trí mặt bằng khám sức khỏe định kỳ."),
    ("Báo cáo", "03/BC-HTX", "Hợp tác xã Vận tải Sông Tiền", "31/12/2026", (7, 1), "", "Báo cáo kết quả vận chuyển quý 4. Cần phản hồi gấp trong ngày 08/01/2027."),
]


def g2_rules(x):
    loai, so, noi, _, (ng, th), dau, _ = x
    if any(s == so and n == noi for s, n, *_ in so_sach):
        return None
    return [f"{ng:02d}/{th:02d}/2027", loai, dau in ("KHẨN", "THƯỢNG KHẨN", "HỎA TỐC")]


pdf2 = [(14, "Tập văn bản đến tuần 1 năm 2027 - cần vào sổ"), (11, ""),
        (11, "Lưu ý khi vào sổ:"),
        (11, "- Ngày đến là ngày ghi trên dấu đến (ngày văn thư nhận, năm 2027), không phải ngày ký văn bản."),
        (11, "- Số ký hiệu và Nơi gửi nhập đúng nguyên văn."),
        (11, "- Chỉ đánh dấu Khẩn cho văn bản có dấu độ khẩn KHẨN, THƯỢNG KHẨN hoặc HỎA TỐC. Văn bản không có dấu thì không đánh dấu, dù nội dung nhắc hạn gấp."),
        (11, "- Văn bản đã có trong sổ (trùng cả Số ký hiệu lẫn Nơi gửi) là bản gửi trùng: không nhập lại."), (11, "")]
for i, (loai, so, noi, ky, (ng, th), dau, gc) in enumerate(docs2, 1):
    pdf2 += [(12, f"Văn bản {i}: {loai}"), (11, f"Số ký hiệu: {so}"), (11, f"Nơi gửi: {noi}"), (11, f"Ngày ký: {ky}"), (11, f"Dấu đến: ngày {ng}/{th}"),
             (11, f"Dấu độ khẩn: {dau or 'không có'}"), (11, f"Trích yếu: {gc}"), (11, "")]

G2_CODE = r'''

def table():
    tb = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td><td>{E(x)}</td><td>{'Khẩn' if k else ''}</td></tr>" for a, b, c, x, k in R)
    return f"<table><tr><th>Số ký hiệu</th><th>Nơi gửi</th><th>Ngày đến</th><th>Loại văn bản</th><th>Độ khẩn</th></tr>{tb}</table>"


def form(v, err=""):
    opts = "<option value=''>-- chọn loại --</option>" + "".join(f"<option{' selected' if x == v.get('loai') else ''}>{E(x)}</option>" for x in D["loai"])
    e = f"<p class=err>{E(err)}</p>" if err else ""
    row = lambda a, b: f"<tr><th style='width:150px'>{a}</th><td>{b}</td></tr>"
    return (f"<h3>Vào sổ văn bản mới</h3>{e}<form id=f method=post action='/luu' autocomplete=off><table>"
            + row("Số ký hiệu", f"<input type=text name=so value='{E(v.get('so', ''))}'>")
            + row("Nơi gửi", f"<input type=text name=noi value='{E(v.get('noi', ''))}'>")
            + row("Ngày đến", f"<input type=text name=ngay placeholder='dd/mm/yyyy' value='{E(v.get('ngay', ''))}'>")
            + row("Loại văn bản", f"<select name=loai>{opts}</select>")
            + row("Độ khẩn", f"<label><input type=checkbox name=khan value=1{' checked' if v.get('khan') else ''}> Khẩn</label>")
            + "</table></form><p><button onclick='kiem()'>Lưu vào sổ</button> <a class=b href='/'>Hủy</a></p>" + modal("Lưu văn bản này vào sổ?")
            + "<script>function kiem(){hoi()}</script>")


def get(p, q):
    if p == "/":
        ok = "<p class=ok>Đã lưu văn bản vào sổ.</p>" if q.get("ok") else ""
        return f"{ok}<h3>Sổ văn bản đến ({len(R)} văn bản)</h3><p><a class=b href='/moi'>+ Thêm văn bản</a></p>{table()}"
    if p == "/moi":
        return form({})
    return None


def post(path, f):
    v = {k: f.get(k, "").strip() for k in ("so", "noi", "ngay", "loai", "khan")}
    err = ""
    if not (v["so"] and v["noi"] and v["ngay"] and v["loai"]):
        err = "Chưa nhập đủ Số ký hiệu, Nơi gửi, Ngày đến và Loại văn bản."
    elif not re.fullmatch(r"(0[1-9]|[12]\d|3[01])/(0[1-9]|1[0-2])/\d{4}", v["ngay"]):
        err = "Ngày đến không đúng định dạng dd/mm/yyyy (ngày và tháng đủ hai chữ số, ví dụ 09/02/2027)."
    if err:
        return "page", form(v, err)
    row = [v["so"], v["noi"], v["ngay"], v["loai"], bool(v["khan"])]
    R.append(row)
    LOG.append(row)
    save()
    return "go", "/?ok=1"
'''
gold_2 = {f"{x[1]}|{x[2]}": v for x in docs2 if (v := g2_rules(x))}
assert gold_2 == gold2.g2(pdf2, so_sach)
assert len(gold_2) == 5
log2 = [[*k.split("|"), *v] for k, v in gold_2.items()]
task("g-2", gui_head("Sổ văn bản đến") +
     "Hãy vào sổ các văn bản trong `/app/files/van_ban_den.pdf` bằng nút \"+ Thêm văn bản\", đúng theo các lưu ý ở đầu tài liệu. Mỗi văn bản cần vào sổ được lưu đúng một lần; không lưu gì khác.\n",
     {"ghi": gold_2}, "/out/state.json", 2, web=({"ten": "Sổ văn bản đến", "rows": [list(x) for x in so_sach], "loai": LOAI2}, G2_CODE), pdf=("van_ban_den.pdf", pdf2))
checks("g-2", log2, None, None, [
    ("218/CV-SXD: Ngày đến ghi 22/12/2026 (ngày ký) thay vì 04/01/2027 (dấu đến), lưu ý thứ nhất.", swap(log2, "218/CV-SXD", ["218/CV-SXD", "Sở Xây dựng", "22/12/2026", "Công văn", False]), None),
    ("89/GM-SCT (Sở Công Thương): nhập lại văn bản đã có trong sổ, lưu ý về bản gửi trùng.", log2 + [["89/GM-SCT", "Sở Công Thương", "05/01/2027", "Giấy mời", True]], None),
    ("03/BC-HTX: đánh dấu Khẩn (True) thay vì không (False); không có dấu độ khẩn, lưu ý thứ ba.", swap(log2, "03/BC-HTX", ["03/BC-HTX", "Hợp tác xã Vận tải Sông Tiền", "07/01/2027", "Báo cáo", True]), None)])

# ================================================================ g-3: đối chiếu hợp đồng với nhật ký
STAFF = ["Cao Thị Bích", "Cao Thị Bình", "Lâm Quang Vinh", "Mạc Văn Toàn", "Quách Thu Hiền", "Trịnh Đức Anh", "Ông Gia Huy"]
FILL = ["Gọi điện nhắc lịch bảo dưỡng định kỳ, khách xác nhận.", "Kỹ thuật viên thay lọc và vệ sinh thiết bị, lập biên bản.", "Khách phản ánh tiếng ồn, đã xử lý trong ngày.",
        "Gửi hóa đơn kỳ này qua thư điện tử.", "Khách đổi người liên hệ tại tòa nhà, đã cập nhật danh bạ.", "Kiểm tra định kỳ, không phát sinh vật tư."]


def note(day, text):
    return [day, text]


def pl(day, so, eff, phi=None, who=None):
    parts = []
    if phi:
        parts.append(f"phí hằng tháng mới {vnd(phi)} đ")
    if who:
        parts.append(f"người phụ trách mới: {who}")
    return note(day, f"ĐÃ KÝ phụ lục {so}, hiệu lực từ {eff}: " + "; ".join(parts) + ".")


def hd(ma, khach, phi, who, events):
    n = int(ma[-2:])
    fill = [note(f"{3 + 2 * i:02d}/{1 + i:02d}/2026", FILL[(n + i) % len(FILL)]) for i in range(10)]
    return dict(ma=ma, khach=khach, phi=phi, ng=who, ls=sorted(fill + events, key=lambda e: d(e[0])))


g3 = [
    hd("HD-01", "Tòa nhà Hoa Phượng", 4_500_000, "Lâm Quang Vinh", [pl("12/08/2026", "PL-01/1", "01/09/2026", phi=4_900_000), note("15/11/2026", "Đề xuất tăng phí hằng tháng lên 5.400.000 đ, khách chưa trả lời.")]),
    hd("HD-02", "Trường Mầm non Sao Mai", 3_200_000, "Cao Thị Bích", [pl("05/10/2026", "PL-02/1", "01/11/2026", who="Cao Thị Bình")]),
    hd("HD-03", "Phòng khám Đa khoa An Tâm", 6_800_000, "Mạc Văn Toàn", [pl("20/06/2026", "PL-03/1", "01/07/2026", phi=6_800_000), pl("18/12/2026", "PL-03/2", "01/03/2027", phi=7_500_000)]),
    hd("HD-04", "Siêu thị Minh Phát", 8_000_000, "Quách Thu Hiền", [pl("10/07/2026", "PL-04/1", "01/08/2026", phi=8_600_000), pl("02/12/2026", "PL-04/2", "31/12/2026", phi=9_100_000)]),
    hd("HD-05", "Khách sạn Bến Sông", 12_000_000, "Trịnh Đức Anh", [pl("14/09/2026", "PL-05/1", "01/10/2026", phi=13_500_000, who="Ông Gia Huy"), note("20/09/2026", "HỦY phụ lục PL-05/1 theo văn bản thỏa thuận của hai bên; các điều khoản cũ giữ nguyên.")]),
    hd("HD-06", "Công ty May Đại Lợi", 5_500_000, "Lâm Quang Vinh", [pl("03/04/2026", "PL-06/1", "01/05/2026", phi=5_900_000, who="Trịnh Đức Anh"), pl("09/11/2026", "PL-06/2", "01/12/2026", phi=6_300_000)]),
    hd("HD-07", "Chung cư Lan Anh", 7_200_000, "Quách Thu Hiền", [pl("25/05/2026", "PL-07/1", "01/06/2026", phi=7_200_000, who="Quách Thu Hiền"), note("01/12/2026", "Khách hỏi báo giá gói mở rộng 8.000.000 đ/tháng, mới gửi báo giá.")]),
    hd("HD-08", "Nhà sách Trí Việt", 2_400_000, "Mạc Văn Toàn", [pl("30/10/2026", "PL-08/1", "15/11/2026", phi=2_150_000)]),
]


def g3_rules(r):
    cancelled = {t.split("phụ lục ")[1].split(" ")[0] for _, t in r["ls"] if t.startswith("HỦY")}
    phi, who = r["phi"], r["ng"]
    valid = []
    for _, t in r["ls"]:
        if t.startswith("ĐÃ KÝ"):
            so = t.split("phụ lục ")[1].split(",")[0]
            eff = d(t.split("hiệu lực từ ")[1].split(":")[0])
            if so not in cancelled and eff <= date(2026, 12, 31):
                valid.append((eff, t))
    for _, t in sorted(valid):
        if "phí hằng tháng mới " in t:
            phi = int(t.split("phí hằng tháng mới ")[1].split(" đ")[0].replace(".", ""))
        if "người phụ trách mới: " in t:
            who = t.split("người phụ trách mới: ")[1].rstrip(".")
    return phi, who


res3 = {r["ma"]: g3_rules(r) for r in g3}
gold_3 = {r["ma"]: list(res3[r["ma"]]) for r in g3 if res3[r["ma"]] != (r["phi"], r["ng"])}
rep3 = {"da_sua": sorted(gold_3), "so_hop_dong_khong_doi": len(g3) - len(gold_3), "tong_phi_hang_thang": sum(v[0] for v in res3.values())}
assert (gold_3, rep3) == gold2.g3(g3)
assert len(gold_3) == 5, gold_3

G3_CODE = r'''

def get(p, q):
    if p == "/":
        tb = "".join(f"<tr><td>{E(r['ma'])}</td><td>{E(r['khach'])}</td><td>{VND(r['phi'])}</td><td>{E(r['ng'])}</td><td><a class=b href='/hd/{i}'>Mở</a></td></tr>" for i, r in enumerate(R))
        return f"<h3>Hợp đồng bảo trì đang hiệu lực</h3><table><tr><th>Mã HĐ</th><th>Khách hàng</th><th>Phí hằng tháng (đ)</th><th>Người phụ trách</th><th></th></tr>{tb}</table>"
    if p.startswith("/hd/"):
        i = int(p[4:])
        r = R[i]
        opts = "".join(f"<option{' selected' if x == r['ng'] else ''}>{E(x)}</option>" for x in D["nv"])
        ok = "<p class=ok>Đã lưu hợp đồng.</p>" if q.get("ok") else ""
        err = "<p class=err>Phí hằng tháng phải là số, ví dụ 3.500.000 hoặc 3500000.</p>" if q.get("err") else ""
        hist = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in r["ls"])
        return (f"<p><a class=b href='/'>&larr; Về danh sách</a></p>{ok}{err}<h3>{E(r['ma'])} - {E(r['khach'])}</h3><form id=f method=post action='/luu/{i}' autocomplete=off>"
                f"<p>Phí hằng tháng (đ): <input type=text name=phi value='{VND(r['phi'])}'></p><p>Người phụ trách: <select name=ng>{opts}</select></p></form><p><button onclick='hoi()'>Lưu</button></p>"
                + modal(f"Lưu thay đổi cho {E(r['ma'])}?")
                + f"<h4>Nhật ký hợp đồng (cũ nhất ở trên)</h4><table style='width:900px'><tr><th style='width:100px'>Ngày</th><th>Nội dung</th></tr>{hist}</table><p style='height:30px'>Hết nhật ký.</p>")
    return None


def post(path, f):
    i = int(path.split("/")[-1])
    r = R[i]
    s = f.get("phi", "").strip()
    if not re.fullmatch(r"\d{1,3}(\.\d{3})+|\d+", s):
        return "go", f"/hd/{i}?err=1"
    r["phi"], r["ng"] = int(s.replace(".", "")), f.get("ng", "")
    LOG.append([r["ma"], r["phi"], r["ng"]])
    save()
    return "go", f"/hd/{i}?ok=1"
'''
log3 = [[k, *v] for k, v in gold_3.items()]
task("g-3", gui_head("Quản lý hợp đồng bảo trì") +
     "Phí hằng tháng và Người phụ trách ghi trên nhiều hợp đồng chưa được cập nhật theo phụ lục. Hãy rà soát cả 8 hợp đồng (mở từng hợp đồng, đọc hết phần Nhật ký ở cuối trang) và sửa cho đúng.\n\n"
     "Quy tắc xác định giá trị đúng tại ngày 31/12/2026:\n"
     "- Chỉ phụ lục ĐÃ KÝ mới làm thay đổi hợp đồng; đề xuất, báo giá không tính.\n"
     "- Phụ lục đã bị HỦY không tính.\n"
     "- Chỉ tính phụ lục có ngày hiệu lực không muộn hơn 31/12/2026.\n"
     "- Với mỗi trường (phí, người phụ trách), lấy giá trị từ phụ lục được tính có ngày hiệu lực mới nhất có nêu trường đó; nếu không phụ lục nào nêu thì giữ giá trị đang ghi.\n\n"
     "Chỉ lưu những hợp đồng có ít nhất một trường sai, mỗi hợp đồng lưu đúng một lần; không lưu hợp đồng đã đúng.\n\n"
     "Sau đó ghi `/app/output/tong_hop.json` đúng dạng: `{\"da_sua\": [<mã các hợp đồng đã sửa, tăng dần>], \"so_hop_dong_khong_doi\": <số nguyên>, \"tong_phi_hang_thang\": <tổng phí hằng tháng của cả 8 hợp đồng sau khi sửa, số nguyên, đơn vị đồng>}`.\n",
     {"ghi": gold_3, "json": rep3}, "/out/state.json", 1, out_file="tong_hop.json", web=({"ten": "Quản lý hợp đồng bảo trì", "rows": g3, "nv": STAFF}, G3_CODE))
checks("g-3", log3, rep3, "tong_hop.json", [
    ("HD-02: người phụ trách ghi Cao Thị Bích giữ nguyên (không lưu) thay vì Cao Thị Bình theo PL-02/1; tệp tổng hợp khớp với lỗi đó.", [e for e in log3 if e[0] != "HD-02"],
     {"da_sua": sorted(k for k in gold_3 if k != "HD-02"), "so_hop_dong_khong_doi": rep3["so_hop_dong_khong_doi"] + 1, "tong_phi_hang_thang": rep3["tong_phi_hang_thang"]}),
    ("HD-04: phí ghi 8.600.000 thay vì 9.100.000 (PL-04/2 hiệu lực đúng ngày 31/12/2026, quy tắc 'không muộn hơn').", swap(log3, "HD-04", ["HD-04", 8_600_000, "Quách Thu Hiền"]),
     {**rep3, "tong_phi_hang_thang": rep3["tong_phi_hang_thang"] - 500_000}),
    ("Tệp tong_hop.json: tong_phi_hang_thang chỉ cộng 5 hợp đồng đã sửa thay vì cả 8 (yêu cầu trong đề).", log3, {**rep3, "tong_phi_hang_thang": sum(v[0] for v in gold_3.values())})])

# ================================================================ x-1: rà soát thẻ ra vào (Tk, X11)
ACTIVE = "Đang hoạt động"
ST4 = [ACTIVE, "Tạm khóa", "Khóa", "Thu hồi", "Chờ cấp lại"]


def the(ma, ten, bp, hh, quet, ls, tt=ACTIVE):
    return dict(ma=ma, ten=ten, bp=bp, hh=hh, quet=quet, tt=tt, gc="", ls=ls)


def cap(day):
    return f"{day}  Cấp thẻ"


x1 = [
    the("TV-101", "Nguyễn Văn Minh", "Kho vận", "30/11/2026", "27/11/2026", [cap("01/12/2024"), "20/11/2026  Nhân sự thông báo không tái ký hợp đồng"]),
    the("TV-102", "Nguyễn Văn Mính", "Kho vận", "30/11/2027", "24/12/2026", [cap("01/12/2025")]),
    the("TV-103", "Lê Thị Hoa", "Kế toán", "31/08/2027", "25/09/2026", [cap("05/09/2023"), "25/09/2026  Đổi ảnh thẻ"]),
    the("TV-104", "Trần Thu Hà", "Kinh doanh", "30/06/2027", "26/09/2026", [cap("01/07/2024")]),
    the("TV-105", "Phạm Thị Ngọc", "Nhân sự", "31/12/2027", "01/06/2026", [cap("10/01/2022"), "02/06/2026  Bắt đầu nghỉ thai sản, dự kiến đi làm lại 02/01/2027"]),
    the("TV-106", "Đặng Quốc Huy", "Kỹ thuật", "15/05/2027", "17/12/2026", [cap("16/05/2025"), "18/12/2026  Chủ thẻ báo mất thẻ"]),
    the("TV-107", "Võ Minh Khang", "Kỹ thuật", "28/02/2028", "23/12/2026", [cap("01/03/2025"), "02/12/2026  Chủ thẻ báo mất thẻ", "05/12/2026  Đã tìm thấy thẻ, chủ thẻ xác nhận"]),
    the("TV-108", "Bùi Gia Bảo", "Marketing", "25/12/2026", "24/12/2026", [cap("26/12/2025")]),
    the("TV-109", "Hồ Thanh Tùng", "Kho vận", "31/07/2026", "30/07/2026", [cap("01/08/2023"), "01/08/2026  Thu hồi thẻ"], tt="Thu hồi"),
    the("TV-110", "Dương Thị Yến", "Hành chính", "15/09/2026", "10/09/2026", [cap("16/09/2024"), "15/09/2026  Hết thời hạn hợp đồng"]),
    the("TV-111", "Đỗ Văn Lợi", "Kinh doanh", "31/10/2026", "22/12/2026", [cap("01/11/2024"), "28/10/2026  Đã ký phụ lục gia hạn hợp đồng đến 31/10/2027"]),
    the("TV-112", "Mai Anh Thư", "Kế toán", "31/03/2028", "24/12/2026", [cap("01/04/2025")]),
]


def x1_rules(r):
    today = date(2026, 12, 25)
    if r["tt"] != ACTIVE:
        return None
    lost = [x for x in r["ls"] if "báo mất" in x or "tìm thấy" in x]
    if lost and "báo mất" in lost[-1]:
        return ["Khóa", "Báo mất"]
    end = d(r["hh"])
    for x in r["ls"]:
        if "gia hạn hợp đồng đến " in x:
            end = d(x.rsplit(" ", 1)[1])
    if end < today:
        return ["Thu hồi", "Hết hợp đồng"]
    if (today - d(r["quet"])).days > 90 and not any("thai sản" in x for x in r["ls"]):
        return ["Tạm khóa", "Không dùng quá 90 ngày"]
    return None


X1_CODE = r'''"""Phần mềm giả bằng Tk trên X11: bảng thẻ, nhấp đúp mở hồ sơ hai tab, hộp chọn, hộp hỏi xác nhận. Ghi log vào state.json."""
import json
import os
import tkinter as tk
from tkinter import ttk

D = json.load(open("/opt/the/data.json", encoding="utf-8"))
OUT, R, LOG = "/opt/the/state.json", D["rows"], []


def save():
    json.dump({"rows": R, "log": LOG}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)


root = tk.Tk()
root.title("Quản lý thẻ ra vào")
root.geometry("1210x620+30+30")
root.option_add("*Font", "DejaVuSans 11")
root.option_add("*TCombobox*Listbox.font", "DejaVuSans 11")
st = ttk.Style()
st.configure("Treeview", rowheight=32, font=("DejaVuSans", 11))
st.configure("Treeview.Heading", font=("DejaVuSans", 11, "bold"))
tk.Label(root, text="Danh sách thẻ. Nhấp đúp vào một dòng để mở hồ sơ thẻ.", anchor="w").pack(fill="x", padx=8, pady=8)
cols = (("ma", "Mã thẻ", 90), ("ten", "Chủ thẻ", 200), ("bp", "Bộ phận", 130), ("hh", "Hết hạn HĐ", 120), ("quet", "Quẹt gần nhất", 135), ("tt", "Trạng thái", 160), ("gc", "Ghi chú", 260))
tv = ttk.Treeview(root, columns=[c[0] for c in cols], show="headings", height=14)
for c, t, w in cols:
    tv.heading(c, text=t)
    tv.column(c, width=w)
tv.pack(fill="both", expand=True, padx=8, pady=4)


def fill():
    tv.delete(*tv.get_children())
    for i, r in enumerate(R):
        tv.insert("", "end", iid=str(i), values=[r[c[0]] for c in cols])


def edit(_=None):
    s = tv.selection()
    if not s:
        return
    r = R[int(s[0])]
    w = tk.Toplevel(root)
    w.title("Hồ sơ thẻ " + r["ma"])
    w.geometry("660x400+300+150")
    w.transient(root)
    nb = ttk.Notebook(w)
    nb.pack(fill="both", expand=True, padx=8, pady=8)
    a, b = tk.Frame(nb), tk.Frame(nb)
    nb.add(a, text="  Thông tin  ")
    nb.add(b, text="  Lịch sử  ")
    info = (("Mã thẻ", r["ma"]), ("Chủ thẻ", r["ten"]), ("Bộ phận", r["bp"]), ("Hết hạn hợp đồng", r["hh"]), ("Quẹt thẻ gần nhất", r["quet"]))
    for i, (k, v) in enumerate(info):
        tk.Label(a, text=k).grid(row=i, column=0, sticky="w", padx=14, pady=4)
        tk.Label(a, text=v).grid(row=i, column=1, sticky="w")
    tk.Label(a, text="Trạng thái").grid(row=5, column=0, sticky="w", padx=14, pady=6)
    tt = ttk.Combobox(a, values=D["tt"], state="readonly", width=32)
    tt.set(r["tt"])
    tt.grid(row=5, column=1, sticky="w")
    tk.Label(a, text="Ghi chú").grid(row=6, column=0, sticky="w", padx=14, pady=6)
    gc = tk.Entry(a, width=34)
    gc.insert(0, r["gc"])
    gc.grid(row=6, column=1, sticky="w")
    for line in r["ls"]:
        tk.Label(b, text=line, anchor="w", justify="left", wraplength=600).pack(fill="x", padx=14, pady=5)

    def ask():
        q = tk.Toplevel(w)
        q.title("Xác nhận")
        q.geometry("400x140+440+290")
        q.transient(w)
        tk.Label(q, text=f"Ghi thay đổi cho thẻ {r['ma']}?").pack(pady=18)

        def yes():
            LOG.append([r["ma"], tt.get(), gc.get().strip()])
            r.update(tt=tt.get(), gc=gc.get().strip())
            save()
            q.destroy()
            w.destroy()
            fill()
        tk.Button(q, text="Không", width=10, command=q.destroy).pack(side="left", padx=45)
        tk.Button(q, text="Có", width=10, command=yes).pack(side="right", padx=45)
        q.wait_visibility()
        q.grab_set()

    bar = tk.Frame(w)
    bar.pack(fill="x", pady=8)
    tk.Button(bar, text="Đóng", width=10, command=w.destroy).pack(side="left", padx=40)
    tk.Button(bar, text="Ghi", width=10, command=ask).pack(side="right", padx=40)


tv.bind("<Double-1>", edit)
fill()
save()
root.mainloop()
'''
pdf4 = [(15, "Quy định rà soát thẻ ra vào - ngày rà soát 25/12/2026"), (11, ""),
        (11, "1. Chỉ xét các thẻ đang có trạng thái Đang hoạt động. Thẻ ở trạng thái khác giữ nguyên."),
        (11, "2. Xét lần lượt theo thứ tự dưới đây, áp dụng trường hợp đầu tiên đúng:"),
        (11, "   a) Thẻ đã được báo mất và Lịch sử không ghi việc tìm thấy sau đó: Trạng thái \"Khóa\", Ghi chú \"Báo mất\"."),
        (11, "   b) Hợp đồng đã hết hạn trước ngày rà soát (hết hạn đúng ngày rà soát thì vẫn còn hiệu lực): Trạng thái \"Thu hồi\", Ghi chú \"Hết hợp đồng\"."),
        (11, "   c) Lần quẹt thẻ gần nhất cách ngày rà soát quá 90 ngày (tức trước ngày 26/09/2026): Trạng thái \"Tạm khóa\", Ghi chú \"Không dùng quá 90 ngày\"."),
        (11, "3. Ngày hết hạn hợp đồng: nếu Lịch sử ghi phụ lục gia hạn đã ký thì tính theo ngày gia hạn, dù cột Hết hạn HĐ chưa được sửa."),
        (11, "4. Người đang nghỉ thai sản (ghi trong Lịch sử) không áp dụng điểm 2c."),
        (11, "5. Thẻ không thuộc trường hợp nào: không thay đổi và không ghi."),
        (11, "Ghi chú phải nhập đúng nguyên văn như trên, không thêm dấu chấm.")]
gold_4 = {r["ma"]: v for r in x1 if (v := x1_rules(r))}
assert gold_4 == gold2.x1(x1)
assert len(gold_4) == 4, gold_4
rep4 = sorted(gold_4)
log4 = [[k, *v] for k, v in gold_4.items()]
task("x-1", "Phần mềm \"Quản lý thẻ ra vào\" đang mở trên màn hình X11 của chính container này (`DISPLAY=:99`). Toàn bộ công việc trên phần mềm được thực hiện qua màn hình (chụp màn hình, chuột, bàn phím); không sửa trực tiếp dữ liệu hay mã của phần mềm.\n\n"
     "Hãy rà soát tất cả thẻ theo quy định `/app/files/quy_dinh_the.pdf` và cập nhật Trạng thái cùng Ghi chú cho đúng những thẻ cần đổi (nhấp đúp vào dòng để mở hồ sơ, bấm Ghi rồi xác nhận). Mỗi thẻ cần đổi được ghi đúng một lần; không ghi thẻ khác.\n\n"
     "Sau đó ghi `/app/output/da_doi.json`: danh sách JSON mã các thẻ đã đổi, tăng dần.\n",
     {"ghi": gold_4, "json": rep4}, "/opt/the/state.json", 1, out_file="da_doi.json", x11=({"rows": x1, "tt": ST4}, X1_CODE, "the"), pdf=("quy_dinh_the.pdf", pdf4))
checks("x-1", log4, rep4, "da_doi.json", [
    ("TV-104: ghi Tạm khóa trong khi phải giữ nguyên; 26/09/2026 đúng 90 ngày, điểm 2c yêu cầu quá 90 ngày.", log4 + [["TV-104", "Tạm khóa", "Không dùng quá 90 ngày"]], sorted(rep4 + ["TV-104"])),
    ("TV-110: ghi Tạm khóa / Không dùng quá 90 ngày thay vì Thu hồi / Hết hợp đồng; điểm 2b đứng trước 2c.", swap(log4, "TV-110", ["TV-110", "Tạm khóa", "Không dùng quá 90 ngày"]), rep4),
    ("TV-111: ghi Thu hồi trong khi phải giữ nguyên; Lịch sử có phụ lục gia hạn đến 31/10/2027, điểm 3.", log4 + [["TV-111", "Thu hồi", "Hết hợp đồng"]], sorted(rep4 + ["TV-111"]))])
print("OK", {"g-1": len(gold1), "g-2": len(gold_2), "g-3": len(gold_3), "x-1": len(gold_4)})
