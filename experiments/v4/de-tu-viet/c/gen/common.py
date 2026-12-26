import hashlib, json, os, shutil
from pathlib import Path
from xml.sax.saxutils import escape
C = Path(__file__).resolve().parents[1]
TASKS, CHECK = C / "tasks", C / "check"
ENV_IMG = "vnptaihackathon/track2-env-base@sha256:3737df3e0e3b27601753ce36c12c8a294d7f513aca2f153b4983cfc2410f2c41"
VER_IMG = "vnptaihackathon/track2-verifier-base@sha256:3e849538653f22ad62a3fa8a6d5ad44bafc24c1e001d19df48825a36159c2148"
GUI_IMG = "vnptaihackathon/track2-gui-desktop@sha256:555266862c2a2291fb9d9e7d0d26290309a4fa482238f463eaa139b390af3fcc"
F = "C:/Windows/Fonts/"


def fresh(name):
    t = TASKS / name
    if t.exists():
        shutil.rmtree(t)
    (t / "environment" / "files").mkdir(parents=True)
    (t / "tests").mkdir()
    k = CHECK / name
    if k.exists():
        shutil.rmtree(k)
    k.mkdir(parents=True)
    return t


def w(p, s):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s.encode("utf-8"))


def jd(p, o):
    w(p, json.dumps(o, ensure_ascii=False, indent=1) + "\n")


def toml(name, hosts=(), service=None, src=None):
    art = ['  { source = "/app/output" },', '  { source = "/app/files" },']
    if service:
        art.append('  { source = "/out/state.json", service = "%s" },' % service)
    s = 'schema_version = "1.4"\n\nartifacts = [\n' + "\n".join(art) + "\n]\n\n"
    s += '[task]\nname = "holdout/%s"\nversion = "0.1.0"\n\n[agent]\ntimeout_sec = 600.0\n\n' % name
    hs = list(hosts) + ["pypi.org", "files.pythonhosted.org", "deb.debian.org"]
    s += '[environment]\nbuild_timeout_sec = 600.0\nnetwork_mode = "allowlist"\nallowed_hosts = [' + ", ".join('"%s"' % h for h in hs) + ']\n\n'
    s += '[verifier]\ntimeout_sec = 120.0\nenvironment_mode = "separate"\nnetwork_mode = "no-network"\n'
    if service:
        s += '\n[[verifier.collect]]\nservice = "%s"\ncommand = "mkdir -p /out && cp %s /out/state.json"\n' % (service, src)
    return s


def tests(t, gold, grade):
    fd = t / "environment" / "files"
    gold = dict(gold)
    gold["nguon"] = {str(p.relative_to(fd)).replace(os.sep, "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(fd.rglob("*")) if p.is_file()}
    jd(t / "tests" / "gold.json", gold)
    w(t / "tests" / "Dockerfile", "FROM %s\nCOPY . /tests/\n" % VER_IMG)
    w(t / "tests" / "test.sh", "#!/bin/bash\npython3 /tests/grade.py\n")
    w(t / "tests" / "grade.py", GRADE_HEAD + grade.strip() + "\n" + GRADE_TAIL)


def env_plain(t):
    w(t / "environment" / "Dockerfile", "FROM %s\nCOPY files/ /app/files/\nRUN mkdir -p /app/output\n" % ENV_IMG)


def env_web(t, host, sid, appdir="site"):
    w(t / "environment" / "Dockerfile", "FROM %s\nCOPY files/ /app/files/\nRUN mkdir -p /app/output && printf 'sid=%s' > /app/.session\n" % (ENV_IMG, sid))
    w(t / "environment" / "docker-compose.yaml", f"""services:
  main:
    depends_on:
      site:
        condition: service_healthy
  site:
    image: {ENV_IMG}
    pull_policy: missing
    command: ["python3", "/srv2/app.py"]
    volumes:
      - ./{appdir}/app.py:/srv2/app.py:ro
      - ./{appdir}/data.json:/seed/data.json:ro
    healthcheck:
      test: ["CMD", "python3", "-c", "import socket; socket.create_connection(('127.0.0.1', 8080), 2).close()"]
      interval: 1s
      timeout: 3s
      retries: 30
    networks:
      default:
        aliases: ["{host}"]
""")


GRADE_HEAD = '''import hashlib, json, os, subprocess, tempfile, unicodedata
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


'''
GRADE_TAIL = '''g.gate("khong_sua_nguon", all(sha("/app/files/" + k) == v for k, v in gold["nguon"].items()) and listing("/app/files") == sorted(gold["nguon"]), note=str(listing("/app/files"))[:300])
g.write()
'''


# ---------- tài liệu ----------
def pdf(path, blocks, size=10.5, margin=56, font="times"):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib import colors
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    fam = {"times": ("times.ttf", "timesbd.ttf", "timesi.ttf"), "arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf")}[font]
    for n, f in zip(("R", "B", "I"), fam):
        pdfmetrics.registerFont(TTFont(font + n, F + f))
    pdfmetrics.registerFontFamily(font + "R", normal=font + "R", bold=font + "B", italic=font + "I", boldItalic=font + "B")
    st = lambda **k: ParagraphStyle("x", **{**dict(fontName=font + "R", fontSize=size, leading=size * 1.38, spaceAfter=5), **k})
    S = {"p": st(alignment=4), "c": st(alignment=1), "t1": st(alignment=1, fontName=font + "B", fontSize=size + 3.5, leading=(size + 3.5) * 1.3, spaceAfter=8),
         "h": st(fontName=font + "B", spaceBefore=7, spaceAfter=3, keepWithNext=1), "f": st(fontSize=size - 2, leading=(size - 2) * 1.3, textColor=colors.HexColor("#333333")),
         "li": st(leftIndent=16, alignment=4), "r": st(alignment=2)}
    fl = []
    for b in blocks:
        if b[0] == "pb":
            fl.append(PageBreak())
        elif b[0] == "sp":
            fl.append(Spacer(1, b[1]))
        elif b[0] == "tb":
            cs = st(spaceAfter=0, fontSize=size - 0.8, leading=(size - 0.8) * 1.25)
            hs = st(spaceAfter=0, fontSize=size - 0.8, leading=(size - 0.8) * 1.25, fontName=font + "B")
            data = [[Paragraph(str(x), hs if i == 0 else cs) for x in r] for i, r in enumerate(b[1])]
            tb = Table(data, colWidths=b[2] if len(b) > 2 else None, repeatRows=1)
            tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            fl += [tb, Spacer(1, 7)]
        else:
            fl.append(Paragraph(b[1], S[b[0]]))

    def foot(cv, doc):
        cv.setFont(font + "R", 8)
        cv.drawCentredString(A4[0] / 2, 28, "Trang %d" % doc.page)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=margin, rightMargin=margin, topMargin=50, bottomMargin=48, title="", author="", invariant=1).build(fl, onFirstPage=foot, onLaterPages=foot)


def docx(path, blocks):
    import docx as D
    from docx.shared import Pt
    d = D.Document()
    d.styles["Normal"].font.name = "Times New Roman"
    d.styles["Normal"].font.size = Pt(12)
    for b in blocks:
        if b[0] == "tb":
            tb = d.add_table(rows=0, cols=len(b[1][0]))
            tb.style = "Table Grid"
            for i, r in enumerate(b[1]):
                cells = tb.add_row().cells
                for c, x in zip(cells, r):
                    c.text = ""
                    c.paragraphs[0].add_run(str(x)).bold = i == 0
            d.add_paragraph()
        elif b[0] == "t1":
            p = d.add_paragraph(); p.alignment = 1; r = p.add_run(b[1]); r.bold = True; r.font.size = Pt(15)
        elif b[0] == "h":
            d.add_paragraph().add_run(b[1]).bold = True
        elif b[0] == "c":
            d.add_paragraph(b[1]).alignment = 1
        elif b[0] == "f":
            r = d.add_paragraph().add_run(b[1]); r.italic = True; r.font.size = Pt(9.5)
        else:
            d.add_paragraph(b[1])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    d.save(str(path))


def xlsx(path, sheets):
    """sheets: {tên: (dòng trên bảng, tiêu đề, các dòng, chú thích dưới bảng, độ rộng)}"""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    th = Side(style="thin", color="999999")
    for name, (top, head, rows, notes, widths) in sheets.items():
        s = wb.create_sheet(name)
        r = 1
        for x in top:
            s.cell(r, 1, x).font = Font(bold=r == 1, size=13 if r == 1 else 11)
            r += 1
        for j, h in enumerate(head, 1):
            c = s.cell(r, j, h); c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="DDE6F0"); c.border = Border(th, th, th, th); c.alignment = Alignment(wrap_text=True, vertical="center")
        for row in rows:
            r += 1
            for j, x in enumerate(row, 1):
                c = s.cell(r, j, x); c.border = Border(th, th, th, th)
                if hasattr(x, "year"):
                    c.number_format = "dd/mm/yyyy hh:mm" if hasattr(x, "hour") and (x.hour or x.minute) else "dd/mm/yyyy"
        r += 1
        for x in notes:
            r += 1
            s.cell(r, 1, x).font = Font(italic=True, size=10)
        for j, wd in enumerate(widths, 1):
            s.column_dimensions[openpyxl.utils.get_column_letter(j)].width = wd
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(path))


def out_xlsx(path, sheets):
    import openpyxl
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for n, rows in sheets.items():
        s = wb.create_sheet(n)
        for r in rows:
            s.append(r)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(path))


def agree(name, a, b):
    assert a == b, (name, [(k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)][:8] if isinstance(a, dict) else (a, b))
    print(name, "hai lời giải khớp")
