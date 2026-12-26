"""Chặn sớm lệnh cài thư viện OCR và học máy nặng: mất nhiều phút trong 600 giây, trong khi harness đã có `view` và `read_pages`.

Đây là cách tiết kiệm thời gian của đội, không phải ranh giới bảo mật: chỉ nhìn các lệnh đứng ở vị trí lệnh, không dò chữ trong chuỗi hay trong tệp.
"""
import re

HEAVY = {"easyocr", "pytesseract", "tesseract", "tesseract-ocr", "tesserocr", "ocrmypdf", "paddleocr", "paddlepaddle", "paddlepaddle-gpu", "rapidocr", "rapidocr-onnxruntime", "python-doctr", "surya-ocr", "keras-ocr", "vietocr",
         "torch", "torchvision", "torchaudio", "tensorflow", "tensorflow-cpu", "keras", "transformers", "ultralytics", "detectron2", "jax", "onnxruntime", "onnxruntime-gpu", "sentence-transformers", "docling", "marker-pdf", "unstructured"}
_PRE = r"(?:(?:sudo|exec|nohup|time|command|env|nice|then|do|else|if|!)\s+|timeout\s+(?:-\S+\s+)*\S+\s+|[A-Za-z_]\w*=\S*\s+)*"
_PIP = re.compile(rf"^\W*{_PRE}(?:(?:\S*/)?python[\d.]*\s+-m\s+)?(?:\S*/)?(?:pip[\d.]*|pipx|uv(?:\s+pip)?)\s+(?:-\S+\s+)*(?:install|add|download)\s+(.*)$")
_APT = re.compile(rf"^\W*{_PRE}(?:\S*/)?(?:apt|apt-get|aptitude|conda|mamba)\s+(?:-\S+\s+)*install\s+(.*)$")
_PY = re.compile(r"""["'](?:pip[\d.]*|apt|apt-get)["']\s*,\s*(?:["']-[^"']*["']\s*,\s*)*["']install["']\s*,([^\])]*)""")          # subprocess.run([... "pip", "install", "torch"])


def heavy_install(script: str) -> str:
    """Trả lời nhắn cho model nếu lệnh cài một gói nặng, chuỗi rỗng nếu không. Khi chặn thì cả đoạn lệnh chưa chạy gì."""
    s, found = re.sub(r"\\\n", " ", script), []
    for line in s.split("\n"):
        for part in re.split(r"&&|\|\||[;|&(){}]|\$\(|`", line):
            m = _PIP.match(part) or _APT.match(part)
            if m:
                found += m[1].split()
    for m in _PY.finditer(s):
        found += re.findall(r"""["']([^"']+)["']""", m[1])
    hit = sorted({n for n in (re.split(r"[<>=!~\[;@]", w.strip("\"'"))[0].lower().replace("_", "-") for w in found) if n in HEAVY or n.startswith("tesseract-ocr")})
    if not hit:
        return ""
    return (f"[not run: installing {', '.join(hit)} takes minutes of the 600 seconds, so the harness refuses it; nothing in this script was executed. "
            "To read pictures or scanned pages use the read_pages tool (many pages, returns text) or view (look yourself, crop to enlarge). Run the rest of the script without that installation.]")


_SEE = {"cat", "head", "tail", "ls", "grep", "egrep", "fgrep", "zgrep", "rg", "find", "wc", "sort", "uniq", "cut", "tr", "nl", "tac", "column", "paste", "comm", "join", "awk", "sed", "jq", "echo", "printf", "date", "cd", "pwd", "stat", "file", "du", "md5sum",
        "sha256sum", "diff", "cmp", "pdftotext", "pdfinfo", "pdfimages", "zcat", "true", "test", "[", "[[", "sleep", "tree", "basename", "dirname", "realpath", "which", "for", "done", "fi", "esac", "}", "seq", "set", "export", "identify", "xxd", "od", "strings"}
_PYWRITE = re.compile(r"""open\((?:[^()\n]|\([^()\n]*\))*["'][rb+t]*[wax+]|\bmode\s*=|\bfile\s*=(?!\s*sys\.std)|\.(?:write\w*|save|dump|touch|unlink|rename|replace\w*\(\s*[\w.]*path|mkdir|rmdir|chmod|extract\w*|commit|execute\w*|to_\w+)\s*\((?!\s*["'][^"']*["']\s*,)|\bos\.(?!path|listdir|walk|environ|getcwd|stat|scandir|sep)
                          |\b(?:subprocess|shutil|sqlite3|socket|requests|httpx|aiohttp|urllib|http|web|gui|importlib|playwright|selenium|pyautogui|pexpect)\b|\b(?:exec|eval|compile|__import__)\s*\(""", re.X)
_PYREAD = set("json csv re os sys glob pathlib collections datetime math itertools statistics decimal functools operator string textwrap unicodedata openpyxl docx pandas numpy fitz pdfplumber pypdf PyPDF2 PIL io zipfile xml lxml bs4 html hashlib base64 time calendar bisect heapq difflib typing dataclasses fractions pprint locale struct zoneinfo yaml pptx __future__".split())
_IMPORT = re.compile(r"(?m)(?:^|;)[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import|import[ \t]+([^\n;#]+))")
_HEREDOC = re.compile(r"^(?P<cmd>[^\n]*?)<<-?[ \t]*(['\"]?)(?P<tag>\w+)\2(?P<rest>[^\n]*)\n(?P<body>.*?)^[ \t]*(?P=tag)[ \t]*$", re.S | re.M)
_HTTP = re.compile(r"\bcurl\b[^\n]*(?:\s-\w*[dFXT]\b|\s--(?:data|form|json|request|upload))|\bwget\b[^\n]*--(?:post|method|body)|\b(?:requests|httpx|aiohttp|urllib|http\.client|playwright|selenium|socket)\b|/dev/tcp/")


def reads_only(script: str) -> bool:
    """Đoạn lệnh chắc chắn chỉ đọc. Danh sách cho phép, không phải danh sách cấm: có gì lạ thì trả False.

    Dùng ở hai chỗ mà đoán nhầm "có thể ghi" chỉ tốn thêm một lượt: không chạy tiếp sau một lệnh vừa hỏng, và biết bài đã đổi từ sau lần soát."""
    s, codes = script, []

    def heredoc(m):
        py = re.search(r"\bpython[\d.]*(?:\s+-\w+)*\s*-?\s*$", m["cmd"])
        codes.append(m["body"] if py else "")
        return (m["cmd"][:py.start()] + "echo " if py else m["cmd"]) + m["rest"]
    s = _HEREDOC.sub(heredoc, s)
    s = re.sub(r"""\bpython[\d.]*\s+-c\s+("(?:[^"\\]|\\.)*"|'[^']*')""", lambda m: codes.append(m[1]) or "echo", s, flags=re.S)
    used = {n.split()[0].split(".")[0] for c in codes for m in _IMPORT.finditer(c.strip("\"'")) for n in (m[1] or m[2]).split(",") if n.strip()}
    if any(_PYWRITE.search(c) for c in codes) or used - _PYREAD:           # thư viện lạ có thể là tệp model tự viết để gọi trang
        return False
    bare = re.sub(r"""'[^']*'|"(?:[^"\\`$]|\\.|\$(?!\())*\"""", "''", re.sub(r"\\\n", " ", s))               # chữ trong nháy không phải lệnh
    bare = re.sub(r"(?m)(^|\s)#.*$", "", re.sub(r"\d?>&\d|&?\d?>>?\s*/dev/null", "", bare))
    if re.search(r">|<\(", re.sub(r"\[\[.*?\]\]|\(\(.*?\)\)", "", bare)):
        return False
    for part in re.split(r"&&|\|\||[;|&\n(){]|\$\(|`", bare):
        w = re.sub(rf"^\s*{_PRE}", "", part).split()
        if not w or re.fullmatch(r"[A-Za-z_]\w*=\S*|\d+|\)", w[0]):
            continue
        if w[0].rsplit("/", 1)[-1] not in _SEE:
            return False
        if w[0] == "find" and re.search(r"-(?:delete|exec|ok|fprint|fls)", part) or w[0] == "sed" and re.search(r"\s-\w*i|--in-place", part) or w[0] == "sort" and re.search(r"\s-\w*o|--output", part):
            return False
        if w[0] == "pdftotext" and w[-1] != "-" or w[0] == "pdfimages" and "-list" not in w:
            return False
    return not re.search(r"\b(?:awk|sed)\b[^\n]*(?:system\(|\bw\s+/|print[^\n]*>)", s)


def direct_http(script: str) -> bool:
    """Lệnh gửi được dữ liệu tới trang web mà không qua `web`, nên không có trong sổ lệnh ghi."""
    return bool(_HTTP.search(re.sub(r"\\\n", " ", script)))


_X11_CMDS = {"xdotool", "xwd", "scrot", "xwininfo", "wmctrl", "xprop", "xclip", "xsel"}
_PROC_CMDS = {"ps", "pgrep", "pidof"}
_NET_CMDS = {"curl", "wget", "getent", "nc", "ncat", "netcat", "nmap"}
_PY_NET_MODS = ("urllib", "requests", "httpx", "aiohttp", "socket")
_REDIR_PY = re.compile(r"(?:>|>>|\btee\b(?:\s+-\S+)*)\s*['\"]?[^\s'\";|&]+\.pyw?\b")
_REDIR_SH = re.compile(r"(?:>|>>|\btee\b(?:\s+-\S+)*)\s*['\"]?[^\s'\";|&]+\.(?:sh|bash)\b")
_FIND_PROC_EXCL = re.compile(
    r"""(?:(?:-not|\\?!)\s+-(?:i?path|i?wholename)\s+['"]?/proc(?:/[^\s'"]*)?\*?['"]?"""
    r"""|-(?:i?path|i?wholename)\s+['"]?/proc(?:/[^\s'"]*)?\*?['"]?\s+-prune)(?=\s|$)"""
)
_SHELL_CALL = r"\b(?:os\.(?:system|popen|exec\w*|spawn\w*)|subprocess\.\w+|Popen)\s*\("
_PROC_EXEC_PY = re.compile(
    r"\b(?:subprocess|Popen|os\.(?:system|popen|exec\w*|spawn\w*)|shutil\.which)\b"
    r"|from[ \t]+os[ \t]+import[ \t]+[^\n;#]*\b(?:system|popen|exec\w*|spawn\w*)\b"
    r"|from[ \t]+shutil[ \t]+import[ \t]+[^\n;#]*\bwhich\b"
)


def _mask_quoted_seps(chunk: str) -> str:
    return re.sub(r'\'[^\']*\'|"(?:[^"\\`$]|\\.|\$(?!\())*"', lambda m: re.sub(r"[;|&(){}]", " ", m[0]), chunk)


def _scan_py_body(body: str, allow_net: bool, hit: set[str]) -> None:
    cleaned = re.sub(r"(?m)^[ \t]*#.*$", "", body)
    if re.search(r"\bgui\.local(?::\d+)?\b", cleaned, re.I):
        hit.add("gui.local")
    if re.search(r"""["']/proc(?:/|["'])""", cleaned):
        hit.add("/proc")
    if re.search(rf"""["'](?:\S*/)?import["']\s*,\s*["']-window["']|{_SHELL_CALL}[^)\n]*\bimport\s+-window\b""", cleaned):
        hit.add("import -window")

    tools = _X11_CMDS | _PROC_CMDS | (set() if allow_net else _NET_CMDS)
    shell_rx = re.compile(rf"""{_SHELL_CALL}[^)\n]*\b({"|".join(sorted(tools))})\b""")
    argv_tools = _X11_CMDS | ((_PROC_CMDS | (set() if allow_net else _NET_CMDS)) if _PROC_EXEC_PY.search(cleaned) else set())
    # Bắt lệnh trong list/tuple/call (vd ["xdotool", ...], subprocess.run(["ps", "aux"])) mà không bắt dữ liệu thường như row.get('ps') hay ['nc', 'ps']
    argv_rx = re.compile(rf"""(?:(?<![\w\]\)])\[|\(|(?:^|[,=])\s*)["'](?:\S*/)?({"|".join(sorted(argv_tools))})["'](?!\s*:)""", re.M)
    for rx in (argv_rx, shell_rx):
        for m in rx.finditer(cleaned):
            hit.add(m[1])

    if not allow_net:
        if re.search(r"""["']/etc/hosts["']""", cleaned):
            hit.add("/etc/hosts")
        for m in _IMPORT.finditer(cleaned):
            if m[1]:
                root = m[1].split(".")[0]
                if root in _PY_NET_MODS:
                    hit.add(root)
                elif m[1] == "http" or m[1].startswith("http.client"):
                    if m[1].startswith("http.client"):
                        hit.add("http.client")
                    else:
                        line_tail = cleaned[m.end():cleaned.find("\n", m.end()) if "\n" in cleaned[m.end():] else len(cleaned)]
                        if re.search(r"\bclient\b", line_tail):
                            hit.add("http.client")
            elif m[2]:
                for raw in m[2].split(","):
                    mod = raw.strip().split()[0] if raw.strip() else ""
                    if mod.startswith("http.client"):
                        hit.add("http.client")
                    elif mod.split(".")[0] in _PY_NET_MODS:
                        hit.add(mod.split(".")[0])
        for m in re.finditer(r"""(?:__import__|import_module)\s*\(\s*["'](urllib|requests|httpx|aiohttp|socket|http\.client)\b""", cleaned):
            hit.add(m[1])
        for m in re.finditer(r"\b(urllib|requests|httpx|aiohttp|socket)\s*\.\s*[A-Za-z_]\w*\s*\(", cleaned):
            hit.add(m[1])
        if re.search(r"\bhttp\.client\b", cleaned):
            hit.add("http.client")


def gui_bypass(script: str, allow_net: bool = False) -> str:
    """Chặn lệnh điều khiển màn hình trực tiếp, soi tiến trình và (khi `not allow_net`) gọi mạng trực tiếp từ bash trên task GUI."""
    s = re.sub(r"\\\n", " ", script)
    py_bodies: list[str] = []
    sh_bodies: list[str] = []

    def _split_heredoc(m):
        cmd, rest, body = m["cmd"], m["rest"], m["body"]
        head = f"{cmd} {rest}"
        first = body.lstrip().splitlines()[0] if body.strip() else ""
        if (re.search(r"\bpython[\d.]*(?:\s+-\w+)*\s*-?\s*$", cmd)
                or _REDIR_PY.search(head)
                or (first.startswith("#!") and "python" in first)):
            py_bodies.append(body)
        elif (re.search(r"\b(?:ba|da)?sh(?:\s+-\w+)*\s*$", cmd)
              or _REDIR_SH.search(head)
              or (first.startswith("#!") and re.search(r"\b(?:ba|da)?sh\b", first))):
            sh_bodies.append(body)
        return head

    s = _HEREDOC.sub(_split_heredoc, s)
    s = re.sub(r"""\bpython[\d.]*\s+-c\s+("(?:[^"\\]|\\.)*"|'[^']*')""", lambda m: py_bodies.append(m[1][1:-1]) or "python3", s, flags=re.S)
    s = re.sub(r"""\b(?:ba|da)?sh\s+-\w*c\w*\s+("(?:[^"\\]|\\.)*"|'[^']*')""", lambda m: sh_bodies.append(m[1][1:-1]) or "bash", s, flags=re.S)

    for line in s.split("\n"):
        if _REDIR_PY.search(line):
            for q in re.findall(r'\'(?:[^\'\\]|\\.)*\'|"(?:[^"\\]|\\.)*"', line):
                py_bodies.append(q[1:-1])
        elif _REDIR_SH.search(line):
            for q in re.findall(r'\'(?:[^\'\\]|\\.)*\'|"(?:[^"\\]|\\.)*"', line):
                sh_bodies.append(q[1:-1])

    hit: set[str] = set()
    for body in py_bodies:
        _scan_py_body(body, allow_net, hit)

    for chunk in (s, *sh_bodies):
        chunk = re.sub(r"(?m)(^|[ \t])#.*$", r"\1", chunk)
        masked = _mask_quoted_seps(chunk)
        for line in masked.split("\n"):
            for part in re.split(r"&&|\|\||[;|&(){}]|\$\(|`", line):
                stripped = re.sub(rf"^\s*{_PRE}", "", part)
                w = stripped.split()
                if not w:
                    continue
                cmd = w[0].strip("\"'").rsplit("/", 1)[-1]
                if cmd in _X11_CMDS or cmd in _PROC_CMDS:
                    hit.add(cmd)
                elif cmd == "import" and re.search(r"\s-window\b", part):
                    hit.add("import -window")
                if not allow_net and cmd in _NET_CMDS:
                    hit.add(cmd)
                proc_part = _FIND_PROC_EXCL.sub(" ", part) if cmd == "find" else part
                if cmd not in {"echo", "printf"} and re.search(r"(?:^|[\s'\"=<>:(])/proc(?:/|\b)", proc_part):
                    hit.add("/proc")
                if not allow_net and cmd not in {"echo", "printf"} and re.search(r"(?:^|[\s'\"=<>:(])/etc/hosts\b", part):
                    hit.add("/etc/hosts")
                if not allow_net and re.search(r"/dev/(?:tcp|udp)/", part):
                    hit.add("/dev/tcp")
                if cmd not in {"echo", "printf", "grep", "egrep", "fgrep", "rg"} and re.search(r"\bgui\.local(?::\d+)?\b", part, re.I):
                    hit.add("gui.local")

    if not hit:
        return ""
    return (f"[not run: calling {', '.join(sorted(hit))} from bash is disabled on screen tasks; nothing in this script was executed. "
            "Use the `gui` tool (0-1000 coordinates) instead, with {\"type\":\"shot\",\"grid\":true} to check coordinates "
            "or {\"type\":\"shot\",\"box\":[x0,y0,x1,y1]} to zoom in.]")
