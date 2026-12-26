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


_PASSIVE_HOST = {"echo", "printf", "grep", "egrep", "fgrep", "rg", "cat", "head", "tail", "sed", "awk"}
_PY_BYPASS = (
    ("xdotool", re.compile(r"""["'](?:\S*/)?xdotool["']|\b(?:os\.(?:system|popen|exec\w*)|subprocess\.\w+)\s*\([^)\n]*\bxdotool\b""")),
    ("xwd", re.compile(r"""["'](?:\S*/)?xwd["']|\b(?:os\.(?:system|popen|exec\w*)|subprocess\.\w+)\s*\([^)\n]*\bxwd\b""")),
    ("import -window", re.compile(r"""["'](?:\S*/)?import["']\s*,\s*["']-window["']|\b(?:os\.(?:system|popen|exec\w*)|subprocess\.\w+)\s*\([^)\n]*\bimport\s+-window\b""")),
    ("gui.local:8000", re.compile(r"\bgui\.local:8000\b", re.I)),
)


def gui_bypass(script: str) -> str:
    """Chặn lệnh điều khiển màn hình trực tiếp từ bash khi tool `gui` đang bật (giữ 100% thao tác qua `gui`)."""
    s = re.sub(r"\\\n", " ", script)
    py_bodies: list[str] = []
    sh_bodies: list[str] = []

    def _split_heredoc(m):
        cmd = m["cmd"]
        if re.search(r"\bpython[\d.]*(?:\s+-\w+)*\s*-?\s*$", cmd):
            py_bodies.append(m["body"])
        elif re.search(r"\b(?:ba|da)?sh(?:\s+-\w+)*\s*$", cmd):
            sh_bodies.append(m["body"])
        return cmd + " " + m["rest"]

    s = _HEREDOC.sub(_split_heredoc, s)
    s = re.sub(r"""\bpython[\d.]*\s+-c\s+("(?:[^"\\]|\\.)*"|'[^']*')""", lambda m: py_bodies.append(m[1]) or "python3", s, flags=re.S)
    s = re.sub(r"""\b(?:ba|da)?sh\s+-\w*c\w*\s+("(?:[^"\\]|\\.)*"|'[^']*')""", lambda m: sh_bodies.append(m[1][1:-1]) or "bash", s, flags=re.S)

    hit: set[str] = set()
    for body in py_bodies:
        for label, rx in _PY_BYPASS:
            if rx.search(body):
                hit.add(label)

    for chunk in (s, *sh_bodies):
        chunk = re.sub(r"(?m)(^|[ \t])#.*$", r"\1", chunk)
        for line in chunk.split("\n"):
            for part in re.split(r"&&|\|\||[;|&(){}]|\$\(|`", line):
                stripped = re.sub(rf"^\s*{_PRE}", "", part)
                w = stripped.split()
                if not w:
                    continue
                cmd = w[0].strip("\"'").rsplit("/", 1)[-1]
                if cmd == "xdotool":
                    hit.add("xdotool")
                elif cmd == "xwd":
                    hit.add("xwd")
                elif cmd == "import" and re.search(r"\s-window\b", part):
                    hit.add("import -window")
                if cmd not in _PASSIVE_HOST and re.search(r"\bgui\.local:8000\b", part, re.I):
                    hit.add("gui.local:8000")

    if not hit:
        return ""
    return (f"[not run: calling {', '.join(sorted(hit))} from bash is disabled on screen tasks; nothing in this script was executed. "
            "Use the `gui` tool (0-1000 coordinates) instead, with {\"type\":\"shot\",\"grid\":true} to check coordinates "
            "or {\"type\":\"shot\",\"box\":[x0,y0,x1,y1]} to zoom in.]")
