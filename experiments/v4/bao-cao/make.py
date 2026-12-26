"""Dựng báo cáo kỹ thuật (docx) từ số liệu trong facts.json: python runs/report4/make.py"""
import json, pathlib, sys
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image, ImageDraw, ImageFont
H = pathlib.Path(__file__).parent
f = json.loads((H / "facts.json").read_text(encoding="utf-8"))

# ---- sơ đồ
S = 2
W, Hh = 1500 * S, 560 * S
im = Image.new("RGB", (W, Hh), "white"); d = ImageDraw.Draw(im)
ft = lambda n, b=False: ImageFont.truetype("C:/Windows/Fonts/" + ("arialbd.ttf" if b else "arial.ttf"), n * S)
def box(x, y, w, h, title, lines, fill, edge):
    d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + h) * S), 12 * S, fill=fill, outline=edge, width=2 * S)
    d.text(((x + 14) * S, (y + 10) * S), title, font=ft(20, True), fill="#111")
    for i, l in enumerate(lines): d.text(((x + 14) * S, (y + 40 + i * 24) * S), l, font=ft(17), fill="#333")
def arrow(x1, y1, x2, y2, label="", lx=0, ly=0, both=False):
    d.line((x1 * S, y1 * S, x2 * S, y2 * S), fill="#444", width=3 * S)
    import math
    for (ax, ay, bx, by) in ([(x1, y1, x2, y2)] + ([(x2, y2, x1, y1)] if both else [])):
        t = math.atan2(by - ay, bx - ax)
        d.polygon([(bx * S, by * S)] + [((bx - 14 * math.cos(t + s)) * S, (by - 14 * math.sin(t + s)) * S) for s in (-0.45, 0.45)], fill="#444")
    if label: d.text((lx * S, ly * S), label, font=ft(16), fill="#444")
A, B, C, G = ("#e8f1fb", "#3b78b5"), ("#eaf6ea", "#4a934a"), ("#fdf3e3", "#c98a2b"), ("#f3ecfa", "#8257b0")
box(20, 30, 300, 150, "1. Khảo sát", ["tệp, tài liệu, màn hình: mã", "web: mã mở trang gốc,", "V Pro chọn link để mở"], *B)
box(400, 30, 300, 150, "2. Đọc trang scan", f["reader_box"], *A)
box(780, 30, 320, 150, "3. Vòng lặp gọi tool", f["driver_box"], *A)
box(1180, 30, 300, 150, "4. Soát trạng thái cuối", ["mã: lỗi chắc chắn, sự kiện", "V Pro: tính lại từ chứng cứ", "gốc, không đọc lời kể"], *A)
arrow(320, 105, 400, 105); arrow(700, 105, 780, 105); arrow(1100, 85, 1180, 85, "finish", 1112, 58); arrow(1180, 130, 1100, 130, "nghi ngờ", 1104, 136)
box(20, 330, 680, 190, "Môi trường của nhiệm vụ", ["/app: tệp nguồn, /app/output", "bash, edit, view, read_pages: chạy bằng exec", "web: đăng nhập sẵn, đọc bảng và biểu mẫu, chặn gửi trùng", "màn hình: chỉ ảnh chụp, chuột, bàn phím; lệnh khác chạy trong lồng"], *C)
box(780, 330, 320, 190, "Bộ gọi model dùng chung", ["giới hạn từng model, từng phút", "nhận theo luồng, cắt request treo", "429, 5xx: chờ và gửi lại", "tới hết giờ của nhiệm vụ"], *G)
box(1180, 330, 300, 190, "Gateway của BTC", ["V Flash, V Swift, V Pro", "theo vai đã chọn"], *C)
arrow(860, 180, 560, 330, "tool", 640, 262, True); arrow(960, 180, 940, 330, "lời gọi", 962, 245, True); arrow(1100, 425, 1180, 425, both=True)
im.resize((W // S * 2 // 2, Hh // S * 2 // 2), Image.LANCZOS) if False else None
im.save(H / "so_do.png")

# ---- văn bản
D = docx.Document()
s = D.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2.1); s.top_margin = s.bottom_margin = Cm(1.8)
st = D.styles["Normal"]; st.font.name = "Times New Roman"; st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman"); st.font.size = Pt(11.5)
st.paragraph_format.space_after = Pt(5); st.paragraph_format.line_spacing = 1.04
for n, z in (("Heading 1", 13.5), ("Title", 18)):
    h = D.styles[n]; h.font.name = "Times New Roman"; h.element.rPr.rFonts.set(qn("w:asciiTheme"), "Times New Roman"); h.element.rPr.rFonts.attrib.pop(qn("w:asciiTheme"), None); h.element.rPr.rFonts.attrib.pop(qn("w:hAnsiTheme"), None)
    h.element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman"); h.element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman"); h.font.size = Pt(z); h.font.color.rgb = RGBColor(0x1b, 0x3a, 0x5c); h.font.bold = True
D.styles["Heading 1"].paragraph_format.space_before = Pt(9); D.styles["Heading 1"].paragraph_format.space_after = Pt(3); D.styles["Heading 1"].paragraph_format.keep_with_next = True
def para(t, style=None):
    p = D.add_paragraph(style=style)
    for i, x in enumerate(t.split("**")): p.add_run(x).bold = bool(i % 2)
    return p
def bullets(*ts):
    for t in ts:
        p = para(t, "List Bullet"); p.paragraph_format.space_after = Pt(2)
def code(*ls):
    p = D.add_paragraph(); p.paragraph_format.left_indent = Cm(0.5)
    r = p.add_run("\n".join(ls)); r.font.name = "Consolas"; r.font.size = Pt(9)
def table(rows, widths):
    t = D.add_table(rows=0, cols=len(widths)); t.style = "Light Grid Accent 1"; t.autofit = False
    for i, r in enumerate(rows):
        cs = t.add_row().cells
        for j, v in enumerate(r):
            cs[j].width = Cm(widths[j]); p = cs[j].paragraphs[0]; p.paragraph_format.space_after = Pt(1); p.paragraph_format.keep_with_next = i == 0 or len(rows) <= 7 and i < len(rows) - 1; q = p.add_run(str(v)); q.font.size = Pt(10.5); q.bold = i == 0 or j == 0
    for r in t.rows: r._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    trp = t.rows[0]._tr.get_or_add_trPr(); e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); trp.append(e)
    D.add_paragraph().paragraph_format.space_after = Pt(2)
for b in f["body"]:
    k, v = b[0], b[1:]
    if k == "title":
        p = D.add_paragraph(v[0], style="Title"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
        p = D.add_paragraph(v[1]); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif k == "h": D.add_heading(v[0], 1)
    elif k == "p": para(v[0])
    elif k == "ul": bullets(*v)
    elif k == "code": code(*v)
    elif k == "table": table(v[0], v[1])
    elif k == "pic": D.add_picture(str(H / "so_do.png"), width=Cm(16.6)); D.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER; c = para(v[0]); c.alignment = WD_ALIGN_PARAGRAPH.CENTER; c.runs[0].italic = True
D.core_properties.author = "BengBeng"; D.core_properties.title = "Báo cáo kỹ thuật"; D.core_properties.comments = ""
D.save(H / (sys.argv[1] if len(sys.argv) > 1 else "bao_cao_ky_thuat.docx"))
