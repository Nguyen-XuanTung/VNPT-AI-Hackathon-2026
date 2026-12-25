"""Khảo sát môi trường bằng mã, trước lời gọi model đầu tiên. In một JSON:
{"card": văn bản, "scans": [mục ảnh/trang không có lớp chữ], "gui": "x11"|"http"|"", "site": địa chỉ hoặc "", "outputs": [...]}.
Trang web được khảo sát ở các lần gọi riêng (`site`), nên trang treo không làm mất phần tệp.

Chỉ xem /app và dịch vụ mà đề nêu. Lưu hash tệp nguồn để kiểm tra cuối bài.
"""
import codecs, collections, contextlib, glob, hashlib, html, json, os, re, shutil, subprocess as sp, sys, time, unicodedata, zipfile

sys.path.insert(0, "/tmp/.hx")
SKIP = {".session", ".gui_token"}
IMG = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff")


def hidden():
    """Tệp riêng của phần mềm trên màn hình (xem `private`): không khảo sát, không báo thay đổi, lệnh của model không mở được."""
    try:
        return json.load(open("/tmp/.hx/cage.json")).get("hide") or []
    except (OSError, ValueError):
        return []


def walk(root="/app"):
    out, hide = [], hidden()
    under = lambda p: any(p == h or p.startswith(h + "/") for h in hide)
    for d, ds, fs in os.walk(root):
        ds[:] = sorted(x for x in ds if not under(os.path.join(d, x)))
        if (d + "/").startswith("/app/output/"):
            continue
        out += [p for p in (os.path.join(d, f) for f in sorted(fs)) if os.path.isfile(p) and not under(p)]      # bỏ liên kết hỏng, ống, socket
    return out


SYSTEM = ("/usr", "/lib", "/lib64", "/bin", "/sbin", "/etc", "/proc", "/sys", "/dev", "/run", "/var", "/tmp/.hx", "/tmp/w")
COMMON = {"/", "/root", "/home", "/app", "/app/files", "/app/output", "/app/data", "/tmp", "/opt", "/srv", "/mnt", "/data", "/work"}
SHELF = ("/opt", "/srv", "/home", "/data", "/mnt", "/media", "/usr/local", "/usr/local/share", "/usr/local/lib", "/usr/games", "/usr/share/games", "/var", "/var/lib", "/var/opt", "/var/local",
         "/var/cache", "/var/www", "/root", "/root/.config", "/root/.local", "/root/.local/share", "/root/.local/state")
STOCK = set("bin etc games include lib man sbin share src ca-certificates fonts pkgconfig backups cache local lock log mail opt run spool tmp www state adduser apt debconf dpkg fontconfig ghostscript "
            "ldconfig libreoffice misc openbox pam python shells.state systemd ucf vim xfonts xkb dbus polkit-1 .bashrc .profile .wget-hsts .cache .config .local .npm .pki .bash_history .python_history .mozilla".split())
DATA = re.compile(r"\.(db|sqlite3?|db3)(-\w+)?$")


def private(instr):
    """Mã và dữ liệu của phần mềm trên màn hình X11 này. Hai nguồn: mọi thứ nằm ở những nơi mà image nền để trống (/opt, /srv, /var/lib...), và chỗ của các tiến trình đang chạy, tìm qua /proc.
    Thứ mà đề nêu tên thì không giấu, trừ đúng tệp chương trình và tệp cơ sở dữ liệu của tiến trình đang chạy; thư mục dùng chung thì chỉ giấu đúng tệp."""
    named = {x.rstrip(".,;:/") for x in re.findall(r"/[\w.-]+(?:/[\w.-]+)*", instr)}
    system = lambda p: any(p == s or p.startswith(s + "/") for s in SYSTEM)
    given = lambda p: any(n == p or n not in COMMON and p.startswith(n + "/") for n in named)
    inside = lambda p: any(n.startswith(p + "/") for n in named)
    hide, mine = set(), os.getpid()

    def add(d, f=""):
        """Giấu cả thư mục `d` nếu được, không thì chỉ tệp `f`."""
        d = os.path.realpath(d)
        if not system(d) and d not in COMMON and not given(d) and not inside(d):
            hide.add(d)
        elif f and os.path.isfile(f := os.path.realpath(f)) and not system(f) and f not in named:
            hide.add(f)

    def shelf(d, stock):
        with contextlib.suppress(OSError):
            for n in os.listdir(d):
                p = os.path.join(d, n)
                if p in SHELF or os.path.islink(p) or stock and (n in STOCK or n.startswith(("python3", "libpython"))) or given(p):
                    continue
                if inside(p):
                    shelf(p, False)
                else:
                    hide.add(p)
    for d in SHELF:
        if not given(d):
            shelf(d, True)
    for p in walk():
        if DATA.search(p) and not p.startswith("/app/files/") and p not in named:
            hide.add(p)
    for pid in filter(str.isdigit, os.listdir("/proc")):
        q = f"/proc/{pid}/"
        try:
            args = [x for x in open(q + "cmdline", encoding="utf8", errors="replace").read().split("\0") if x]
            if int(pid) == mine or not args or any("/tmp/.hx/" in a for a in args) or args[0].rsplit("/", 1)[-1] in ("bash", "sh", "dash", "Xvfb", "Xorg", "sleep", "tini", "xdotool") and len(args) < 2:
                continue
            env = dict(x.split("=", 1) for x in open(q + "environ", encoding="utf8", errors="replace").read().split("\0") if "=" in x)
            cwd, homes = os.readlink(q + "cwd"), []
            for a in args[:6]:
                f = os.path.join(cwd, a)
                if os.path.isfile(f) and not system(os.path.realpath(f)) and (re.search(r"\.(py|pyz|pyw|js|jar|rb|pl|tcl|sh|AppImage)$", a) or a == args[0]):
                    add(os.path.dirname(f), f)
                    homes.append(os.path.dirname(os.path.realpath(f)))
            if "-m" in args[:5]:                                             # python3 -m ten_goi
                name = args[args.index("-m") + 1].split(".")[0]
                for base in [cwd, *env.get("PYTHONPATH", "").split(":")]:
                    if base and (os.path.isdir(f"{base}/{name}") or os.path.isfile(f"{base}/{name}.py")):
                        add(base, f"{base}/{name}.py")
                        homes.append(base)
            if homes and cwd not in homes and any(re.search(r"\.(db|sqlite3?|db3|json|dat)$", x) for x in os.listdir(cwd)):
                add(cwd)
            for fd in os.listdir(q + "fd"):
                f = os.readlink(q + "fd/" + fd)
                if DATA.search(f) and os.path.isfile(f):
                    add(os.path.dirname(f), f)
        except (OSError, ValueError, IndexError):                            # tiến trình vừa thoát
            continue
    return sorted(h for h in hide if not any(h.startswith(o + "/") for o in hide))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def mark(p):
    """Dấu rẻ của một tệp. ctime không giả được, nên dấu giống nhau là tệp chưa ai đụng tới, khỏi đọc lại nội dung."""
    st = os.stat(p)
    return [st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_ino]


class Slow(ValueError):
    """Tệp chưa đọc xong trong hạn: không có nghĩa là tệp hỏng."""


def in_child(seconds, f, *a):
    """Chạy `f` trong tiến trình con và bỏ nó khi quá giờ: một bảng tính hỏng hay quá lớn không được làm mất cả phần khảo sát."""
    import multiprocessing as mp
    if f in (xlsx_text, cells):                                              # nạp một lần ở tiến trình mẹ, không phải mỗi tệp một lần ở tiến trình con
        import openpyxl  # noqa: F401
    ours, theirs = mp.Pipe(False)

    def work():
        try:
            theirs.send((True, f(*a)))
        except BaseException as ex:
            theirs.send((False, f"{type(ex).__name__} {str(ex)[:150]}"))
    c = mp.get_context("fork").Process(target=work, daemon=True)
    c.start()
    theirs.close()
    try:
        ok, v = ours.recv() if ours.poll(max(0.5, seconds)) else (None, f"not finished after {max(0.5, seconds):.0f}s")
    except EOFError:
        ok, v = False, "the reader process died"
    c.kill()
    c.join()
    if not ok:
        raise (Slow if ok is None else ValueError)(v)
    return v


def clip(s, n):
    s = s.strip()
    return s if len(s) <= n else s[:n] + f"\n... [{len(s) - n} more chars, read the file]"


def pdf_info(p):
    r = sp.run(["pdfinfo", p], capture_output=True, timeout=20).stdout.decode("utf8", "replace")
    n = int((re.search(r"Pages:\s+(\d+)", r) or [0, 0])[1])
    if not n:
        raise ValueError("cannot open this PDF: encrypted or damaged")
    t = sp.run(["pdftotext", "-layout", p, "-"], capture_output=True, timeout=30).stdout.decode("utf8", "replace")
    pages = t.split("\f")[:n]
    empty = [i + 1 for i, x in enumerate(pages) if len(x.strip()) < 15]
    pics = {int(l.split()[0]) for l in sp.run(["pdfimages", "-list", p], capture_output=True, timeout=30).stdout.decode().splitlines()[2:]
            if len(l.split()) > 4 and l.split()[2] == "image" and int(l.split()[3]) > 120 and int(l.split()[4]) > 60}
    return n, re.sub(r"\n{3,}", "\n\n", re.sub(r" {4,}", "   ", t.replace("\f", "\n"))), empty, sorted(pics - set(empty))


def docx_text(p):
    """Chữ của tệp Word. Chữ đã xóa (theo dõi thay đổi), gạch ngang và ẩn được đánh dấu thay vì trộn vào câu; kèm ghi chú, bình luận, đầu và chân trang."""
    bare = lambda x: re.sub(r"<[^>]+>", "", x)

    def run(m):
        k = next((k for k, t in (("struck", "d?strike"), ("hidden", "vanish")) if re.search(rf'<w:{t}(?: w:val="(?!0|false|none|off)[^"]*")?\s*/>', m[0])), "")
        return f"[{k}: {bare(m[0])}]" if k and re.search(r"<w:t[ >]", m[0]) else m[0]
    z, out = zipfile.ZipFile(p), []
    for n in sorted((n for n in z.namelist() if re.fullmatch(r"word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml", n)), key=lambda n: (n != "word/document.xml", n)):
        raw = z.read(n).decode("utf8", "replace")
        x = re.sub(r"<w:tabs>.*?</w:tabs>|<mc:Fallback>.*?</mc:Fallback>|<w:instrText\b.*?</w:instrText>|<w:[rp]PrChange\b.*?</w:[rp]PrChange>", "", raw, flags=re.S)
        x = re.sub(r"<w:noBreakHyphen\b[^>]*?(?:/>|>\s*</w:noBreakHyphen>)", "<w:t>-</w:t>", x).replace("</w:tr>", "\n")      # dấu trừ và gạch nối không ngắt dòng là phần tử riêng
        x = re.sub(r"<w:checkBox>(.*?)</w:checkBox>", lambda m: "<w:t>" + ("[x]" if re.search(r'<w:checked(?: w:val="(?:1|true|on)")?\s*/>', m[1] if "<w:checked" in m[1] else m[1].replace("w:default", "w:checked")) else "[ ]") + "</w:t>", x, flags=re.S)
        x = re.sub(r'<w:(footnote|endnote|comment)(?:Reference)?\b[^>]*?w:id="(\d+)"[^>]*>', r"[\1 \2] ", x)
        x = re.sub(r'<w:sym\b[^>]*?w:char="(\w+)"[^>]*/>', r"<w:t>[symbol \1]</w:t>", x)
        x = re.sub(r"<w:(?:tab|br|cr)\b[^>]*/>", " ", re.sub(r"<w:r[ >].*?</w:r>", run, x, flags=re.S))
        x = re.sub(r"<w:(del|moveFrom)(?: [^>]*)?(?<!/)>(.*?)</w:\1>", lambda m: "[deleted: " + bare(m[2]) + "]", x, flags=re.S)
        t = bare(re.sub(r"</w:tc>", " | ", re.sub(r"</w:p>(?!</w:tc>)", "\n", x)))
        for k in ("deleted", "struck", "hidden"):                            # một cụm hay bị Word chẻ thành nhiều đoạn cùng kiểu
            t = re.sub(rf"(\[{k}: [^\[\]]*)\](?:\[{k}: ([^\[\]]*)\])+", lambda m: m[1] + "".join(re.findall(rf"\[{k}: ([^\[\]]*)\]", m[0])[1:]) + "]", t)
        t = html.unescape(t).strip()
        if n == "word/document.xml":
            out.append(("(automatic paragraph numbers exist but are not shown)\n" if "<w:numPr>" in raw else "") + t)
        elif re.sub(r"\[\w+ \d+\]|\s", "", t):
            out.append(f"--{n[5:-4]}--\n{t}")
    pics = sum(n.startswith("word/media/") for n in z.namelist())
    if pics:
        out.append(f"({pics} pictures inside this Word file are not shown: unzip word/media and view them)")
    return "\n".join(out)


def clip45(s):
    return s if len(s) <= 45 else s[:45] + f"…[+{len(s) - 45}]"


def more(x, n):
    return f" +{len(x) - n} more" if len(x) > n else ""


def grid(ws):
    """Các dòng có dữ liệu: (số dòng, [ô từ cột 1 tới ô cuối có dữ liệu]). Chỉ đi qua ô có trong tệp: một ô trống được tô đậm ở dòng 1048576 không kéo theo hàng triệu ô."""
    rows = collections.defaultdict(dict)
    for (r, c), x in ws._cells.items():
        if x.value is not None:
            rows[r][c] = x
    for r in sorted(rows):
        yield r, [rows[r].get(c) for c in range(1, max(rows[r]) + 1)]


def xlsx_text(p, rows=7):
    import openpyxl
    wb = openpyxl.load_workbook(p)
    out = []
    for ws in wb.worksheets:
        head = f"  sheet '{ws.title}' {ws.dimensions}" + (f" [{ws.sheet_state}]" if ws.sheet_state != "visible" else "")
        if ws.merged_cells.ranges:
            head += f" merged={[str(r) for r in list(ws.merged_cells.ranges)[:8]]}{more(ws.merged_cells.ranges, 8)}"
        hid = [k for k, d in ws.row_dimensions.items() if d.hidden]
        if hid:
            head += f" hidden_rows={hid[:15]}{more(hid, 15)}"
        hid = [f"{d.min}-{d.max}" for d in ws.column_dimensions.values() if d.hidden]
        if hid:
            head += f" hidden_columns(by number)={hid[:15]}"
        real = sorted(ws._cells.items()) if len(ws._cells) < 200_000 else []
        cut = [c.coordinate for _, c in real if c.value is not None and c.has_style and c.font.strike]
        if cut:
            head += f" struck_through={cut[:20]}{f' +{len(cut) - 20}' if len(cut) > 20 else ''}"
        com = [(c.coordinate, c.comment.text if len(c.comment.text) <= 120 else c.comment.text[:120] + "…") for _, c in real if c.comment]
        if com:
            head += f" comments={com[:8]}{more(com, 8)}"
        out.append(head)
        n, last = 0, max((r for (r, _), c in ws._cells.items() if c.value is not None), default=0)
        for i, r in grid(ws):
            v = ["" if c is None else clip45(str(c.value)) for c in r]
            if any(v):
                out.append(f"    {i}: " + " | ".join(v[:24]) + (f" | …[+{len(v) - 24} more columns]" if len(v) > 24 else ""))
                n += 1
                if n >= rows and last > i + 4:
                    out.append(f"    ... to row {last}")
                    break
    return "\n".join(out)


def cells(p):
    """Mọi ô có dữ liệu của bảng tính, mỗi ô một dòng, để so hai bản."""
    import openpyxl
    with open(p, "rb") as f:                                                 # mở qua tệp: bản gốc được cất dưới tên không có đuôi
        wb = openpyxl.load_workbook(f)
    return "\n".join(f"{ws.title}!{c.coordinate} = {c.value}" for ws in wb.worksheets for _, r in grid(ws) for c in r if c is not None) + "\n"


def text_of(p):
    b = open(p, "rb").read(3_000_000)
    for enc in ("utf-8-sig", "utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1258", "latin-1"):
        try:
            return codecs.getincrementaldecoder(enc)().decode(b, len(b) < 3_000_000), enc
        except UnicodeDecodeError:
            continue
    return "", "?"


def show_docs(paths, instr, out, scans, budget, wide=False, seconds=40):
    """Nội dung các tệp đọc được, tệp nêu trong đề trước; ảnh và trang không có lớp chữ gom vào `scans`. `wide`: bản dài cho bước soát cuối."""
    docs, closed, late, end = [], [], [], time.time() + seconds              # closed: tệp nén, nhị phân, rỗng: không đọc, chỉ nêu tên; late: chưa đọc vì hết giờ
    pri = lambda p: (p not in instr and os.path.basename(p) not in instr, not re.search(r"\.(pdf|docx|txt|md)$", p, re.I), os.path.getsize(p))
    for p in sorted(paths, key=pri):
        e, body = os.path.splitext(p)[1].lower(), None
        try:
            if e in IMG:
                scans.append(p)
                continue
            if time.time() > end:
                late.append(p)
                continue
            read = lambda f, *a: in_child(min(20, end - time.time()), f, *a)
            if e == ".pdf":
                n, t, empty, pics = pdf_info(p)
                if empty:
                    scans += [p] if len(empty) == n else [f"{p}#{i}" for i in empty]
                if len(empty) == n:
                    continue
                note = f", pages {pics} also contain pictures (use view)" if pics else ""
                body, cap = f"PDF {n} pages{note}, text:\n{t.strip()}", 12000 if wide else 7000
            elif e == ".docx":
                body, cap = "text:\n" + read(docx_text, p), 9000 if wide else 2500
            elif e in (".xlsx", ".xlsm"):
                body, cap = "workbook:\n" + read(xlsx_text, p, 150 if wide else 7), 9000 if wide else 2600
            elif e in (".gz", ".zip", ".tar", ".tgz", ".sqlite", ".db"):
                closed.append(p)
                continue
            else:
                t, enc = text_of(p)
                if "\0" in t[:2000] or not t.strip():
                    closed.append(p)
                    continue
                lines = t.splitlines()
                small = wide or len(t) < 1500
                body = (f"{len(lines)} lines{'' if enc.startswith('utf-') else ', NOT UTF-8 (shown as ' + enc + ', may be wrong; look at the bytes)'}:\n" + (t if small else "\n".join(x if len(x) <= 200 else x[:200] + f"…[+{len(x) - 200} chars]" for x in lines[:6]) + "\n..."))
                if os.path.getsize(p) > 3_000_000:
                    body = f"(file is {os.path.getsize(p)} bytes; only the first 3 MB was read here) " + body
                cap = 9000 if wide else 1500
        except Exception as ex:
            body, cap = f"(could not read: {type(ex).__name__} {ex})", 200
        if body:
            docs.append((p, clip(body, cap)))
    skipped = []
    for p, b in docs:
        if len(b) + 80 > budget:
            if budget > 900 and (wide or p in instr):
                b = clip(b, budget - 100)
            else:
                skipped.append(p)
                continue
        budget -= len(b) + 60
        out.append(f"--- {p} : {b}")
    skipped += closed
    if late:
        out.append(f"NOT READ, the survey ran out of time ({len(late)}): " + ", ".join(late[:40]) + more(late, 40))
    if skipped:
        out.append("Not shown (open them yourself): " + ", ".join(skipped[:40]) + (f" +{len(skipped) - 40}" if len(skipped) > 40 else ""))


def screen(cfg):
    """Thử chụp màn hình. Dịch vụ còn đang khởi động thì từ chối ngay: thử lại vài lần; lần trả lời chậm thì chờ trọn hạn chứ không lặp."""
    import gui as g
    json.dump(cfg, open("/tmp/.hx/gui.json", "w"))
    for i in range(4):
        t = time.time()
        try:
            g.backend().shot()
            return ""
        except Exception as ex:
            err = str(ex) or type(ex).__name__
            if time.time() - t > 3 or i == 3:
                return err
            time.sleep(1.5)


def windows(display, wait):
    """Có cửa sổ nào đang hiện trên màn hình X11 không; chờ tối đa `wait` giây, vì ứng dụng có thể còn đang mở. Một máy chủ X trống không phải là một nhiệm vụ màn hình."""
    end = time.time() + wait
    while True:
        r = sp.run(["xdotool", "search", "--onlyvisible", "--name", ".+"], capture_output=True, timeout=15, env={**os.environ, "DISPLAY": display or os.environ.get("DISPLAY") or ":99"})
        if r.stdout.strip() or time.time() > end:
            return bool(r.stdout.strip())
        time.sleep(0.7)


def main(instr):
    os.makedirs("/tmp/w", exist_ok=True)
    os.makedirs("/app/output", exist_ok=True)
    files, out, scans, gui, site, cfg = walk(), [], [], "", "", None
    urls = [u.rstrip(".,;:)`'\"") for u in re.findall(r"https?://[A-Za-z0-9_.-]+(?::\d+)?[^\s`)\]*,;\"'<>]*", instr)]
    sess = [p for p in files if re.search(r"session|cookie", os.path.basename(p), re.I) and os.path.getsize(p) < 4000]
    good = [p for p in sess if re.fullmatch(r"[^\s=;]+=[^\r\n]+", open(p, encoding="utf-8", errors="replace").read().strip())]
    good = [p for p in good if os.path.basename(p) == ".session"] or good
    tok = next((p for p in files if re.search(r"gui.*token|token.*gui", os.path.basename(p), re.I)), None)
    if tok:
        for u in urls:
            base = "/".join(u.split("/")[:3])
            err = screen({"kind": "http", "base": base, "token_file": tok})
            if not err:
                gui = "http"
                cfg = {"net": False, "hide": []}
                break
            out.append(f"(screen service {base}: {err})")
    socks = [":" + p.rsplit("X", 1)[1] for p in sorted(glob.glob("/tmp/.X11-unix/X*"))]
    asked = re.search(r"\bDISPLAY\b|\bxdotool\b|\bX11\b|màn hình", unicodedata.normalize("NFC", instr), re.I)
    if not gui and not good and (socks or asked):
        named = re.search(r"DISPLAY\s*=?\s*[\"'`]?(:\d+)", instr)
        disp = named[1] if named else socks[0] if len(socks) == 1 else os.environ.get("DISPLAY", "")
        err = screen({"kind": "x11", "display": disp})
        try:
            there = not err and windows(disp, 12 if asked else 5)
        except Exception as ex:
            there, err = False, err or f"{type(ex).__name__} {str(ex)[:120]}"
        if there or asked and not err:
            gui = "x11"
            try:
                hide = private(instr)
            except Exception as ex:
                hide = []
                out.append(f"(could not look at the program on the screen: {type(ex).__name__})")
            cfg = {"net": False, "hide": hide}                                # kể cả khi đề nêu một địa chỉ: màn hình có thể chính là trình duyệt đang mở địa chỉ đó
            json.dump(cfg, open("/tmp/.hx/cage.json", "w"))
            files = walk()
            out += [f"(this is a screen task: {urls[0]} can be reached only through what the screen shows; the shell has no network)"] if urls else []
            out += [] if there else ["(the X11 display answers but shows no application window yet; the program may still be starting: look again before acting)"]
        elif err and (socks or asked and asked[0].lower() != "màn hình"):
            out.append(f"(X11 display not ready: {err})")
    src = {p: [mark(p), None] for p in files}
    json.dump(src, open("/tmp/.hx/src.json", "w"))
    seen = [p for p in files if os.path.basename(p) not in SKIP and "__pycache__" not in p]
    by, lines = collections.defaultdict(list), []
    for p in seen:
        by[os.path.dirname(p)].append(p)
    odd = [os.path.join(d, f) for d, _, fs in os.walk("/app") for f in fs if not os.path.isfile(os.path.join(d, f))]
    if odd:
        lines.append(f"NOT READABLE AS FILES (broken links, pipes): {', '.join(odd[:10])}{more(odd, 10)}")
    lines.append(f"FILES under /app ({len(seen)}):")
    for d, ps in by.items():
        names = [f"{os.path.basename(p)} ({os.path.getsize(p)}b)" for p in ps]
        lines.append(f"{d}/: " + (", ".join(names) if len(names) <= 45 else ", ".join(names[:30]) + f", ... +{len(names) - 30} more"))
    out[:0], docs = lines, list(seen)
    if not gui and urls:
        import web as w
        site = urls[0]
        w.config(site, open(good[0]).read().strip() if len(good) == 1 else "", curl=len(sess) == 1)
        if sess and len(good) != 1:
            out.append(f"NO SESSION CONFIGURED for the `web` module, choose one with config(base, 'name=value'): {', '.join(sess[:9])}")
        elif len(sess) > 1:
            out.append(f"SEVERAL SESSION FILES: {', '.join(sess[:9])}. The `web` module uses {good[0]}; config(base, 'name=value') switches to another.")
        if len({u.split('/')[2] for u in urls}) > 1:
            out.append(f"The task names several addresses; only {site} is surveyed below. config(base, cookie) switches the `web` module to another one.")
    outs = sorted({x.rstrip(".,;:/") for x in re.findall(r"/app/output/[\w./<>-]*", instr)} - {"/app/output"})
    json.dump(docs, open("/tmp/.hx/docs.json", "w"))
    tell = lambda more: print(json.dumps({"card": "\n".join(out + more), "scans": scans, "gui": gui, "site": site, "outputs": outs, "cage": cfg}, ensure_ascii=False), flush=True)
    tell(["(reading the files took too long; open them yourself)"])          # đọc tệp mà quá giờ thì màn hình và trang web vẫn còn
    end, kept, room = time.time() + 15, 0, 40_000_000
    os.makedirs("/tmp/.hx/orig", exist_ok=True)
    for p in sorted(src, key=lambda p: src[p][0][0]):                        # tệp nhỏ trước; hết giờ thì những tệp còn lại được so bằng dấu rẻ
        n = src[p][0][0]
        if time.time() > end or n > 300_000_000:
            break
        try:
            src[p][1] = sha(p)
            if n < 2_000_000 and kept < 400 and n <= room:
                shutil.copyfile(p, "/tmp/.hx/orig/" + hashlib.md5(os.fsencode(p)).hexdigest())
                kept, room = kept + 1, room - n
        except OSError:
            continue
    json.dump(src, open("/tmp/.hx/src.json.new", "w"))
    os.replace("/tmp/.hx/src.json.new", "/tmp/.hx/src.json")
    show_docs(seen, instr, out, scans, 13000)
    tell([])


def site(step, instr, nums="", blank=""):
    """Khảo sát trang web, mỗi lần gọi một bước: `start` mở trang gốc, `open` mở các mục được chọn, `card` in kết quả. Hai bước đầu trả {"ask": [mục có thể mở tiếp]}.
    `blank`: các mục của danh sách vừa hỏi mà việc chọn bị hỏng, tức là chưa được cân nhắc."""
    at = lambda x: [int(i) - 1 for i in x.split(",") if i.isdigit()]
    import pickle, web as w
    if step == "start":
        t = w.Tour()
    else:
        with open(w.TOUR, "rb") as f:
            t = pickle.load(f)
        t.unsure |= {t.offer[i]["key"] for i in at(blank) if i < len(t.offer)}
    if step == "open":
        t.open(at(nums))
    if step != "card":
        ask = t.choices()
        t.save()
        return print(json.dumps({"ask": ask}, ensure_ascii=False))
    out, scans = [], []
    text, recs = t.card()
    out.append(f"WEB SITE {w._S['base']} (read-only survey{', session cookie already configured in the `web` module' if w._S['cookie'] else ', no session cookie configured'}):\n{text}")
    got, lost = w.fetch_files(recs)
    if got:
        out.append("ATTACHMENTS of these pages, downloaded: " + ", ".join(f"{k} (from {v})" for k, v in list(got.items())[:60]))
        show_docs(list(got), instr, out, scans, 7000, seconds=15)
    if lost:
        out.append(f"ATTACHMENTS NOT DOWNLOADED ({len(lost)}): " + ", ".join(lost[:20]))
    docs = json.load(open("/tmp/.hx/docs.json")) + list(got)
    json.dump(docs, open("/tmp/.hx/docs.json", "w"))
    print(json.dumps({"card": "\n".join(out), "scans": scans, "fold": t.fold}, ensure_ascii=False))


def sources(task, changed=()):
    """Bản dài của các tệp nguồn đọc được bằng mã, dùng làm chứng cứ cho bước soát cuối."""
    out = ["(changed by the worker, shown in their present state: " + ", ".join(changed[:20]) + ")"] if changed else []
    try:
        instr = open(task, encoding="utf-8").read()
        show_docs([p for p in json.load(open("/tmp/.hx/docs.json")) if os.path.exists(p) and not p.lower().endswith(IMG)], instr, out, [], 26000, wide=True, seconds=20)
    except Exception as ex:
        out.append(f"(sources not available: {type(ex).__name__})")
    return "\n".join(out)


def cage():
    """Các kiểu giới hạn đã thật sự áp dụng cho lệnh của model trong nhiệm vụ này, để ghi vào metadata."""
    try:
        return sorted(set(open("/tmp/.hx/cage.log").read().split("\n")) - {""})
    except OSError:
        return []


def check(task=None):
    """Kiểm tra cuối: tệp nguồn còn nguyên, nội dung /app/output, các lệnh ghi web đã gửi."""
    try:
        src = json.load(open("/tmp/.hx/src.json"))
    except (OSError, ValueError):
        src = None
    now, bad = set(walk()), []
    edited = [p for p, (m, h) in (src or {}).items() if p in now and mark(p) != m and (h is None or sha(p) != h)]
    changed = [f"MODIFIED {p}" for p in edited] + [f"DELETED {p}" for p in src or () if p not in now] + [f"ADDED {p}" for p in sorted(now - set(now if src is None else src))]
    files, show, end = [], [], time.time() + 25
    for d, _, fs in os.walk("/app/output"):
        files += [p for p in (os.path.join(d, f) for f in sorted(fs)) if os.path.isfile(p)]
    cap = max(1200, 7000 // max(1, len(files)))
    for p in sorted(files):
        info = f"{p} ({os.path.getsize(p)}b)"
        if p.endswith(".json"):
            try:
                json.load(open(p, encoding="utf-8"))
            except Exception as ex:
                bad.append(f"INVALID JSON {p}: {ex}")
        if p.lower().endswith(".docx"):
            try:
                t = in_child(end - time.time(), docx_text, p)
                info += "\n" + clip(t, cap) if len(files) <= 12 else ""
            except Slow:
                info += "\n(too large to be shown here)"
            except Exception as ex:
                bad.append(f"UNREADABLE {p}: {ex}")
        elif len(files) <= 12 and not p.lower().endswith((".xlsx", ".xlsm", ".pdf", ".zip", ".gz", *IMG)) and "\0" not in (t := text_of(p)[0]):
            info += "\n" + clip(t, cap)
        elif p.endswith((".xlsx", ".xlsm")):
            try:
                info += "\n" + clip(in_child(end - time.time(), xlsx_text, p, 40), cap)
            except Slow:
                info += "\n(too large to be shown here)"
            except Exception as ex:
                bad.append(f"UNREADABLE {p}: {ex}")
        show.append(info)
    if len(show) > 40:
        show = show[:40] + [f"... +{len(show) - 40} files"]
    end = time.time() + 12
    for p in edited[:12]:                                                    # tệp sửa tại chỗ: chỉ ra đúng phần đã đổi
        o = "/tmp/.hx/orig/" + hashlib.md5(os.fsencode(p)).hexdigest()
        try:
            if not os.path.exists(o) or time.time() > end:
                raise ValueError("the original is not at hand" if time.time() <= end else "no time left to compare")
            e, pair = os.path.splitext(p)[1].lower(), []
            for i, f in enumerate((o, p)):
                pair.append(f"/tmp/.hx/diff{i}.txt")
                t = in_child(end - time.time(), cells if e in (".xlsx", ".xlsm") else docx_text, f) if e in (".xlsx", ".xlsm", ".docx") else text_of(f)[0]
                if "\0" in t[:4000]:
                    raise ValueError("a binary file")
                open(pair[i], "w", encoding="utf-8").write(t)
            d = sp.run(["timeout", "8", "diff", "-U0", *pair], capture_output=True).stdout.decode("utf8", "replace").split("\n")
            new, old = ["\n".join(x[:300] for x in d[2:] if x[:1] == s) for s in "+-"]                  # dòng mới trước: bị cắt thì người soát vẫn thấy trạng thái hiện tại
            show.append(f"CHANGES MADE IN {p}:\nlines now:\n{clip(new, 1500)}\nthe same places before:\n{clip(old, 900)}" if new or old else f"CHANGED {p}: the bytes differ, the text read from it does not")
        except Exception as ex:
            show.append(f"CHANGED {p} (what changed cannot be shown: {str(ex)[:120]})")
    writes, behind = [], ""
    if os.path.exists("/tmp/.hx/seen.jsonl"):
        import web as w
        try:
            behind = w.behind()
        except Exception as ex:
            behind = f"(the pages behind the writes cannot be shown: {type(ex).__name__})"
    if os.path.exists("/tmp/.hx/writes.jsonl"):
        import web as w
        lost = []
        for r in w._ledger(lost):
            writes.append(f"{'HTTP ' + str(r['status']) if r['status'] else 'NO ANSWER (may or may not have been applied)'} POST {re.sub(r'^https?://[^/]+', '', r['url'])} {json.dumps(r['data'], ensure_ascii=False)[:420]}")
        if lost:
            writes.append(f"({len(lost)} lines of the write log are damaged; some writes may be missing from this list)")
    if src is None:
        show.append("(which files under /app were changed is unknown: the record of the start state is missing)")
    digest = hashlib.sha256(json.dumps([[(p, sha(p)) for p in sorted(files) + edited + sorted(now - set(now if src is None else src))], changed, writes]).encode()).hexdigest()
    print(json.dumps({"bad": bad, "changed": changed, "files": files, "show": show, "writes": writes, "digest": digest, "cage": cage(), "behind": behind, "sources": sources(task, edited) if task else ""}, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2] if len(sys.argv) > 2 else None)
    elif sys.argv[1] == "site":
        site(sys.argv[2], open("/tmp/.hx/task.md", encoding="utf-8").read(), *sys.argv[3:])
    else:
        main(open(sys.argv[1], encoding="utf-8").read())
