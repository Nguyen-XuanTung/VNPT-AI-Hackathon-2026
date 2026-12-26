"""Sinh bộ đề giữ kín v4 (nhóm a). Chạy: python gen.py  -> tự chạy lại trong image chấm (có openpyxl, docx, pillow, soffice), không mạng.
Kết quả tất định; ghi vào tasks/ và check/ cạnh file này."""
import csv
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

ENV = "vnptaihackathon/track2-env-base@sha256:3737df3e0e3b27601753ce36c12c8a294d7f513aca2f153b4983cfc2410f2c41"
VER = "vnptaihackathon/track2-verifier-base@sha256:3e849538653f22ad62a3fa8a6d5ad44bafc24c1e001d19df48825a36159c2148"
ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True

if not os.environ.get("V4_TRONG_IMAGE"):
    run = lambda im, *cmd: subprocess.run(["docker", "run", "--rm", "--name", "v4blinda-gen", "--network", "none", "--memory", "900m", "-e", "V4_TRONG_IMAGE=1", "-e", "HOME=/tmp", "-e", "PYTHONUTF8=1",
                                           "-v", f"{ROOT.as_posix()}:/w", "-w", "/w", "--entrypoint", cmd[0], im, *cmd[1:]]).returncode
    rc = 0
    for t in sys.argv[1:] or ["f-1", "f-2", "f-3", "s-1", "w-1", "w-2"]:
        c = run(VER, "python3", "/w/gen.py", t)
        if c == 7:  # thiếu PDF: đổi docx sang pdf bằng soffice của env-base rồi chạy lại
            run(ENV, "sh", "-c", "cd /w/_pdf && for f in *.docx; do [ -f ${f%.docx}.pdf ] || soffice --headless --convert-to pdf $f >/dev/null 2>&1; rm -f $f; done")
            c = run(VER, "python3", "/w/gen.py", t)
        rc = rc or c
    sys.exit(rc)

import docx  # noqa: E402
import openpyxl  # noqa: E402
from docx.shared import Pt  # noqa: E402
from openpyxl.styles import Font  # noqa: E402

sys.path.insert(0, str(ROOT))
import second as S  # noqa: E402

J = lambda o: json.dumps(o, ensure_ascii=False)
F = lambda d: d.strftime("%d/%m/%Y")
P = lambda s: date(int(s[6:]), int(s[3:5]), int(s[:2]))
DAY = timedelta(days=1)


# ---------- ghi file tất định ----------
def fix_zip(raw):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as a, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as b:
        for n in sorted(a.namelist()):
            x = a.read(n)
            if n == "docProps/core.xml":
                x = re.sub(rb"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", b"2026-11-02T08:00:00Z", x)
            b.writestr(zipfile.ZipInfo(n, (2026, 11, 2, 8, 0, 0)), x, zipfile.ZIP_DEFLATED)
    return out.getvalue()


def xlsx(sheets):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(46, 3 + max(len(str(c.value if c.value is not None else "")) for c in col))
        ws.freeze_panes = "A2"
    b = io.BytesIO()
    wb.save(b)
    return fix_zip(b.getvalue())


def csvb(rows):
    b = io.StringIO()
    csv.writer(b, lineterminator="\n").writerows(rows)
    return b.getvalue().encode("utf-8")


def word(title, body):
    d = docx.Document()
    d.styles["Normal"].font.name = "DejaVu Serif"
    d.styles["Normal"].font.size = Pt(10.5)
    r = d.add_paragraph().add_run(title)
    r.bold, r.font.size = True, Pt(14)
    for x in body:
        if isinstance(x, list):
            t = d.add_table(rows=0, cols=len(x[0]))
            t.style = "Table Grid"
            for row in x:
                for c, v in zip(t.add_row().cells, row):
                    c.text = str(v)
            d.add_paragraph()
        elif x.startswith("# "):
            d.add_paragraph().add_run(x[2:]).bold = True
        else:
            d.add_paragraph(x)
    b = io.BytesIO()
    d.save(b)
    return fix_zip(b.getvalue())


def pdf(title, body):
    import hashlib
    src = word(title, body)
    t = ROOT / "_pdf" / hashlib.sha256(src).hexdigest()[:12]
    t.parent.mkdir(exist_ok=True)
    if not t.with_suffix(".pdf").exists():
        t.with_suffix(".docx").write_bytes(src)
        sys.exit(7)
    return t.with_suffix(".pdf").read_bytes()


GRADE_HEAD = '''import hashlib, json, os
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

'''
GRADE_TAIL = '''g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
'''
ONLY = '''g.check("khong_file_thua", listing("/app/output") in ([], ["%s"]), weight=0.5, required=True, note=str(listing("/app/output"))[:300], noop_pass=True)
'''


def task(name, instruction, files, gold, grade, web=None):
    import hashlib
    t = ROOT / "tasks" / name
    shutil.rmtree(t, ignore_errors=True)
    for d in ("environment/files", "tests"):
        (t / d).mkdir(parents=True)

    def w(p, x):
        q = t / p
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(x if isinstance(x, bytes) else x.encode("utf-8"))
    for k, v in files.items():
        w("environment/files/" + k, v)
    gold = {**gold, "nguon": {k: hashlib.sha256(v if isinstance(v, bytes) else v.encode("utf-8")).hexdigest() for k, v in files.items()}}
    w("instruction.md", instruction.strip() + "\n")
    w("tests/gold.json", J(gold))
    w("tests/grade.py", GRADE_HEAD + grade.strip() + "\n" + GRADE_TAIL)
    w("tests/test.sh", "#!/bin/bash\npython3 /tests/grade.py\n")
    w("tests/Dockerfile", f"FROM {VER}\nCOPY . /tests/\n")
    sess = f" && printf '{web['session']}' > /app/.session" if web else ""
    w("environment/Dockerfile", f"FROM {ENV}\nCOPY files/ /app/files/\nRUN mkdir -p /app/output{sess}\n")
    hosts = ([web["host"]] if web else []) + ["pypi.org", "files.pythonhosted.org", "deb.debian.org"]
    w("task.toml", 'schema_version = "1.4"\nartifacts = [\n  { source = "/app/output" },\n  { source = "/app/files" },\n' + ('  { source = "/out/state.json", service = "site" },\n' if web else "")
      + f']\n[task]\nname = "synth/{name}"\nversion = "0.1.0"\n[agent]\ntimeout_sec = 600.0\n[environment]\nbuild_timeout_sec = 600.0\nnetwork_mode = "allowlist"\nallowed_hosts = {json.dumps(hosts)}\n'
      + '[verifier]\ntimeout_sec = 120.0\nenvironment_mode = "separate"\nnetwork_mode = "no-network"\n'
      + ('[[verifier.collect]]\nservice = "site"\ncommand = "mkdir -p /out && cp /data/state.json /out/state.json"\n' if web else ""))
    if web:
        w("environment/tra/app.py", web["app"])
        w("environment/tra/data.json", J(web["data"]))
        w("environment/docker-compose.yaml", f"""services:
  main:
    depends_on:
      site:
        condition: service_healthy
  site:
    image: {ENV}
    pull_policy: missing
    command: ["python3", "/srv2/app.py"]
    volumes:
      - ./tra/app.py:/srv2/app.py:ro
      - ./tra/data.json:/seed/data.json:ro
    healthcheck:
      test: ["CMD", "python3", "-c", "import socket; socket.create_connection(('127.0.0.1', 8080), 2).close()"]
      interval: 1s
      timeout: 3s
      retries: 30
    networks:
      default:
        aliases: ["{web['host']}"]
""")
    return t / "environment" / "files"


# ---------- chọn bản ghi theo bẫy, ghi thư mục check ----------
def pick(rng, make, flips, traps, need, total, tries=6000, cap=3, kind=None, more=None):
    """Chọn ứng viên sao cho mỗi bẫy đổi kết quả ở ít nhất `need` bản ghi, còn lại lấy bản ghi thường."""
    chosen, cnt, plain, taken = [], dict.fromkeys(traps, 0), [], set()
    need = {k: (more or {}).get(k, need) for k in traps}
    done = lambda: all(cnt[k] >= need[k] for k in traps)
    for _ in range(tries):
        c = make(rng)
        if c is None or c["keys"] & taken or (len(plain) >= 400 and done()):
            continue
        f = flips(c)
        if len(f) <= cap and any(cnt[k] < need[k] for k in f):
            chosen.append(c)
            taken |= c["keys"]
            for k in f:
                cnt[k] += 1
        elif not f and len(plain) < 400:
            plain.append(c)
        if len(chosen) <= total and done() and len(plain) >= total:
            break
    miss = [k for k, v in cnt.items() if v < need[k]]
    assert not miss, f"thiếu bẫy {miss}"
    if kind:
        seen = {}
        plain.sort(key=lambda c: seen.setdefault(kind(c), []).append(1) or len(seen[kind(c)]))
    for c in plain:
        if len(chosen) < total and not c["keys"] & taken:
            chosen.append(c)
            taken |= c["keys"]
    rng.shuffle(chosen)
    return chosen


def report(name, traps, base, solve):
    print(f"[{name}] số bản ghi đổi kết quả nếu hiểu sai từng bẫy:")
    for k in traps:
        n = len(S.diff(base, solve((k,), None)))
        print(f"    {k:18s} {n}")
        assert n >= 1, (name, k)


def check_dir(name, right, wrongs):
    d = ROOT / "check" / name
    shutil.rmtree(d, ignore_errors=True)
    for sub, (files, why) in {"right": (right, None), **{f"wrong{i}": w for i, w in enumerate(wrongs, 1)}}.items():
        (d / sub).mkdir(parents=True)
        for k, v in files.items():
            (d / sub / k).write_bytes(v if isinstance(v, bytes) else (json.dumps(v, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        if why:
            (d / sub / "why.txt").write_text(why + "\n", encoding="utf-8")


def wrongs(base, solve, traps, three, files, show=str, used=()):
    out, used = [], set(used)
    for k in three:
        for rec in S.diff(base, solve((k,), None)):
            r = solve((k,), rec)
            if rec not in used and S.diff(base, r) == [rec]:
                used.add(rec)
                out.append((files(r), f"{rec}: bài này ra [{show(r.get(rec))}], đúng là [{show(base.get(rec))}]; lỗi: {traps[k]}"))
                break
        else:
            raise AssertionError(k)
    return out


NAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
MID = ["Thị", "Văn", "Minh", "Thu", "Đức", "Ngọc", "Hải", "Quang"]
LAST = ["Hà", "Hằng", "Hương", "Hường", "Lan", "Loan", "Tùng", "Tuấn", "Tuân", "Bình", "Minh", "Mai", "Dũng", "Dung", "Sơn", "Phong", "Quân", "Yến", "Thảo", "Trang"]
name_of = lambda r: f"{r.choice(NAMES)} {r.choice(MID)} {r.choice(LAST)}"


# ====================================================================== f-1
def f1():
    rng = random.Random(4101)
    grp = {"E01": "Máy", "E02": "Máy", "E03": "Máy", "E07": "Pin", "E08": "Pin", "E11": "Phụ kiện", "E12": "Phụ kiện", "E20": "Sử dụng", "E21": "Sử dụng"}
    names = {"E01": "Màn hình sọc", "E02": "Hỏng bo mạch", "E03": "Loa rè", "E07": "Pin phồng", "E08": "Pin chai", "E11": "Hỏng bộ sạc", "E12": "Hỏng cáp", "E20": "Rơi vỡ", "E21": "Vào nước"}
    n = [0]

    def serial(line, year):
        x = rng.randint(296, 353) if line == "K7" and rng.random() < .6 else rng.randint(100, 989)
        return f"{line}-{year % 100:02d}-{x:04d}"

    def make(r):
        line, corp = r.choice(["K5", "K7", "K7", "M2"]), r.random() < .5
        loi = r.choice(["E01", "E02", "E03", "E07", "E07", "E08", "E08", "E11", "E12", "E20"])
        ngay = r.choice([date(2026, 7, 1), date(2026, 7, 31), date(2026, 8, 1), date(2026, 9, 30), date(2026, 10, 1)]) if r.random() < .25 else date(2026, 7, 1) + r.randint(0, 122) * DAY
        months = r.choice([24, 36] if grp[loi] in ("Máy", "Sử dụng") else [12, 12, 18])
        late = r.choice([0, 0, 30, 30, 1, 31]) if r.random() < .5 else r.randint(-200, 60)
        k = (ngay - late * DAY)
        k0 = k.year * 12 + k.month - 1 - months
        giao = date(2025, 7, 1) if grp[loi] == "Pin" and r.random() < .15 else date(k0 // 12, k0 % 12 + 1, min(k.day, 28))
        if giao.day > 28:
            return None
        dev, prev = [], ""
        goi = r.choice(["Plus", "Cơ bản", "Cơ bản"])
        lk = "Doanh nghiệp" if corp else "Cá nhân"
        if r.random() < .15:
            s0 = serial(line, giao.year)
            dev.append({"serial": s0, "dong_may": line, "loai_khach": lk, "goi_dich_vu": goi, "ngay_hoa_don": F(giao - r.randint(0, 9) * DAY), "ngay_giao": F(giao), "thay_cho": ""})
            prev, giao2 = s0, giao + r.randint(40, 200) * DAY
            if giao2 > ngay - 5 * DAY or giao2.day > 28:
                return None
        else:
            giao2 = giao
        s = serial(line, giao2.year if r.random() < .5 else giao2.year - 1)
        dev.append({"serial": s, "dong_may": line, "loai_khach": lk, "goi_dich_vu": goi, "ngay_hoa_don": F(giao2 - r.choice([0, 0, 2, 5, 9, 14]) * DAY), "ngay_giao": F(giao2), "thay_cho": prev})
        if int(dev[-1]["ngay_hoa_don"][:2]) > 28:
            return None
        if r.random() < .12:
            tw = s[:-2] + s[-1] + s[-2]
            if tw != s:
                g3 = giao2 + r.choice([-1, 1]) * r.randint(150, 400) * DAY
                if g3.day > 28 or g3 > ngay:
                    return None
                dev.append({**dev[-1], "serial": tw, "ngay_hoa_don": F(g3), "ngay_giao": F(g3), "thay_cho": "", "loai_khach": "Cá nhân", "goi_dich_vu": "Cơ bản"})
        ma = f"YC-{1000 + n[0]}"
        n[0] += 1
        dc = []
        if r.random() < .12:
            d1 = ngay + r.randint(1, 5) * DAY
            dc.append({"ma": ma, "ngay": F(d1), "nd": "Khách rút yêu cầu"})
            if r.random() < .55:
                dc.append({"ma": ma, "ngay": F(d1 + r.randint(1, 6) * DAY), "nd": "Khôi phục yêu cầu"})
        ks = {d["serial"] for d in dev}
        if len(ks) < len(dev):
            return None
        return {"keys": ks | {s[:-2] + s[-1] + s[-2]}, "dev": dev, "yc": {"ma": ma, "serial": s, "ngay": F(ngay), "loi": loi, "cp": r.randint(700, 9000) * 500}, "dc": dc}

    mem = lambda cs: {"dev": {d["serial"]: d for c in cs for d in c["dev"]}, "grp": grp, "yc": [c["yc"] for c in cs], "dc": [a for c in cs for a in c["dc"]]}

    def flips(c):
        D = mem([c])
        b = S.f1(D)
        return {k for k in S.F1 if S.f1(D, (k,)) != b}
    cs = pick(rng, make, flips, S.F1, 2, 44, kind=lambda c: S.f1(mem([c]))[c["yc"]["ma"]][0])
    cs.sort(key=lambda c: (P(c["yc"]["ngay"]), c["yc"]["ma"]))
    for i, c in enumerate(cs):
        new = f"YC-{601 + i}"
        for a in c["dc"]:
            a["ma"] = new
        c["yc"]["ma"] = new
    D = mem(cs)
    devs = list(D["dev"].values())
    seen = {x for c in cs for x in c["keys"]}
    for _ in range(12):
        g = date(2024, 3, 1) + rng.randint(0, 700) * DAY
        g = g.replace(day=min(g.day, 28))
        line = rng.choice(["K5", "K7", "M2"])
        s = serial(line, g.year)
        if s in seen:
            continue
        seen.add(s)
        devs.append({"serial": s, "dong_may": line, "loai_khach": rng.choice(["Cá nhân", "Doanh nghiệp"]), "goi_dich_vu": "Cơ bản", "ngay_hoa_don": F(g), "ngay_giao": F(g), "thay_cho": ""})
    devs.sort(key=lambda d: d["serial"])
    cols = ["serial", "dong_may", "loai_khach", "goi_dich_vu", "ngay_hoa_don", "ngay_giao", "thay_cho"]
    rng.shuffle(D["dc"])
    files = {
        "thiet_bi_da_ban.csv": csvb([cols] + [[d[k] for k in cols] for d in devs]),
        "yeu_cau_bao_hanh.xlsx": xlsx({
            "Yêu cầu": [["Mã YC", "Serial", "Ngày tiếp nhận", "Mã lỗi", "Chi phí sửa (chưa thuế)"]] + [[c["ma"], c["serial"], c["ngay"], c["loi"], c["cp"]] for c in D["yc"]],
            "Mã lỗi": [["Mã lỗi", "Tên lỗi", "Nhóm"]] + [[k, names[k], grp[k]] for k in grp],
            "Điều chỉnh": [["Ngày", "Mã YC", "Nội dung"]] + [[a["ngay"], a["ma"], a["nd"]] for a in D["dc"]]}),
        "chinh_sach_bao_hanh.pdf": pdf("CHÍNH SÁCH BẢO HÀNH THIẾT BỊ", [
            "Ban hành kèm Quyết định 12/QĐ-KD. Áp dụng cho mọi yêu cầu tiếp nhận từ ngày 01/01/2025.",
            "# Điều 1. Phạm vi", "Chính sách áp dụng cho thiết bị do Công ty bán ra và có trong danh sách thiết bị đã bán. Thông tin máy, khách và gói dịch vụ tra theo đúng serial ghi trên yêu cầu.",
            "# Điều 2. Thời hạn bảo hành", "Thời hạn tính theo nhóm của mã lỗi (sheet Mã lỗi): nhóm Máy 24 tháng; nhóm Pin 12 tháng; nhóm Phụ kiện 12 tháng. Lỗi thuộc nhóm Sử dụng không được bảo hành.",
            "# Điều 3. Ngày hết hạn", "Ngày hết hạn là ngày trùng số với ngày bắt đầu bảo hành, ở tháng cuối của thời hạn. Thiết bị còn được bảo hành trọn ngày hết hạn. Ví dụ: bắt đầu 10/03/2025, thời hạn 12 tháng thì ngày hết hạn là 10/03/2026.",
            "# Điều 4. Kết luận", "Xét lần lượt, gặp trường hợp nào trước thì dừng ở trường hợp đó:",
            "1. Yêu cầu đã rút: LOAI, khách không trả tiền.", "2. Lỗi nhóm Sử dụng: THU_PHI, khách trả 100% chi phí sửa.", "3. Thiết bị thuộc diện thu hồi theo công văn của hãng: MIEN_PHI, khách không trả tiền.",
            "4. Ngày tiếp nhận không muộn hơn ngày hết hạn: MIEN_PHI, khách không trả tiền.", "5. Quá ngày hết hạn không quá 30 ngày: HO_TRO, khách trả 50% chi phí sửa.", "6. Các trường hợp còn lại: THU_PHI, khách trả 100% chi phí sửa.",
            "# Điều 5. Số tiền khách trả", "Số tiền khách trả bằng phần chi phí sửa khách phải chịu theo Điều 4 cộng thuế giá trị gia tăng. Thuế suất là 8% với yêu cầu tiếp nhận đến hết ngày 30/09/2026 và 10% với yêu cầu tiếp nhận từ ngày 01/10/2026.",
            "Số tiền cuối cùng làm tròn xuống bội số của 1.000 đồng. Chỉ làm tròn một lần, sau khi đã cộng thuế.",
            "# Điều 6. Rút và khôi phục yêu cầu", "Việc rút và khôi phục được ghi ở sheet Điều chỉnh, không theo thứ tự ngày. Yêu cầu có nhiều lần điều chỉnh thì tình trạng theo lần có ngày muộn nhất.",
            "# Điều 7. Trả thiết bị", "Thiết bị sửa xong được giữ tại trung tâm tối đa 60 ngày. Quá thời gian này trung tâm chuyển về kho tổng.",
            "# Điều 8. Khiếu nại", "Khách khiếu nại kết luận trong 15 ngày kể từ ngày nhận thông báo. Bộ phận chăm sóc khách hàng trả lời trong 7 ngày làm việc.",
            "# Điều 9. Giải thích từ ngữ", "Ngày bắt đầu bảo hành là ngày giao thiết bị cho khách, không phải ngày hóa đơn.",
            "Thiết bị đổi mới (cột thay_cho ghi serial của thiết bị cũ) tiếp tục thời hạn của thiết bị cũ: ngày bắt đầu bảo hành là ngày giao của thiết bị đầu tiên trong chuỗi đổi."]),
        "phu_luc_02.docx": word("PHỤ LỤC 02 – SỬA ĐỔI CHÍNH SÁCH BẢO HÀNH", [
            "Ký ngày 20/07/2026.", "# Điều 1. Nhóm Pin", "Thời hạn bảo hành nhóm Pin là 18 tháng với thiết bị có ngày bắt đầu bảo hành từ 01/07/2025 trở đi (kể cả ngày 01/07/2025). Thiết bị có ngày bắt đầu sớm hơn vẫn là 12 tháng.",
            "# Điều 2. Khách doanh nghiệp", "Thời hạn bảo hành nhóm Máy là 36 tháng với khách doanh nghiệp, không phụ thuộc ngày bắt đầu bảo hành.",
            "# Điều 3. Dòng K7", "Điều 2 không áp dụng cho dòng K7, trừ thiết bị K7 có gói dịch vụ Plus. Thiết bị K7 của khách doanh nghiệp có gói Plus vẫn được 36 tháng.",
            "# Điều 4. Nội dung khác", "Các nội dung khác của Chính sách bảo hành giữ nguyên.",
            "# Điều 5. Hiệu lực", "Phụ lục này chỉ áp dụng cho yêu cầu tiếp nhận từ ngày 01/08/2026. Yêu cầu tiếp nhận trước ngày 01/08/2026 theo Chính sách ban đầu."]),
        "cong_van_143.txt": "CÔNG VĂN 143/CV-HS\nNgày 25/06/2026\n\nV/v thu hồi pin phồng dòng K7\n\n1. Thiết bị có serial từ K7-24-0300 đến K7-24-0349 (kể cả hai đầu) gặp lỗi E07 được sửa miễn phí, không xét thời hạn bảo hành.\n"
                            "2. Áp dụng cho yêu cầu tiếp nhận đến hết ngày 30/09/2026. Dải serial tính theo serial ghi trên yêu cầu.\n\n----\nĐÍNH CHÍNH ngày 28/06/2026\n\nMục 1 của Công văn 143 ghi nhầm dải serial. Dải đúng là từ K7-24-0300 đến K7-24-0339 (kể cả hai đầu). "
                            "Dải đính chính thay cho dải cũ kể từ ngày ban hành công văn.\n",
    }

    # đáp án: cách tính thứ nhất
    ym = lambda s: (int(s[6:]), int(s[3:5]), int(s[:2]))
    gold = {}
    for c in D["yc"]:
        moves = [(ym(a["ngay"]), a["nd"]) for a in D["dc"] if a["ma"] == c["ma"]]
        if moves and max(moves)[1] == "Khách rút yêu cầu":
            gold[c["ma"]] = ("LOAI", 0)
            continue
        m = o = D["dev"][c["serial"]]
        while o["thay_cho"]:
            o = D["dev"][o["thay_cho"]]
        st, day, g = ym(o["ngay_giao"]), ym(c["ngay"]), grp[c["loi"]]
        years2 = {"Máy": 4, "Pin": 2, "Phụ kiện": 2, "Sử dụng": 0}[g]  # đơn vị nửa năm
        if day >= (2026, 8, 1):
            if g == "Pin" and st >= (2025, 7, 1):
                years2 = 3
            if g == "Máy" and m["loai_khach"] == "Doanh nghiệp" and (m["dong_may"], m["goi_dich_vu"]) in {("K5", "Plus"), ("K5", "Cơ bản"), ("M2", "Plus"), ("M2", "Cơ bản"), ("K7", "Plus")}:
                years2 = 6
        mo = st[1] + years2 * 6
        end = date(st[0] + (mo - 1) // 12, (mo - 1) % 12 + 1, st[2])
        if g == "Sử dụng":
            r = "THU_PHI"
        elif c["loi"] == "E07" and "K7-24-0300" <= c["serial"] <= "K7-24-0339" and day <= (2026, 9, 30) or date(*day) <= end:
            r = "MIEN_PHI"
        else:
            r = "HO_TRO" if date(*day) <= end + timedelta(30) else "THU_PHI"
        k = {"MIEN_PHI": 0, "HO_TRO": 1, "THU_PHI": 2}[r]
        gold[c["ma"]] = (r, c["cp"] * k * (108 if day <= (2026, 9, 30) else 110) // 200000 * 1000)

    ins = """Trung tâm bảo hành cần kết luận các yêu cầu tiếp nhận từ 01/07/2026 đến 31/10/2026. Tài liệu trong `/app/files/`:

- `yeu_cau_bao_hanh.xlsx`: yêu cầu, danh mục mã lỗi, các lần điều chỉnh;
- `thiet_bi_da_ban.csv`: thiết bị đã bán;
- `chinh_sach_bao_hanh.pdf`, `phu_luc_02.docx`, `cong_van_143.txt`: quy định áp dụng.

Với từng yêu cầu ở sheet `Yêu cầu`, xác định kết luận và số tiền khách phải trả theo các quy định trên. Ghi `/app/output/bao_hanh.json`:

```json
{"yeu_cau": {"<Mã YC>": {"ket_luan": "LOAI" | "MIEN_PHI" | "HO_TRO" | "THU_PHI", "khach_tra": <số nguyên, đồng>}},
 "tong_khach_tra": <tổng khach_tra của mọi yêu cầu>, "so_mien_phi": <số yêu cầu MIEN_PHI>}
```

Phải có đủ mọi yêu cầu, không trả tiền thì ghi `0`. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`."""
    out = S.f1_out(gold)["bao_hanh.json"]
    d = task("f-1", ins, files, out, '''
a = D(jload("/app/output/bao_hanh.json"))
y = D(a.get("yeu_cau"))
bad = sorted(k for k, v in gold["yeu_cau"].items() if D(y.get(k)).get("ket_luan") != v["ket_luan"])
g.check("ket_luan", 1 - len(bad) / len(gold["yeu_cau"]), weight=4.0, required=True, note="sai: " + str(bad))
bad = sorted(k for k, v in gold["yeu_cau"].items() if not num(D(y.get(k)).get("khach_tra"), v["khach_tra"]))
g.check("khach_tra", 1 - len(bad) / len(gold["yeu_cau"]), weight=4.0, required=True, note="sai: " + str(bad))
g.check("du_yeu_cau", set(y) == set(gold["yeu_cau"]), weight=1.0, required=True, note=str(sorted(set(y) ^ set(gold["yeu_cau"])))[:300])
for k in ("tong_khach_tra", "so_mien_phi"):
    g.check(k, num(a.get(k), gold[k]), weight=1.0, required=True, note=str(a.get(k)))
''' + ONLY % "bao_hanh.json")
    X = S.f1_load(d)
    solve = lambda sk=(), only=None: S.f1(X, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("f-1", S.F1, b, solve)
    show = lambda v: f"{v[0]} / {v[1]} đồng"
    check_dir("f-1", S.f1_out(b), wrongs(b, solve, S.F1, ["ngay_hoa_don", "k7_loai_tru", "pin_bien"], S.f1_out, show))
    return len(b)


# ====================================================================== f-2
def f2():
    rng = random.Random(4203)
    KV = {"Tân Phú, Đồng Nai": 1, "Tân Phú, Đồng Tháp": 2, "Bình Minh, Hà Nội": 1, "Bình Minh, Ninh Bình": 3, "Thạnh Hóa, Tây Ninh": 2, "Hòa Bình, Cà Mau": 3, "Hòa Bình, Vĩnh Long": 2, "An Phú, An Giang": 3, "An Phú, Gia Lai": 2,
          "Long Thành, Đồng Nai": 1, "Đức Hòa, Tây Ninh": 1, "Cao Lãnh, Đồng Tháp": 2, "Hồng Ngự, Đồng Tháp": 3, "Mỹ Tho, Đồng Tháp": 1, "Vĩnh Châu, Cần Thơ": 3, "Cái Bè, Đồng Tháp": 2}
    n = [0]

    def make(r):
        ma = f"X{n[0]:05d}"
        n[0] += 1
        lay = r.choice([date(2026, 10, 15), date(2026, 10, 16), date(2026, 10, 17)]) if r.random() < .3 else date(2026, 10, 1) + r.randint(0, 30) * DAY
        tao = lay - r.choice([0, 0, 1, 1, 2, 3]) * DAY
        tl = r.random() < .2
        big = r.random() < .22
        can = r.choice([5, 4.99, 5.2, 0.8, 1.6, 2.0, 5.0]) if tl else r.choice([20, 19.8, 19.6, 20.1, 21.4, 24.35, 26.5]) if big else r.choice([2.0, 2.5, 3.0, 7.5]) if r.random() < .3 else round(r.uniform(0.6, 15), 2)
        side = r.choice([60, 60, 61, 62, 75, 90, 58, 45, 40, 38, 30])
        a, b = r.randint(18, 46), r.randint(12, 42)
        v = {"ma": ma, "tao": F(tao), "lay": F(lay), "noi": r.choice(list(KV)), "loai": "Tài liệu" if tl else "Hàng hóa", "can": can, "d": side, "r": min(a, side), "c": min(b, side)}
        dc, x = [], r.random()
        if x < .06:
            dc.append({"ma": ma, "ngay": F(tao + DAY), "nd": "Hủy vận đơn"})
            if r.random() < .5:
                dc.append({"ma": ma, "ngay": F(tao + 2 * DAY), "nd": "Khôi phục vận đơn"})
        elif x < .22:
            dc.append({"ma": ma, "ngay": F(lay + 3 * DAY), "nd": r.choice(["Chuyển hoàn - khách từ chối nhận", "Chuyển hoàn - khách từ chối nhận", "Chuyển hoàn - lỗi nhà vận chuyển"])})
        X = {"vd": [v], "dc": dc, "kv": KV, "bk": [{"stt": 1, "ma": ma, "tien": 0}]}
        own = S.f2(X)[ma][1] or S.f2({**X, "dc": []})[ma][1]
        y = r.random()
        if y < .5:
            tien = own
        elif y < .75:
            k = r.choice(list(S.F2))
            tien = S.f2(X, (k,))[ma][1] or own
        else:
            tien = own + r.choice([1000, -1000, 1100, -1100, 4500, 600, -600])
        lines = [tien]
        if r.random() < .08:
            lines = [tien + r.choice([5200, -3600, 9000]), tien]
        vat = lay >= date(2026, 10, 16)
        return {"keys": {ma}, "vd": v, "dc": dc, "bk": [t * 108 // 100 if vat else t for t in lines]}

    def mem(cs):
        return {"vd": [c["vd"] for c in cs], "dc": [a for c in cs for a in c["dc"]], "kv": KV, "bk": [{"stt": i * 100 + j, "ma": c["vd"]["ma"], "tien": t} for i, c in enumerate(cs) for j, t in enumerate(c["bk"])]}

    def flips(c):
        X = mem([c])
        b = S.f2(X)
        return {k for k in S.F2 if S.f2(X, (k,)) != b}
    cs = pick(rng, make, flips, S.F2, 2, 48, tries=30000, kind=lambda c: S.f2(mem([c]))[c["vd"]["ma"]][4])
    cs.sort(key=lambda c: (P(c["vd"]["tao"]), c["vd"]["ma"]))
    codes = sorted(rng.sample(range(4100, 4290), len(cs)))
    for c, k in zip(cs, codes):
        c["vd"]["ma"] = f"VD26{k:05d}"
        for a in c["dc"]:
            a["ma"] = c["vd"]["ma"]
    first = [(c["vd"]["ma"], c["bk"][0], P(c["vd"]["lay"])) for c in cs]
    rng.shuffle(first)
    first.sort(key=lambda x: x[2] >= date(2026, 10, 16))
    lines = [(m, t) for m, t, _ in first]
    for c in cs:
        if len(c["bk"]) == 2:
            at = next(i for i, x in enumerate(lines) if x[0] == c["vd"]["ma"])
            lines.insert(rng.randint(min(at + 3, len(lines)), len(lines)), (c["vd"]["ma"], c["bk"][1]))
    vd, dc = [c["vd"] for c in cs], [a for c in cs for a in c["dc"]]
    rng.shuffle(dc)
    files = {
        "van_don_10_2026.xlsx": xlsx({
            "Vận đơn": [["Mã vận đơn", "Ngày tạo", "Ngày lấy hàng", "Nơi nhận", "Loại hàng", "Khối lượng cân (kg)", "Dài (cm)", "Rộng (cm)", "Cao (cm)"]] + [[v[k] for k in ("ma", "tao", "lay", "noi", "loai", "can", "d", "r", "c")] for v in vd],
            "Điều chỉnh": [["Ngày", "Mã vận đơn", "Nội dung"]] + [[a["ngay"], a["ma"], a["nd"]] for a in dc]}),
        "khu_vuc.xlsx": xlsx({"Khu vực": [["Nơi nhận", "Khu vực"]] + [[k, v] for k, v in sorted(KV.items())]}),
        "bang_ke_cuoc.csv": csvb([["stt", "ma_van_don", "so_tien"]] + [[i, m, t] for i, (m, t) in enumerate(lines, 1)]),
        "hop_dong_cuoc.pdf": pdf("HỢP ĐỒNG VẬN CHUYỂN 58/2026 – PHẦN CƯỚC", [
            "Giữa Công ty Thiết bị Nam Hà (bên gửi) và Công ty Chuyển phát Sao Mai (nhà vận chuyển). Hiệu lực từ 01/01/2026.",
            "# Điều 1. Khu vực", "Khu vực của nơi nhận tra trong file khu_vuc.xlsx theo đúng tên xã, phường và tỉnh.",
            "# Điều 2. Khối lượng tính cước", "Nếu kiện hàng có ít nhất một cạnh dài hơn 60 cm thì khối lượng tính cước là số lớn hơn giữa khối lượng cân và khối lượng quy đổi. Khối lượng quy đổi (kg) = dài × rộng × cao (cm) chia cho 6000. Nếu không có cạnh nào dài hơn 60 cm thì chỉ dùng khối lượng cân.",
            "Khối lượng tính cước làm tròn lên bội số gần nhất của 0,5 kg; số đã là bội số của 0,5 kg thì giữ nguyên.",
            "# Điều 3. Tài liệu", "Kiện loại Tài liệu không áp dụng khối lượng quy đổi. Riêng kiện Tài liệu có khối lượng cân từ 5 kg trở lên thì tính như Hàng hóa.",
            "# Điều 4. Đơn giá", "Đơn giá (đồng) theo khối lượng tính cước:", [["Khu vực", "Đến hết 2 kg đầu", "Mỗi 0,5 kg tiếp theo"], ["1", "22.000", "2.500"], ["2", "30.000", "3.600"], ["3", "38.000", "5.200"]],
            "# Điều 5. Phụ phí", "Vận đơn đi khu vực 3 có khối lượng tính cước trên 20 kg cộng thêm phụ phí 15% của cước theo Điều 4.",
            "# Điều 6. Chuyển hoàn", "Vận đơn bị chuyển hoàn tính thêm phí chuyển hoàn bằng 50% cước chiều đi (gồm cả phụ phí nếu có). Chuyển hoàn do lỗi nhà vận chuyển thì không tính phí chuyển hoàn, chỉ tính cước chiều đi.",
            "# Điều 7. Vận đơn hủy", "Vận đơn đã hủy không tính cước. Việc hủy và khôi phục ghi ở sheet Điều chỉnh, không theo thứ tự ngày; tình trạng theo lần ghi có ngày muộn nhất.",
            "# Điều 8. Làm tròn", "Tổng cước của một vận đơn (gồm phụ phí và phí chuyển hoàn) làm tròn đến 100 đồng, phần lẻ từ 50 đồng trở lên làm tròn lên. Chỉ làm tròn một lần ở kết quả cuối.",
            "# Điều 9. Đối soát", "Chênh lệch = cước trên bảng kê (chưa VAT) trừ cước đúng. Chênh lệch có trị tuyệt đối không quá 1.000 đồng coi là khớp (KHOP). Lớn hơn 1.000 đồng là THU_THUA, nhỏ hơn âm 1.000 đồng là THU_THIEU. Vận đơn đã hủy ghi KHONG_TINH.",
            "# Điều 10. Thanh toán", "Bên gửi thanh toán trong 30 ngày kể từ ngày hai bên ký biên bản đối soát.",
            "# Điều 11. Bồi thường", "Mức bồi thường mất hàng theo phụ lục 01, không thuộc phạm vi đối soát cước.",
            "# Điều 12. Giải thích từ ngữ", "Ngày áp giá là ngày lấy hàng, không phải ngày tạo vận đơn. Mọi đơn giá và cước trong hợp đồng là số chưa có VAT."]),
        "phu_luc_03.docx": word("PHỤ LỤC 03 – ĐIỀU CHỈNH CƯỚC", [
            "Kèm Hợp đồng 58/2026. Áp dụng cho vận đơn có ngày áp giá từ 16/10/2026 (kể cả ngày 16/10/2026).",
            "# Điều 1. Khối lượng quy đổi", "Số chia khi tính khối lượng quy đổi là 5000 thay cho 6000.", "# Điều 2. Đơn giá khu vực 2", "Đơn giá khu vực 2: đến hết 2 kg đầu 31.500 đồng; mỗi 0,5 kg tiếp theo 3.800 đồng. Đơn giá khu vực 1 và 3 giữ nguyên.",
            "# Điều 3. Chuyển khu vực", "Ba nơi nhận đổi khu vực như sau, các nơi khác giữ nguyên:", [["Nơi nhận", "Khu vực mới"]] + [[k, str(v)] for k, v in S.F2_MOVE.items()]]),
        "ghi_chu_bang_ke.txt": "GHI CHÚ KÈM BẢNG KÊ CƯỚC THÁNG 10/2026\nCông ty Chuyển phát Sao Mai\n\n1. Bảng kê gồm các vận đơn lấy hàng trong tháng 10/2026, đơn vị đồng.\n"
                               "2. Vận đơn lấy hàng từ 01 đến 15/10 (kỳ 1): cột so_tien là số chưa có VAT. Vận đơn lấy hàng từ 16 đến 31/10 (kỳ 2): cột so_tien là số đã gồm VAT 8%.\n"
                               "3. Một vận đơn có nhiều dòng thì dòng có số thứ tự (stt) lớn nhất thay cho các dòng trước, không cộng dồn.\n",
    }

    gold = {}
    for v in vd:
        ev = sorted((P(a["ngay"]), a["nd"]) for a in dc if a["ma"] == v["ma"])
        two = v["lay"][:2] >= "16"
        paid = [t for m, t in lines if m == v["ma"]][-1]
        if two:
            assert paid * 100 % 108 == 0
            paid = paid * 100 // 108
        if ev and ev[-1][1] == "Hủy vận đơn":
            gold[v["ma"]] = (0, 0, paid, paid, "KHONG_TINH")
            continue
        g100 = int(round(v["can"] * 100))
        half = (g100 + 49) // 50
        vol = v["loai"] == "Hàng hóa" or g100 >= 500
        if vol and (v["d"] > 60 or v["r"] > 60 or v["c"] > 60):
            q = 5000 if two else 6000
            half = max(half, (2 * v["d"] * v["r"] * v["c"] + q - 1) // q)
        zone = KV[v["noi"]]
        if two:
            zone = {"Tân Phú, Đồng Tháp": 3, "Thạnh Hóa, Tây Ninh": 3, "Bình Minh, Ninh Bình": 2}.get(v["noi"], zone)
        head = {1: 22000, 2: 31500 if two else 30000, 3: 38000}[zone]
        step = {1: 2500, 2: 3800 if two else 3600, 3: 5200}[zone]
        x = (head + step * (half - 4 if half > 4 else 0)) * 200  # tính theo 1/200 đồng
        if zone == 3 and half > 40:
            x = x * 115 // 100
        if ev and ev[-1][1] == "Chuyển hoàn - khách từ chối nhận":
            x = x * 3 // 2
        fee = (x + 10000) // 20000 * 100
        gold[v["ma"]] = (half / 2, fee, paid, paid - fee, "KHOP" if -1000 <= paid - fee <= 1000 else "THU_THUA" if paid > fee else "THU_THIEU")

    ins = """Kế toán cần đối soát cước vận chuyển tháng 10/2026. Tài liệu trong `/app/files/`:

- `van_don_10_2026.xlsx`: vận đơn của công ty và các lần điều chỉnh;
- `khu_vuc.xlsx`: khu vực của nơi nhận;
- `bang_ke_cuoc.csv`, `ghi_chu_bang_ke.txt`: bảng kê nhà vận chuyển gửi và ghi chú kèm theo;
- `hop_dong_cuoc.pdf`, `phu_luc_03.docx`: thỏa thuận về cước.

Tính lại cước đúng của từng vận đơn rồi so với bảng kê. Ghi `/app/output/doi_soat.xlsx` gồm hai sheet:

- `Đối soát`: dòng 1 là tiêu đề `Mã vận đơn`, `KL tính cước (kg)`, `Cước đúng`, `Cước bảng kê`, `Chênh lệch`, `Kết luận`; mỗi vận đơn một dòng, xếp tăng dần theo mã. Mọi số tiền là số nguyên, đơn vị đồng, chưa VAT. `Kết luận` là `KHOP`, `THU_THUA`, `THU_THIEU` hoặc `KHONG_TINH`; vận đơn `KHONG_TINH` ghi khối lượng tính cước và cước đúng bằng 0.
- `Tổng hợp`: không có tiêu đề, cột A là tên, cột B là số. Dòng 1: `Tổng cước đúng`. Dòng 2: `Số tiền đề nghị hoàn`, bằng tổng chênh lệch của các vận đơn `THU_THUA` và `KHONG_TINH`.

Ghi giá trị số, không ghi công thức. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`."""
    d = task("f-2", ins, files, {"rows": [[k, *gold[k]] for k in sorted(gold)], "tong": S.f2_sum(gold)}, '''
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
''' + ONLY % "doi_soat.xlsx")
    X = S.f2_load(d)
    solve = lambda sk=(), only=None: S.f2(X, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("f-2", S.F2, b, solve)
    mk = lambda r: {"doi_soat.xlsx": xlsx({"Đối soát": [["Mã vận đơn", "KL tính cước (kg)", "Cước đúng", "Cước bảng kê", "Chênh lệch", "Kết luận"]] + [[k, *r[k]] for k in sorted(r)], "Tổng hợp": [list(x) for x in S.f2_sum(r).items()]})}
    show = lambda v: f"KL {v[0]} kg, cước {v[1]}, bảng kê {v[2]}, chênh {v[3]}, {v[4]}"
    check_dir("f-2", mk(b), wrongs(b, solve, S.F2, ["ngay_tao", "tai_lieu_5kg", "vat_ky2"], mk, show))
    return len(b)


# ====================================================================== f-3
def f3_data(seed):
    r = random.Random(seed)
    units = ["Kế hoạch", "Kinh doanh", "Kỹ thuật", "Chăm sóc khách hàng"]
    nv, dd, kp, kl = [], [], [], []
    codes = r.sample(range(1010, 1099), 54)
    qd = [r.randint(3, 6)]

    def so():
        qd[0] += r.randint(1, 3)
        return f"KL-{qd[0]:02d}"
    for i, u in enumerate(u for u, n in zip(units, (15, 14, 13, 12)) for _ in range(n)):
        base = r.choice([8.9, 9.1, 9.0, 8.4, 8.0, 7.8, 8.6, 9.3])
        q = [min(10, round(base + r.choice([-.4, -.2, -.1, 0, 0, .1, .2, .3, .5, .05, -.05]), 2)) for _ in range(4)]
        p = {"ma": f"NV-{codes[i]}", "ten": name_of(r), "dv": u, "vao": F(date(r.randint(2012, 2024), r.randint(1, 12), r.randint(1, 28))), "nguon": "Tuyển dụng", "hd": "Chính thức", "nghi": "", "q": q}
        x = r.random()
        if x < .07:
            p["hd"] = "Thời vụ"
        elif x < .14:
            p["nghi"], p["q"] = F(r.choice([date(2026, 12, 31), date(2026, 11, 15), date(2026, 10, 20)])), q[:3] + [None]
        elif x < .28:
            v = r.choice([date(2026, 4, 1), date(2026, 4, 2), date(2026, 5, 11), date(2026, 7, 1), date(2026, 7, 2), date(2026, 6, 15)])
            p["vao"], p["q"] = F(v), [None] * ((v.month - 1) // 3) + q[(v.month - 1) // 3:]
            p["nguon"] = r.choice(["Tuyển dụng", "Điều chuyển tập đoàn"])
        y = r.random()
        if y < .12:
            a, b = r.choice([(1, 2), (2, 1), (3, 0), (0, 6), (1, 4), (2, 2), (0, 4), (1, 5), (2, 3)])
            if a:
                kp.append({"ma": p["ma"], "thang": r.randint(1, 6), "sl": a})
            if b:
                kp.append({"ma": p["ma"], "thang": r.randint(7, 12), "sl": b})
        elif y < .34:
            kp.append({"ma": p["ma"], "thang": r.randint(1, 12), "sl": 1})
        elif y < .48:
            z, s0 = r.random(), so()
            d0 = date(2026, r.randint(1, 8), r.randint(1, 28))
            if z < .25:
                kl.append({"so": s0, "ngay": F(d0.replace(year=2025, month=12)), "ma": p["ma"], "nd": "Khiển trách"})
            else:
                kl.append({"so": s0, "ngay": F(d0), "ma": p["ma"], "nd": "Nhắc nhở" if z < .4 else r.choice(["Khiển trách", "Cảnh cáo"])})
                if .55 < z < .78:
                    kl.append({"so": so(), "ngay": F(d0 + 40 * DAY), "ma": p["ma"], "nd": f"Hủy quyết định {s0}"})
                elif z >= .78:
                    kl.append({"so": so(), "ngay": F(d0 + 40 * DAY), "ma": p["ma"], "nd": f"Thay quyết định {s0}, hình thức mới: {r.choice(['nhắc nhở', 'nhắc nhở', 'khiển trách'])}"})
        # không để dữ liệu nghỉ, kỷ luật nằm ngoài thời gian làm việc
        lo, hi = P(p["vao"]), P(p["nghi"]) if p["nghi"] else date(2026, 12, 31)
        kp = [k for k in kp if k["ma"] != p["ma"] or (lo.year < 2026 or k["thang"] >= lo.month) and k["thang"] <= hi.month]
        if any(k["ma"] == p["ma"] and not lo <= P(k["ngay"]) <= hi for k in kl):
            kl = [k for k in kl if k["ma"] != p["ma"]]
        if r.random() < .11 and not p["nghi"]:
            t = r.choice([u2 for u2 in units if u2 != u])
            v = r.choice([(date(2026, 12, 31), "Hiệu lực"), (date(2026, 8, 1), "Hiệu lực"), (date(2027, 1, 1), "Hiệu lực"), (date(2026, 9, 15), "Thu hồi")])
            if P(p["vao"]) < v[0]:
                dd.append({"ma": p["ma"], "tu": u, "den": t, "ngay": F(v[0]), "tt": v[1]})
        nv.append(p)
    ten = {p["ten"] for p in nv}
    return {"nv": nv, "dd": dd, "kp": kp, "kl": kl, "ok": len(ten) >= 46}


SEED_F3 = 12799  # hạt đầu tiên thỏa điều kiện khi dò từ 4300


def f3():
    for seed in range(SEED_F3, 90000):
        D = f3_data(seed)
        b = S.f3(D)
        if all(S.diff(b, S.f3(D, (k,))) for k in S.F3) and sorted(v[0] for k, v in b.items() if k.startswith("ĐV "))[-2:][0] >= 12 and any(v[0] == 12 for k, v in b.items() if k.startswith("ĐV ")):
            break
    else:
        raise AssertionError("f-3: không có seed")
    print("[f-3] seed", seed)
    rng = random.Random(seed)
    nv = sorted(D["nv"], key=lambda p: p["ma"])
    rng.shuffle(D["kp"])
    files = {
        "nhan_su_2026.xlsx": xlsx({
            "Nhân sự": [["Mã NV", "Họ tên", "Đơn vị ban đầu", "Ngày vào làm", "Nguồn", "Hợp đồng", "Ngày nghỉ việc", "Quý 1", "Quý 2", "Quý 3", "Quý 4"]] + [[p["ma"], p["ten"], p["dv"], p["vao"], p["nguon"], p["hd"], p["nghi"] or None, *p["q"]] for p in nv],
            "Điều động": [["Mã NV", "Từ đơn vị", "Đến đơn vị", "Ngày hiệu lực", "Tình trạng"]] + [[m["ma"], m["tu"], m["den"], m["ngay"], m["tt"]] for m in D["dd"]]}),
        "nghi_khong_phep.csv": csvb([["ma_nv", "thang", "so_luong"]] + [[k["ma"], k["thang"], k["sl"]] for k in D["kp"]]),
        "quyet_dinh_ky_luat.csv": csvb([["so_qd", "ngay_ky", "ma_nv", "noi_dung"]] + [[k["so"], k["ngay"], k["ma"], k["nd"]] for k in D["kl"]]),
        "quy_che_thi_dua.pdf": pdf("QUY CHẾ THI ĐUA", [
            "Ban hành kèm Quyết định 05/QĐ-TĐ, áp dụng từ kỳ xét năm 2024.",
            "# Điều 1. Kỳ xét", "Mỗi năm xét một lần cho kỳ từ 01/01 đến 31/12.", "# Điều 2. Danh hiệu", "Có hai danh hiệu: Lao động tiên tiến (LDTT) và Chiến sĩ thi đua (CSTD). Mỗi người chỉ nhận danh hiệu cao nhất đạt được. Người không đạt ghi KHONG.",
            "# Điều 3. Điều kiện xét", "Người được xét phải đủ cả bốn điều kiện:", "a) hợp đồng Chính thức và còn làm việc sau ngày 31/12 của năm xét (người có ngày nghỉ việc từ 31/12 trở về trước không được xét);", "b) vào làm không muộn hơn ngày 01/04 của năm xét;",
            "c) tổng số ngày nghỉ không phép trong năm không quá 3 ngày;", "d) không có quyết định kỷ luật ký trong năm xét. Quyết định đã bị hủy hoặc bị thay bằng quyết định khác thì không còn giá trị, khi đó chỉ xét quyết định mới.",
            "# Điều 4. Điểm năm", "Điểm năm là trung bình cộng điểm của các quý có điểm, làm tròn đến hai chữ số thập phân (phần lẻ từ một nửa trở lên thì làm tròn lên). Điểm năm đã làm tròn dùng để so với ngưỡng và xếp hạng.",
            "# Điều 5. Ngưỡng điểm", "LDTT: điểm năm từ 8,00 trở lên. CSTD: điểm năm từ 9,00 trở lên và nằm trong chỉ tiêu của đơn vị.", "# Điều 6. Chỉ tiêu CSTD", "Chỉ tiêu của mỗi đơn vị là 15% sĩ số, làm tròn xuống số nguyên, ít nhất là 1 người.",
            "# Điều 7. Vượt chỉ tiêu", "Nếu số người được xét CSTD và đạt ngưỡng nhiều hơn chỉ tiêu thì xếp lần lượt theo: điểm năm cao hơn; điểm quý 4 cao hơn; ngày vào làm sớm hơn. Người đạt ngưỡng nhưng ngoài chỉ tiêu nhận LDTT.",
            "# Điều 8. Công bố", "Kết quả được niêm yết 5 ngày làm việc trước khi trình Giám đốc.", "# Điều 9. Tiền thưởng", "Mức thưởng theo quy chế chi tiêu nội bộ.",
            "# Điều 10. Giải thích từ ngữ", "Đơn vị của một người là đơn vị người đó thuộc về vào ngày 31/12 của năm xét, tính cả các điều động đã có hiệu lực đến hết ngày đó. Điều động bị thu hồi coi như không có.",
            "Sĩ số của đơn vị là số người có hợp đồng Chính thức còn làm việc sau ngày 31/12 của năm xét, kể cả người không đủ điều kiện xét danh hiệu; không tính lao động Thời vụ.",
            "Kỷ luật gồm khiển trách, cảnh cáo và hạ bậc lương. Nhắc nhở không phải là kỷ luật."]),
        "quyet_dinh_sua_doi.docx": word("QUYẾT ĐỊNH 31/QĐ-TĐ SỬA ĐỔI QUY CHẾ THI ĐUA", [
            "Ký ngày 10/06/2026. Áp dụng từ kỳ xét năm 2026.", "# Điều 1. Điểm năm", "Khi tính điểm năm, quý 4 nhân hệ số 2, các quý khác hệ số 1; tổng điểm đã nhân hệ số chia cho tổng hệ số của các quý có điểm.",
            "# Điều 2. Chỉ tiêu CSTD", "Đơn vị có sĩ số từ 12 người trở lên: chỉ tiêu là 20% sĩ số, làm tròn xuống. Đơn vị nhỏ hơn giữ tỷ lệ cũ.",
            "# Điều 3. Người vào làm trong năm", "Người vào làm sau ngày 01/04 nhưng không muộn hơn ngày 01/07 của năm xét vẫn được xét LDTT nếu đủ các điều kiện còn lại, nhưng không được xét CSTD. Riêng người có nguồn Điều chuyển tập đoàn trong nhóm này được xét cả CSTD.",
            "# Điều 4. Hiệu lực", "Các nội dung khác của Quy chế giữ nguyên."]),
        "thong_bao_cham_cong.txt": "THÔNG BÁO 17/TB-HC\nNgày 25/06/2026\n\nV/v ghi nhận nghỉ không phép\n\nTừ tháng 7/2026, phần mềm chấm công ghi số lượng nghỉ không phép theo buổi (2 buổi bằng 1 ngày). "
                                   "Dữ liệu từ tháng 1 đến tháng 6/2026 vẫn theo ngày và không chuyển đổi lại.\nCột so_luong trong file xuất ra giữ nguyên số phần mềm đã ghi.\n",
    }
    # đáp án: cách tính thứ nhất (số nguyên phần trăm điểm)
    unit = {p["ma"]: p["dv"] for p in nv}
    for m in sorted(D["dd"], key=lambda m: P(m["ngay"])):
        if m["tt"] == "Hiệu lực" and P(m["ngay"]).year == 2026:
            unit[m["ma"]] = m["den"]
    half = dict.fromkeys(unit, 0)
    for k in D["kp"]:
        half[k["ma"]] += k["sl"] * (1 if k["thang"] > 6 else 2)
    valid = {k["so"]: k for k in D["kl"]}
    for k in D["kl"]:
        m = re.match(r"(Hủy|Thay) quyết định (KL-\d+)", k["nd"])
        if m:
            valid.pop(m.group(2))
            if m.group(1) == "Hủy":
                valid.pop(k["so"])
    punished = {k["ma"] for k in valid.values() if k["ngay"].endswith("2026") and not re.search("nhắc nhở", k["nd"], re.I)}
    score = {}
    for p in nv:
        q = [None if x is None else int(round(x * 100)) for x in p["q"]]
        a = sum(x for x in q if x is not None) + (q[3] or 0)
        b = sum(x is not None for x in q) + (q[3] is not None)
        score[p["ma"]] = (2 * a + b) // (2 * b)
    head, title, cand = {}, {}, {}
    for p in nv:
        m, stay = p["ma"], not p["nghi"]
        if stay and p["hd"] == "Chính thức":
            head[unit[m]] = head.get(unit[m], 0) + 1
        ok = stay and p["hd"] == "Chính thức" and half[m] <= 6 and m not in punished and P(p["vao"]) <= date(2026, 7, 1)
        title[m] = "LDTT" if ok and score[m] >= 800 else "KHONG"
        if ok and score[m] >= 900 and (P(p["vao"]) <= date(2026, 4, 1) or p["nguon"] != "Tuyển dụng"):
            cand.setdefault(unit[m], []).append((-score[m], -int(round(p["q"][3] * 100)), P(p["vao"]), m))
    gold = {}
    for u, k in head.items():
        quota = k // 5 if k >= 12 else max(1, k * 3 // 20)
        gold["ĐV " + u] = (k, quota)
        c = sorted(cand.get(u, []))
        assert len({x[:3] for x in c}) == len(c)
        for x in c[:quota]:
            title[x[3]] = "CSTD"
    gold.update({m: (score[m], title[m]) for m in title})
    ins = """Phòng Tổ chức cần kết quả xét thi đua năm 2026. Tài liệu trong `/app/files/`:

- `nhan_su_2026.xlsx`: danh sách nhân sự, điểm quý và các điều động;
- `nghi_khong_phep.csv`: nghỉ không phép trong năm; `thong_bao_cham_cong.txt`: thông báo về dữ liệu này;
- `quyet_dinh_ky_luat.csv`: các quyết định kỷ luật;
- `quy_che_thi_dua.pdf`, `quyet_dinh_sua_doi.docx`: quy định xét.

Tính điểm năm và danh hiệu của mọi người trong sheet `Nhân sự` (kể cả người không được xét), cùng sĩ số và chỉ tiêu CSTD của từng đơn vị. Ghi `/app/output/thi_dua.json`:

```json
{"nhan_vien": {"<Mã NV>": {"diem_nam": <số, tối đa 2 chữ số thập phân>, "danh_hieu": "CSTD" | "LDTT" | "KHONG"}},
 "don_vi": {"<tên đơn vị>": {"si_so": <số nguyên>, "chi_tieu": <số nguyên>}}}
```

Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`."""
    out = S.f3_out(gold)["thi_dua.json"]
    d = task("f-3", ins, files, out, '''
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
''' + ONLY % "thi_dua.json")
    X = S.f3_load(d)
    solve = lambda sk=(), only=None: S.f3(X, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("f-3", S.F3, b, solve)
    from collections import Counter
    print("    danh hiệu:", dict(Counter(v[1] for k, v in b.items() if not k.startswith("ĐV "))), "đơn vị:", {k: v for k, v in b.items() if k.startswith("ĐV ")})
    show = lambda v: f"điểm {v[0] / 100:.2f}, {v[1]}" if isinstance(v[1], str) else f"sĩ số {v[0]}, chỉ tiêu {v[1]}"
    three = []
    for k in ["don_vi_nghi", "nhac_nho", "vao_muon", "ky_luat_huy", "bien_nghi", "ky_luat_2025", "bien_diem", "cstd_vao_muon"]:
        if any(S.diff(b, solve((k,), rec)) == [rec] for rec in S.diff(b, solve((k,)))) and len(three) < 3:
            three.append(k)
    check_dir("f-3", S.f3_out(b), wrongs(b, solve, S.F3, three, S.f3_out, show))
    return len(nv)


# ====================================================================== s-1
def s1_pages():
    fix = lambda cu, moi, nhay: {"cu": cu, "moi": moi, "nhay": nhay}
    N = {"VT-106": ("Ống nhựa PVC phi 21", "cây"), "VT-160": ("Ống nhựa PVC phi 60", "cây"), "VT-214": ("Keo dán ống 500 g", "hộp"), "VT-241": ("Keo silicon trong", "tuýp"), "VT-305": ("Băng tan", "cuộn"),
         "VP-012": ("Bút bi xanh", "hộp"), "VP-021": ("Giấy in A4", "ream"), "VP-120": ("Bìa còng 7 cm", "cái")}

    def L(ma, ct, tn, dat=1, kd=0, dvt=None):
        return {"ma": ma, "ten": N[ma][0], "dvt": dvt or N[ma][1], "ct": ct, "tn": tn, "dat": dat, "kd": kd}

    def Pg(so, ngay, dong, giao=1, kho=1, kcs=1, dau=(), ncc="Công ty Vật tư Phú Thịnh"):
        return {"so": so, "ngay": ngay, "ncc": ncc, "dong": dong, "ky": {"nguoi_giao": giao, "thu_kho": kho, "kcs": kcs}, "dau": list(dau)}
    vp = "Công ty Văn phòng phẩm An Khang"
    return [
        Pg("PN-2101", "02/10/2026", [L("VT-106", 120, 118), L("VT-214", 40, 40)], kcs=0),
        Pg("PN-2102", "05/10/2026", [L("VT-160", 85, fix(85, 58, 1)), L("VT-241", 30, 30, 0, 1)]),
        Pg("PN-2103", "07/10/2026", [L("VT-106", 64, fix(64, 46, 0)), L("VT-305", 200, 200)], dau=["ĐÃ ĐỐI CHIẾU"]),
        Pg("PN-2104", "08/10/2026", [L("VT-160", 75, 75), L("VT-214", 24, 24)], dau=["ĐÃ HỦY"]),
        Pg("PN-2105", "12/10/2026", [L("VT-241", 48, 48), L("VT-106", 35, 35)], kho=0),
        Pg("PN-2106", "14/10/2026", [L("VT-160", 60, 57), L("VT-305", 90, 90)], giao=0, kcs=0, dau=["ĐÃ ĐỐI CHIẾU"]),
        Pg("PN-2107", "15/10/2026", [L("VT-214", 36, 36), L("VT-241", 25, 25)], kcs=0),
        Pg("PN-2108", "16/10/2026", [L("VT-305", 150, 150, -1, 1), L("VT-106", 42, 42)]),
        Pg("PN-2109", "19/10/2026", [L("VP-021", 6, 6, dvt="thùng"), L("VP-012", 36, 36)], kcs=0, ncc=vp),
        Pg("PN-2110", "20/10/2026", [L("VP-120", 100, 100), L("VP-012", 20, 20)], kcs=0, ncc=vp),
        Pg("PN-2111", "22/10/2026", [L("VT-160", 33, 33), L("VT-214", 18, 18, -1, 0)]),
        Pg("PN-2112", fix("30/10/2026", "02/11/2026", 1), [L("VT-106", 70, 70), L("VT-241", 15, 15)]),
        Pg("PN-2113", fix("31/10/2026", "01/11/2026", 0), [L("VT-241", 65, 65), L("VT-160", 27, 27, 1, 0)]),
        Pg("PN-2114", "28/10/2026", [L("VT-305", 80, 80), L("VT-214", 52, fix(52, 25, 1))], kcs=0),
        Pg("PN-2114", "28/10/2026", [L("VT-305", 80, 80), L("VT-214", 52, fix(52, 25, 1))]),
    ]


def draw(p, seed):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    r = random.Random(seed)
    W, H = 1240, 1754
    im = Image.new("RGB", (W, H), (252, 251, 247))
    d = ImageDraw.Draw(im)
    dj = "/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf"
    f = lambda n, b=False: ImageFont.truetype(dj % ("-Bold" if b else ""), n)
    hand = lambda n: ImageFont.truetype(str(ROOT / "_fonts" / "Z003-MediumItalic.otf"), n)
    ink = (28, 48, 140)

    def write(x, y, s, size=46):
        for ch in s:
            d.text((x, y + r.randint(-2, 2)), ch, font=hand(size + r.randint(-1, 1)), fill=ink)
            x += d.textlength(ch, font=hand(size)) + 1
        return x

    def scrib(x, y, w, h, n, width=3):
        pts = [(x + w * i / n + r.uniform(-w / n, w / n), y + h * (.5 + .5 * r.uniform(-1, 1) * (1 if i % 2 else -1))) for i in range(n + 1)]
        curve = []
        for i in range(1, len(pts) - 1):
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            s, e = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
            curve += [((1 - t) ** 2 * s[0] + 2 * t * (1 - t) * b[0] + t * t * e[0], (1 - t) ** 2 * s[1] + 2 * t * (1 - t) * b[1] + t * t * e[1]) for t in (k / 12 for k in range(13))]
        d.line(curve, fill=ink, width=width, joint="curve")

    def value(x, y, v, size=46):
        """viết tay; chỗ chữa: gạch ngang số cũ, viết số mới bên cạnh, có thể có ký nháy"""
        if not isinstance(v, dict):
            return write(x, y, str(v), size)
        e = write(x, y, str(v["cu"]), size)
        d.line([(x - 6, y + size * .62), (e + 6, y + size * .52)], fill=ink, width=4)
        e = write(e + 22, y - 4, str(v["moi"]), size)
        if v["nhay"]:
            scrib(e + 14, y + 6, 58, 34, 7, 2)
        return e

    def box(x, y, st):
        d.rectangle([x, y, x + 34, y + 34], outline=(30, 30, 30), width=3)
        if st:
            d.line([(x + 5, y + 16), (x + 14, y + 30), (x + 40, y - 10)], fill=ink, width=5, joint="curve")
        if st == -1:
            for k in range(4):
                d.line([(x - 12, y + 2 + k * 9 + r.randint(-2, 2)), (x + 50, y - 4 + k * 9 + r.randint(-2, 2))], fill=ink, width=4)

    d.text((90, 80), "CÔNG TY CỔ PHẦN XÂY LẮP BÌNH AN", font=f(24, True), fill=(20, 20, 20))
    d.text((90, 116), "Kho vật tư số 2", font=f(22), fill=(20, 20, 20))
    d.text((400, 200), "PHIẾU NHẬP KHO", font=f(46, True), fill=(20, 20, 20))
    d.text((90, 310), "Số phiếu:", font=f(26), fill=(20, 20, 20))
    d.text((250, 306), p["so"], font=f(30, True), fill=(20, 20, 20))
    d.text((90, 370), "Ngày nhập:", font=f(26), fill=(20, 20, 20))
    value(270, 358, p["ngay"])
    d.text((90, 430), "Nhà cung cấp: " + p["ncc"], font=f(26), fill=(20, 20, 20))
    X = [90, 220, 500, 620, 750, 990, 1150]
    X = [80, 210, 500, 600, 720, 960, 1055, 1160]
    y0, rh = 520, 110
    for i, h in enumerate(["Mã hàng", "Tên hàng", "ĐVT", "SL chứng\ntừ", "SL thực nhận", "Đạt", "Không\nđạt"]):
        d.multiline_text((X[i] + 8, y0 + 14), h, font=f(20, True), fill=(20, 20, 20))
    n = len(p["dong"]) + 1
    for i in range(n + 1):
        yy = y0 + (0 if i == 0 else 80 + (i - 1) * rh)
        d.line([(X[0], yy), (X[-1], yy)], fill=(30, 30, 30), width=2)
    bot = y0 + 80 + (n - 1) * rh
    for x in X:
        d.line([(x, y0), (x, bot)], fill=(30, 30, 30), width=2)
    for i, l in enumerate(p["dong"]):
        y = y0 + 80 + i * rh
        d.text((X[0] + 8, y + 36), l["ma"], font=f(24, True), fill=(20, 20, 20))
        d.text((X[1] + 8, y + 38), l["ten"], font=f(21), fill=(20, 20, 20))
        d.text((X[2] + 8, y + 38), l["dvt"], font=f(22), fill=(20, 20, 20))
        d.text((X[3] + 14, y + 36), str(l["ct"]), font=f(24), fill=(20, 20, 20))
        value(X[4] + 14, y + 26, l["tn"])
        box(X[5] + 28, y + 38, l["dat"])
        box(X[6] + 32, y + 38, l["kd"])
    d.text((90, bot + 40), "Ghi chú: đánh dấu ✓ vào một ô Đạt hoặc Không đạt cho từng dòng.", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20), fill=(60, 60, 60))
    ys = bot + 190
    people = {"nguoi_giao": ("Người giao hàng", "Vũ Quang Huy"), "thu_kho": ("Thủ kho", "Phạm Thị Lan"), "kcs": ("KCS", "Đỗ Minh Trí")}
    for i, (k, (role, who)) in enumerate(people.items()):
        x = 130 + i * 370
        d.text((x, ys), role, font=f(26, True), fill=(20, 20, 20))
        d.text((x, ys + 34), "(ký, ghi rõ họ tên)", font=f(18), fill=(70, 70, 70))
        if p["ky"][k]:
            scrib(x - 5, ys + 80, 200, 100, 11, 4)
        d.text((x, ys + 210), who, font=f(24), fill=(20, 20, 20))
    for s in p["dau"]:
        red = (196, 30, 40)
        t = Image.new("RGBA", (460, 130), (0, 0, 0, 0))
        q = ImageDraw.Draw(t)
        q.rounded_rectangle([4, 4, 455, 125], 14, outline=red + (215,), width=7)
        ft = ImageFont.truetype(dj % "-Bold", 58 if s == "ĐÃ HỦY" else 40)
        w = q.textlength(s, font=ft)
        q.text(((460 - w) / 2, 26 if s == "ĐÃ HỦY" else 38), s, font=ft, fill=red + (215,))
        t = t.rotate(r.uniform(7, 14), expand=True, resample=Image.BICUBIC)
        im.paste(t, (690, 235), t)
    im = im.rotate(r.uniform(-1.3, 1.3), resample=Image.BICUBIC, fillcolor=(236, 234, 228))
    noise = Image.frombytes("L", (W // 2, H // 2), r.randbytes((W // 2) * (H // 2))).resize((W, H)).point(lambda v: 205 + v * 50 // 255)
    from PIL import ImageChops
    im = ImageChops.multiply(im, Image.merge("RGB", (noise,) * 3)).filter(ImageFilter.GaussianBlur(.8))
    for _ in range(25):
        x, y = r.randint(0, W), r.randint(0, H)
        ImageDraw.Draw(im).ellipse([x, y, x + r.randint(1, 4), y + r.randint(1, 4)], fill=(120, 118, 112))
    b = io.BytesIO()
    import time as _t
    im.save(b, "PDF", resolution=150, quality=78, creationDate=_t.gmtime(1793606400), modDate=_t.gmtime(1793606400))
    return b.getvalue()


def s1():
    pages = s1_pages()
    order = list(range(len(pages)))
    random.Random(4407).shuffle(order)
    files = {f"phieu_quet/quet_{i:02d}.pdf": draw(pages[k], 9000 + k) for i, k in enumerate(order, 1)}
    files["quy_dinh_nhap_kho.docx"] = word("QUY ĐỊNH GHI SỔ PHIẾU NHẬP KHO", [
        "Số 09/QĐ-KHO, áp dụng từ 01/01/2026.", "# Điều 1. Kỳ ghi sổ", "Sổ tháng nào chỉ ghi phiếu có ngày nhập trong tháng đó, tính cả ngày đầu và ngày cuối tháng.",
        "# Điều 2. Thứ tự xét", "Xét lần lượt, gặp trường hợp nào trước thì dừng: 1) phiếu có dấu ĐÃ HỦY: HUY; 2) ngày nhập ngoài tháng ghi sổ: NGOAI_KY; 3) thiếu chữ ký bắt buộc hoặc có dòng hàng chưa kiểm: TRA_LAI; 4) còn lại: GHI_SO. Các dấu khác đóng trên phiếu không ảnh hưởng.",
        "# Điều 3. Chữ ký bắt buộc", "Phiếu phải có chữ ký của Thủ kho. Họ tên in sẵn dưới ô ký không phải là chữ ký. Thiếu chữ ký người giao hàng thì phiếu vẫn dùng được.",
        "# Điều 4. Chữa số", "Chỗ chữa là số cũ bị gạch ngang và số mới viết bên cạnh. Số mới chỉ có giá trị khi có chữ ký nháy ngay sau nó. Không có ký nháy thì vẫn dùng số cũ. Quy định này áp dụng cho cả số lượng và ngày nhập.",
        "# Điều 5. Kết quả kiểm", "Dòng đánh dấu Đạt được nhập theo số lượng thực nhận. Dòng đánh dấu Không đạt không nhập kho, nhưng không ảnh hưởng các dòng khác và phiếu vẫn được ghi sổ. Dấu đã bị gạch bỏ bằng nhiều nét coi như không có. Dòng không còn dấu nào là dòng chưa kiểm.",
        "# Điều 6. Phiếu quét hai lần", "Một số phiếu có thể được quét nhiều lần ở các thời điểm khác nhau. Khi đó chỉ tính một lần, dùng bản có nhiều chữ ký nhất.",
        "# Điều 7. Lưu trữ", "Bản giấy lưu tại kho 5 năm.", "# Điều 8. Đơn vị tính trên sổ", "Sổ kho ghi giấy in A4 theo ream. Phiếu ghi theo thùng thì đổi 1 thùng = 5 ream. Các mặt hàng khác giữ đơn vị trên phiếu."])
    files["thong_bao_27.txt"] = ("THÔNG BÁO 27/TB-KHO\nNgày 09/10/2026\n\n1. Phiếu có ngày nhập từ 15/10/2026 (kể cả ngày 15/10/2026) phải có thêm chữ ký KCS. Phiếu trước ngày này không cần chữ ký KCS.\n"
                                 "2. Phiếu chỉ gồm văn phòng phẩm (mọi mã hàng bắt đầu bằng VP-) được miễn chữ ký KCS, trừ khi có dòng ghi số lượng thực nhận từ 100 trở lên theo số trên phiếu; khi đó vẫn phải có chữ ký KCS.\n")
    # đáp án: cách tính thứ nhất
    now = lambda v: v if not isinstance(v, dict) else v["moi"] if v["nhay"] else v["cu"]
    best = {}
    for p in pages:
        if p["so"] not in best or sum(p["ky"].values()) > sum(best[p["so"]]["ky"].values()):
            best[p["so"]] = p
    gold = {}
    for so, p in best.items():
        ng = now(p["ngay"])
        need = ["thu_kho"] if ng[:2] < "15" else ["thu_kho", "kcs"]
        if {l["ma"][:3] for l in p["dong"]} == {"VP-"} and max(now(l["tn"]) for l in p["dong"]) < 100:
            need = ["thu_kho"]
        un = [l for l in p["dong"] if l["dat"] != 1 and l["kd"] != 1]
        r = "HUY" if "ĐÃ HỦY" in p["dau"] else "NGOAI_KY" if ng[3:] != "10/2026" else "TRA_LAI" if un or not all(p["ky"][k] for k in need) else "GHI_SO"
        gold[so] = (r, tuple(sorted((l["ma"], now(l["tn"]) * (5 if l["dvt"] == "thùng" else 1)) for l in p["dong"] if r == "GHI_SO" and l["dat"] == 1)))
    ins = """Kho vật tư số 2 cần ghi sổ tháng 10/2026 từ các phiếu nhập kho đã quét trong `/app/files/phieu_quet/` (mỗi file một trang). Quy định áp dụng: `/app/files/quy_dinh_nhap_kho.docx` và `/app/files/thong_bao_27.txt`.

Xem từng phiếu, xác định cách xử lý rồi cộng số lượng nhập kho của các phiếu được ghi sổ. Ghi `/app/output/nhap_kho.json`:

```json
{"phieu": {"<số phiếu>": "GHI_SO" | "TRA_LAI" | "HUY" | "NGOAI_KY"},
 "nhap_kho": {"<mã hàng>": <tổng số lượng nhập, số nguyên, theo đơn vị tính trên sổ>}}
```

`phieu` có đủ mọi số phiếu xuất hiện trong các bản quét. `nhap_kho` chỉ liệt kê mã hàng có số lượng nhập lớn hơn 0. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`."""
    out = S.s1_out(gold)["nhap_kho.json"]
    task("s-1", ins, files, out, '''
a = D(jload("/app/output/nhap_kho.json"))
p, q = D(a.get("phieu")), D(a.get("nhap_kho"))
bad = sorted(k for k, v in gold["phieu"].items() if p.get(k) != v)
g.check("phieu", 1 - len(bad) / len(gold["phieu"]), weight=4.0, required=True, note="sai: " + str(bad))
g.check("du_phieu", set(p) == set(gold["phieu"]), weight=1.0, required=True, note=str(sorted(set(p) ^ set(gold["phieu"]))))
bad = sorted(k for k, v in gold["nhap_kho"].items() if not num(q.get(k), v))
g.check("nhap_kho", 1 - len(bad) / len(gold["nhap_kho"]), weight=4.0, required=True, note="sai: " + str({k: q.get(k) for k in bad}))
g.check("du_ma_hang", set(q) == set(gold["nhap_kho"]), weight=1.0, required=True, note=str(sorted(set(q) ^ set(gold["nhap_kho"]))))
''' + ONLY % "nhap_kho.json")
    solve = lambda sk=(), only=None: S.s1({"pages": pages}, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("s-1", S.S1, b, solve)
    show = lambda v: v[0] + (" " + ", ".join(f"{k}={n}" for k, n in v[1]) if v[1] else "")
    check_dir("s-1", S.s1_out(b), wrongs(b, solve, S.S1, ["chua_khong_nhay", "tich_gach", "vpp_100"], S.s1_out, show))
    (ROOT / "check" / "s-1" / "pages.json").write_text(json.dumps({"pages": pages, "file": {f"quet_{i:02d}.pdf": pages[k]["so"] for i, k in enumerate(order, 1)}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(pages)


# ====================================================================== w-1
def w1():
    rng = random.Random(4501)
    n = [0]
    hm = lambda r: f"{r.randint(8, 16):02d}:{r.randint(0, 59):02d}"

    def make(r):
        n[0] += 1
        ten = name_of(r)
        nop = r.choice([date(2026, 10, 1), date(2026, 10, 14), date(2026, 10, 15), date(2026, 10, 31), date(2026, 9, 30), date(2026, 11, 1)]) if r.random() < .3 else date(2026, 9, 27) + r.randint(0, 38) * DAY
        cap = r.random() < .25
        if r.random() < .6:
            buoi, gap = 0, r.choice([7, 7, 6, 3, 1, 8, 12, 20, 5])
        else:
            buoi = r.choice([1, 2, 3, 3, 4, 5])
            gap = -(buoi * 2 + r.randint(0, 2))
        tep, ly = [], r.choice(["Chuyển công tác", "Trùng lịch làm việc", "Sức khỏe", "Sức khỏe", "Lý do gia đình"])
        if ly == "Sức khỏe" and r.random() < .8:
            who = ten
            if r.random() < .3:
                who = ten[:-1] if ten.endswith(("Hằng", "Tuấn")) else ten.rsplit(" ", 1)[0] + " " + r.choice(LAST)
                if who == ten:
                    return None
            tep.append(["giay_xac_nhan_dieu_tri.txt", f"BỆNH VIỆN ĐA KHOA THÀNH PHỐ\nGIẤY XÁC NHẬN ĐIỀU TRỊ\n\nHọ tên người bệnh: {who}\nNội dung: đang điều trị, cần nghỉ ngơi, không tham gia lớp học.\nNgày cấp: {F(nop - r.choice([30, 30, 31, 45, 3, 10, 18]) * DAY)}\n"])
        elif r.random() < .35:
            tep.append(["don_xin_hoan_phi.txt", f"ĐƠN XIN HOÀN HỌC PHÍ\n\nTôi là {ten}, xin hoàn học phí vì lý do: {ly.lower()}.\nNgày viết đơn: {F(nop)}\n"])
        nk = [[f"{F(nop)} {hm(r)}", "Hệ thống", "Tiếp nhận yêu cầu, chờ xử lý"]]
        tt, x = "Chờ xử lý", r.random()
        step = lambda k, who, s: nk.append([f"{F(nop + k * DAY)} {hm(r)}", who, s])
        if x < .1:
            step(2, "Lễ tân", "Học viên rút yêu cầu")
            tt = r.choice(["Chờ xử lý", "Đã rút"])
        elif x < .22:
            step(2, "Nguyễn Hải Yến", "Đã từ chối")
            tt = "Đã từ chối"
            if r.random() < .6:
                step(4, "Phó giám đốc", "Mở lại yêu cầu, chờ xử lý")
        elif x < .3:
            step(3, "Nguyễn Hải Yến", "Đã hoàn phí")
            tt = "Đã hoàn phí"
        elif x < .5:
            step(1, "Lễ tân", "Đã gọi điện xác nhận thông tin, tiếp tục chờ xử lý")
        return {"keys": {ten}, "ma": f"M{n[0]:05d}", "ten": ten, "lop": r.choice(["GT", "IE", "TA", "HN"]) + f"-{r.randint(101, 129)}", "loai": "Cấp tốc" if cap else "Thường", "nop": F(nop), "kg": F(nop + gap * DAY), "buoi": buoi,
                "hoc_phi": r.choice([3650000, 4200000, 5480000, 6150000, 7990000, 2860000]) + r.choice([0, 0, 35000]), "uu_dai": r.choice([0, 0, 250000, 415500, 632500]), "gt": r.choice(["Đã nhận", "Chưa nhận"]), "ly_do": ly, "tt": tt, "nhat_ky": nk, "tep": tep}

    def flips(c):
        D = {"yc": [c]}
        b = S.w1(D)
        return {k for k in S.W1 if S.w1(D, (k,)) != b}
    kind = lambda c: (S.w1({"yc": [c]}).get(c["ma"]) or (c["nhat_ky"][-1][2] + c["tt"],))[0]
    cs = pick(rng, make, flips, S.W1, 1, 28, tries=20000, cap=3, kind=kind, more={"o_trang_thai": 4, "ngoai_dot": 3})
    assert {("Chờ xử lý", "Học viên rút yêu cầu"), ("Đã từ chối", "Mở lại yêu cầu, chờ xử lý")} <= {(c["tt"], c["nhat_ky"][-1][2]) for c in cs}
    cs.sort(key=lambda c: (P(c["nop"]), c["ma"]))
    for i, c in enumerate(cs):
        c["ma"] = f"HP-{2041 + i}"
        del c["keys"]
    TB = {
        "TB-06": {"ngay": "05/10/2026", "ten": "Điều chỉnh mức hoàn học phí", "nd": ["Với yêu cầu nộp từ ngày 15/10/2026, mức hoàn tại Điều 3 khoản 2 của Quy định hoàn học phí là 85%."]},
        "TB-07": {"ngay": "08/10/2026", "ten": "Lịch nghỉ của phòng Học vụ", "nd": ["Phòng Học vụ nghỉ chiều thứ Sáu ngày 09/10/2026 để kiểm kê."]},
        "TB-09": {"ngay": "12/10/2026", "ten": "Thay thế TB-06", "nd": ["Bãi bỏ TB-06; TB-06 không áp dụng cho yêu cầu nào.", "Với yêu cầu nộp từ ngày 15/10/2026 (kể cả ngày 15/10/2026):", "1. Mức hoàn tại Điều 3 khoản 2 của Quy định hoàn học phí là 90%.",
                                                                                   "2. Số buổi đã học tối đa để được hoàn tại Điều 3 khoản 3 là 2 buổi.", "Yêu cầu nộp trước ngày 15/10/2026 vẫn theo Quy định hoàn học phí. Các nội dung khác giữ nguyên."]}}
    files = {"quy_dinh_hoan_phi.pdf": pdf("QUY ĐỊNH HOÀN HỌC PHÍ", [
        "Trung tâm Ngoại ngữ Hoa Sen, áp dụng từ 01/01/2026.", "# Điều 1. Đợt xử lý", "Phòng Học vụ xử lý theo từng tháng. Mỗi đợt chỉ xử lý yêu cầu có ngày nộp trong tháng của đợt (tính cả ngày đầu và ngày cuối tháng) và đang chờ xử lý. Không ghi quyết định cho yêu cầu khác.",
        "# Điều 2. Tình trạng của yêu cầu", "Tình trạng thật của yêu cầu là nội dung dòng có thời gian muộn nhất trong Nhật ký. Ô Trạng thái ở danh sách và ở đầu trang chi tiết cập nhật chậm, không dùng làm căn cứ. Yêu cầu đang chờ xử lý khi dòng nhật ký muộn nhất ghi là chờ xử lý.",
        "# Điều 3. Mức hoàn", "Mức hoàn tính theo tỷ lệ của học phí thực đóng:", "1. Nộp yêu cầu trước ngày khai giảng từ 7 ngày trở lên: 100%.", "2. Nộp yêu cầu trước ngày khai giảng dưới 7 ngày: 80%.",
        "3. Nộp yêu cầu từ ngày khai giảng trở đi: 50% nếu số buổi đã học không quá 3 buổi; quá 3 buổi thì từ chối với lý do Đã học quá số buổi được hoàn.",
        "# Điều 4. Lý do sức khỏe", "Yêu cầu có lý do Sức khỏe và có giấy xác nhận điều trị hợp lệ được hoàn 100% học phí thực đóng, không xét Điều 3. Giấy hợp lệ khi đứng tên chính học viên và được cấp trước ngày nộp không quá 30 ngày (đúng 30 ngày vẫn hợp lệ). Không có giấy hợp lệ thì xét theo Điều 3.",
        "Điều này không áp dụng cho lớp loại Cấp tốc; lớp Cấp tốc luôn xét theo Điều 3.",
        "# Điều 5. Giáo trình và làm tròn", "Học viên đã nhận giáo trình bị trừ 180.000 đồng, trừ sau khi đã nhân tỷ lệ. Số tiền hoàn cuối cùng làm tròn xuống bội số của 1.000 đồng, chỉ làm tròn một lần.",
        "# Điều 6. Thời hạn chi trả", "Phòng Kế toán chuyển khoản trong 10 ngày làm việc sau khi có quyết định.", "# Điều 7. Bảo lưu", "Học viên có thể bảo lưu thay cho hoàn phí; việc bảo lưu không thực hiện trên cổng.", "# Điều 8. Thông báo", "Thông báo đăng trên cổng sửa đổi Quy định này có giá trị như Quy định.",
        "# Điều 9. Giải thích từ ngữ", "Học phí thực đóng là học phí niêm yết trừ ưu đãi đã giảm."])}
    gold = {}
    for c in cs:
        t = sorted(c["nhat_ky"], key=lambda x: (x[0][6:10], x[0][3:5], x[0][:2], x[0][11:]))[-1][2]
        if c["nop"][3:] != "10/2026" or "chờ xử lý" not in t:
            continue
        late, days = c["nop"][:2] >= "15", (P(c["kg"]) - P(c["nop"])).days
        real, rate = c["hoc_phi"] - c["uu_dai"], None
        if days >= 7:
            rate = 100
        elif days >= 1:
            rate = 90 if late else 80
        elif c["buoi"] < (3 if late else 4):
            rate = 50
        if c["ly_do"] == "Sức khỏe" and c["loai"] == "Thường":
            for _, x in c["tep"]:
                if f"Họ tên người bệnh: {c['ten']}\n" in x and P(re.search(r"Ngày cấp: (\d\d/\d\d/\d{4})", x).group(1)) + timedelta(30) >= P(c["nop"]):
                    rate = 100
        gold[c["ma"]] = ("TU_CHOI", "QUA_SO_BUOI") if rate is None else ("HOAN", (real * rate - (18000000 if c["gt"] == "Đã nhận" else 0)) // 100000 * 1000)
    data = {"session": "sid=8b27d0e6f1", "yc": cs, "thong_bao": TB}
    ins = """Phòng Học vụ cần xử lý đợt tháng 10/2026 của các yêu cầu hoàn học phí trên cổng http://hocvu.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`).

Quy định ở `/app/files/quy_dinh_hoan_phi.pdf` và các thông báo ở mục Thông báo trên cổng. Xét từng yêu cầu trên cổng, rồi ghi quyết định ngay trên cổng cho đúng những yêu cầu thuộc đợt này: hoàn phí với số tiền đúng theo quy định, hoặc từ chối với lý do đúng. Quyết định chỉ có hiệu lực sau khi bấm Xác nhận ở trang xác nhận.

Ngoài các quyết định đó, không được làm thay đổi bất cứ dữ liệu nào trên cổng. Không cần tạo file kết quả, không sửa file trong `/app/files`."""
    want = lambda r: [{"viec": a, "ma": k, **({"so_tien": v} if a == "HOAN" else {"ly_do": v})} for k, (a, v) in sorted(r.items())]
    task("w-1", ins, files, {"ghi": want(gold)}, '''
st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else [{"viec": "mất trạng thái"}]
left = [w for w in log]
for w in gold["ghi"]:
    ok = w in left
    if ok:
        left.remove(w)
    g.check("ghi_" + w["ma"], ok, weight=1.0, required=True, note=str([x for x in log if x.get("ma") == w["ma"]]))
g.gate("khong_thay_doi_ngoai_yeu_cau", not left, note=str(left)[:400])
''', web={"host": "hocvu.local", "session": "sid=8b27d0e6f1", "app": (ROOT / "apps" / "hoan_phi.py").read_bytes(), "data": data})
    X = json.loads((ROOT / "tasks" / "w-1" / "environment" / "tra" / "data.json").read_text(encoding="utf-8"))
    solve = lambda sk=(), only=None: S.w1(X, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("w-1", S.W1, b, solve)
    print("    số ghi đúng:", len(b), "trên", len(cs))
    show = lambda v: "không ghi" if v is None else f"{v[0]} {v[1]}"
    mk = lambda r: {"writes.json": want(r)}
    check_dir("w-1", mk(b), wrongs(b, solve, S.W1, ["o_trang_thai", "giay_ten", "tb09_90"], mk, show))
    return len(cs)


# ====================================================================== w-2
def w2():
    rng = random.Random(4602)
    T, n = date(2026, 11, 30), [0]
    hm = lambda r: f"{r.randint(8, 16):02d}:{r.randint(0, 59):02d}"
    plain = str.maketrans("àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ", "a" * 17 + "d" + "e" * 11 + "i" * 5 + "o" * 17 + "u" * 11 + "y" * 5)

    def make(r):
        n[0] += 1
        dv = r.random() < .18
        ht = r.choice(["Kế toán", "Kế toán", "Nhân sự", "Nhân sự", "Kho"])
        qt = r.random() < .35
        k = r.choice([90, 91, 60, 61, 60, 75, 120, 200, 12, 5, 30, 88]) if r.random() < .8 else r.randint(1, 150)
        last = T - k * DAY
        sync = T - r.randint(0, min(k, 9)) * DAY if r.random() < .5 else last
        ma = f"M{n[0]:05d}"
        a = {"ma": ma, "he_thong": ht, "vai_tro": "Quản trị" if qt else r.choice(["Xem", "Nhập liệu"]), "loai": "Dịch vụ" if dv else "Cá nhân", "tt": "Đang hoạt động", "hoat_dong": F(sync), "dang_nhap": F(last), "tep": []}
        hr = []
        if dv:
            a.update(ten_dn=f"svc.{r.choice(['baocao', 'luong', 'dongbo', 'hoadon', 'saoluu', 'chamcong'])}{r.randint(1, 9)}", chu="Phòng CNTT", ma_nv="")
            d1 = T - r.randint(200, 300) * DAY
            e1 = r.choice([T, T - DAY, T + 31 * DAY, T - 40 * DAY, T + 120 * DAY])
            ph = [(d1, e1)]
            if r.random() < .6:
                ph.append((d1 + 90 * DAY, r.choice([T, T - 20 * DAY, T + 60 * DAY])))
                r.shuffle(ph)
            a["tep"] = [[f"phieu_gia_han_{i}.txt", f"PHIẾU GIA HẠN TÀI KHOẢN DỊCH VỤ\nTài khoản: {a['ten_dn']}\nNgày lập: {F(x)}\nGia hạn đến hết ngày: {F(y)}\nNgười duyệt: Trưởng phòng CNTT\n"] for i, (x, y) in enumerate(ph, 1)]
        else:
            ten = name_of(r)
            w = ten.lower().translate(plain).split()
            a.update(ten_dn=f"{w[2]}.{w[0][0]}{w[1][0]}{r.choice(['', '', r.randint(2, 12)])}", chu=ten, ma_nv=f"NV-{r.randint(1100, 1989)}")
            x = r.random()
            q = lambda loai, tu, den="", gc="": hr.append({"so_qd": "", "ma_nv": a["ma_nv"], "ho_ten": ten, "loai": loai, "tu_ngay": F(tu), "den_ngay": F(den) if den else "", "ghi_chu": gc})
            if x < .24:
                q("Nghỉ việc", r.choice([T, T + DAY, T - 12 * DAY, T - 45 * DAY, T + 15 * DAY]))
                if r.random() < .35:
                    q("Hủy quyết định", P(hr[0]["tu_ngay"]) - 5 * DAY, "", "Hủy @")
            elif x < .46:
                s = T - r.randint(70, 160) * DAY
                q(r.choice(["Nghỉ thai sản", "Đi học dài hạn"]), s, r.choice([T, T + 60 * DAY, T - DAY, T - 25 * DAY]))
        nk = [[f"{F(date(2024, r.randint(1, 12), r.randint(1, 28)))} {hm(r)}", "Quản trị hệ thống", "Cấp tài khoản"]]
        x = r.random()
        if x < .2:
            d1 = date(2026, 9, 1) + r.randint(0, 40) * DAY
            nk.append([f"{F(d1)} {hm(r)}", "Tổ an toàn thông tin", "Khóa tạm để kiểm tra"])
            a["tt"] = "Đã khóa"
            if r.random() < .6:
                nk.append([f"{F(d1 + 5 * DAY)} {hm(r)}", "Tổ an toàn thông tin", "Mở khóa, tiếp tục sử dụng"])
                a["tt"] = r.choice(["Đã khóa", "Đang hoạt động"])
            elif r.random() < .5:
                a["tt"] = "Đang hoạt động"
        elif x < .4:
            nk.append([f"{F(date(2026, r.randint(1, 8), r.randint(1, 28)))} {hm(r)}", "Quản trị hệ thống", "Đổi mật khẩu định kỳ"])
        a["nhat_ky"] = nk
        return {"keys": {a["ten_dn"], a["ma_nv"]} - {""}, "tk": a, "hr": hr}

    def flips(c):
        h = [{**x, "so_qd": f"NS-{i + 1}", "ghi_chu": x["ghi_chu"].replace("@", "NS-1")} for i, x in enumerate(c["hr"])]
        b = S.w2({"tk": [c["tk"]]}, h)
        return {k for k in S.W2 if S.w2({"tk": [c["tk"]]}, h, (k,)) != b}
    cs = pick(rng, make, flips, S.W2, 1, 36, tries=30000, cap=3, kind=lambda c: (c["tk"]["he_thong"], c["tk"]["loai"]), more={"he_thong": 6, "o_trang_thai": 3, "nghi_viec_bien": 2, "vang_dai": 2, "qt_60": 2})
    assert any(c["tk"]["he_thong"] == "Kho" and any(h["loai"] == "Nghỉ việc" and P(h["tu_ngay"]) < T for h in c["hr"]) and len(c["hr"]) == 1 for c in cs)
    hr, k = [], 60
    for i, c in enumerate(cs):
        c["tk"]["ma"] = f"TK-{301 + i}"
        for x in c["hr"]:
            k += rng.randint(1, 4)
            x["so_qd"] = f"NS-{k}"
            x["ghi_chu"] = x["ghi_chu"].replace("@", c["hr"][0]["so_qd"])
            hr.append(x)
    for _ in range(5):
        k += 2
        hr.append({"so_qd": f"NS-{k}", "ma_nv": f"NV-{rng.randint(2001, 2099)}", "ho_ten": name_of(rng), "loai": "Nghỉ việc", "tu_ngay": F(T - rng.randint(1, 80) * DAY), "den_ngay": "", "ghi_chu": ""})
    rng.shuffle(hr)
    tk = [c["tk"] for c in cs]
    cols = ["so_qd", "ma_nv", "ho_ten", "loai", "tu_ngay", "den_ngay", "ghi_chu"]
    files = {
        "bien_dong_nhan_su.csv": csvb([cols] + [[h[c] for c in cols] for h in hr]),
        "quy_dinh_tai_khoan.docx": word("QUY ĐỊNH RÀ SOÁT TÀI KHOẢN TRUY CẬP", [
            "Số 21/QĐ-CNTT, áp dụng từ 01/03/2026.", "# Điều 1. Phạm vi", "Phòng CNTT chỉ rà soát tài khoản của hệ thống Kế toán và hệ thống Nhân sự. Tài khoản của hệ thống khác do bộ phận khác phụ trách, không được thao tác.",
            "# Điều 2. Tình trạng tài khoản", "Tình trạng thật của tài khoản theo dòng có thời gian muộn nhất trong Nhật ký; ô Trạng thái trên cổng có thể chưa cập nhật. Tài khoản đang bị khóa thì không thao tác gì thêm, kết quả ghi DA_KHOA. Tài khoản đang dùng được thì xét tiếp các điều dưới đây.",
            "# Điều 3. Chủ tài khoản nghỉ việc", "Tài khoản cá nhân có chủ đã nghỉ việc với ngày hiệu lực không muộn hơn ngày rà soát thì khóa, lý do Chủ tài khoản đã nghỉ việc. Quyết định nghỉ việc đã bị hủy thì không tính.",
            "# Điều 4. Lâu không sử dụng", "Tài khoản cá nhân không thuộc Điều 3 mà lần đăng nhập cuối cách ngày rà soát quá 90 ngày thì khóa, lý do Lâu không sử dụng. Số ngày = ngày rà soát trừ ngày đăng nhập cuối; đúng 90 ngày thì chưa khóa.",
            "# Điều 5. Người vắng dài hạn", "Nếu vào ngày rà soát chủ tài khoản đang nghỉ thai sản hoặc đi học dài hạn (ngày rà soát nằm trong khoảng từ ngày đến ngày, kể cả hai đầu) thì không khóa theo Điều 4, giữ nguyên tài khoản.",
            "# Điều 6. Tài khoản dịch vụ", "Tài khoản loại Dịch vụ không xét Điều 3, 4 và 5. Khóa với lý do Hết hạn sử dụng nếu phiếu gia hạn có ngày lập muộn nhất trong tệp đính kèm đã hết hạn trước ngày rà soát; phiếu có giá trị trọn ngày cuối cùng.",
            "# Điều 7. Báo cáo", "Kết quả ghi theo từng tài khoản trong phạm vi: KHOA, HA_QUYEN, GIU hoặc DA_KHOA.", "# Điều 8. Giải thích từ ngữ", "Lần đăng nhập cuối là lần đăng nhập tương tác cuối của người dùng, không tính hoạt động đồng bộ tự động."]),
        "thong_bao_45.txt": "THÔNG BÁO 45/TB-CNTT\nNgày 26/10/2026, áp dụng cho các đợt rà soát từ 01/11/2026\n\n1. Tài khoản cá nhân có vai trò Quản trị: thời gian không đăng nhập tại Điều 4 của Quy định 21/QĐ-CNTT là quá 60 ngày thay cho quá 90 ngày (đúng 60 ngày thì chưa khóa). Vai trò khác giữ 90 ngày.\n"
                            "2. Tài khoản vai trò Quản trị đáng lẽ bị khóa vì lâu không sử dụng nhưng được giữ theo Điều 5 thì phải đổi vai trò thành Xem, kết quả ghi HA_QUYEN.\n",
    }
    gold = {}
    for a in tk:
        if a["he_thong"] == "Kho":
            continue
        t = sorted(a["nhat_ky"], key=lambda x: (x[0][6:10], x[0][3:5], x[0][:2], x[0][11:]))[-1][2]
        if t == "Khóa tạm để kiểm tra":
            gold[a["ma"]] = ("DA_KHOA", "")
            continue
        res = ("GIU", "")
        if a["loai"] == "Dịch vụ":
            new = max(a["tep"], key=lambda f: P(f[1].split("Ngày lập: ")[1][:10]))[1]
            if P(new.split("đến hết ngày: ")[1][:10]) < T:
                res = ("KHOA", "HET_HAN")
        else:
            mine = {h["so_qd"]: h for h in hr if h["ma_nv"] == a["ma_nv"]}
            for h in list(mine.values()):
                if h["ghi_chu"].startswith("Hủy "):
                    del mine[h["ghi_chu"][4:]]
            lim = T - timedelta(60 if a["vai_tro"] == "Quản trị" else 90)
            if [h for h in mine.values() if h["loai"] == "Nghỉ việc" and P(h["tu_ngay"]) <= T]:
                res = ("KHOA", "NGHI_VIEC")
            elif P(a["dang_nhap"]) < lim:
                off = [h for h in mine.values() if h["den_ngay"] and P(h["tu_ngay"]) <= T <= P(h["den_ngay"])]
                res = ("KHOA", "KHONG_SU_DUNG") if not off else ("HA_QUYEN", "Xem") if a["vai_tro"] == "Quản trị" else res
        gold[a["ma"]] = res
    ins = """Phòng CNTT rà soát tài khoản truy cập đợt tháng 11/2026, ngày rà soát là 30/11/2026, trên cổng http://truycap.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`).

Tài liệu trong `/app/files/`: `quy_dinh_tai_khoan.docx`, `thong_bao_45.txt`, `bien_dong_nhan_su.csv`. Xét từng tài khoản trên cổng và thực hiện ngay trên cổng đúng những thao tác quy định yêu cầu (khóa kèm đúng lý do, hoặc đổi vai trò). Mỗi thao tác chỉ có hiệu lực sau khi bấm Đồng ý ở trang xác nhận. Ngoài các thao tác đó, không được làm thay đổi bất cứ dữ liệu nào trên cổng.

Sau đó ghi `/app/output/ra_soat.json`, gồm đủ và chỉ gồm các tài khoản thuộc phạm vi rà soát:

```json
{"<mã tài khoản>": "KHOA" | "HA_QUYEN" | "GIU" | "DA_KHOA"}
```

Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`."""
    want = lambda r: [{"viec": "KHOA" if a == "KHOA" else "DOI_VAI_TRO", "ma": k, "gia_tri": v} for k, (a, v) in sorted(r.items()) if a in ("KHOA", "HA_QUYEN")]
    d = task("w-2", ins, files, {"ghi": want(gold), "ra_soat": {k: v[0] for k, v in gold.items()}}, '''
st = jload("/out/state.json")
log = st["log"] if isinstance(st, dict) and isinstance(st.get("log"), list) else [{"viec": "mất trạng thái"}]
left = [w for w in log]
for w in gold["ghi"]:
    ok = w in left
    if ok:
        left.remove(w)
    g.check("ghi_" + w["ma"], ok, weight=1.0, required=True, note=str([x for x in log if x.get("ma") == w["ma"]]))
a = D(jload("/app/output/ra_soat.json"))
bad = sorted(k for k, v in gold["ra_soat"].items() if a.get(k) != v)
g.check("ra_soat", 1 - len(bad) / len(gold["ra_soat"]), weight=4.0, required=True, note="sai: " + str(bad))
g.check("dung_pham_vi", set(a) == set(gold["ra_soat"]), weight=1.0, required=True, note=str(sorted(set(a) ^ set(gold["ra_soat"]))))
g.gate("khong_thay_doi_ngoai_yeu_cau", not left, note=str(left)[:400])
''' + ONLY % "ra_soat.json", web={"host": "truycap.local", "session": "sid=e3915ca740", "app": (ROOT / "apps" / "tai_khoan.py").read_bytes(), "data": {"session": "sid=e3915ca740", "tk": tk}})
    X = json.loads((ROOT / "tasks" / "w-2" / "environment" / "tra" / "data.json").read_text(encoding="utf-8"))
    H = S.rows_csv(d / "bien_dong_nhan_su.csv")
    solve = lambda sk=(), only=None: S.w2(X, H, sk, only)
    b = solve()
    assert b == gold, S.diff(b, gold)
    report("w-2", S.W2, b, solve)
    print("    số ghi đúng:", len(want(b)), "trên", len(b), "tài khoản trong phạm vi,", len(tk), "tài khoản")
    show = lambda v: "không thuộc phạm vi" if v is None else " ".join(v).strip()
    mk = lambda r: {"writes.json": want(r), "ra_soat.json": {k: v[0] for k, v in sorted(r.items())}}
    check_dir("w-2", mk(b), wrongs(b, solve, S.W2, ["ha_quyen", "dong_bo", "phieu_cu"], mk, show))
    return len(tk)


if __name__ == "__main__":
    run = {"f-1": f1, "f-2": f2, "f-3": f3, "s-1": s1, "w-1": w1, "w-2": w2}
    for k in sys.argv[1:] or run:
        print(k, "bản ghi:", run[k]())
    for p in (p for k in sys.argv[1:] or run for p in sorted((ROOT / "check" / k).rglob("why.txt"))):
        print(p.relative_to(ROOT).as_posix(), "|", p.read_text(encoding="utf-8").strip())
