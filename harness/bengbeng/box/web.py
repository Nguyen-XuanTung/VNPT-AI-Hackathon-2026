"""HTTP client that behaves like a browser, for admin sites (server-rendered HTML or JSON-backed single-page apps).

from web import *
p = get("/path?x=1")      p.text (compact text with links, tables, forms)  p.tables  p.forms  p.links  p.json  p.html
rows = crawl("/path")     rows of a paginated list as dicts (HTML table, or JSON {items, next...}); "_href" = row link; the rest of the page goes to stderr
recs = details(rows)      opens every row's page: each row dict plus "text", "fields", "tables", "files" (JSON API: details(rows, "/api/x/{id}"))
submit(p.forms[0], {"field": "value"}, button="Lưu")   sends every current field value plus your changes; dry=True sends nothing and returns the request
post_json("/api/x", {...})     download("/files/a.pdf", "/tmp/w/a.pdf")
"""
import concurrent.futures as cf, hashlib, html.parser, http.client, json, os, pickle, re, sys, time, urllib.error, urllib.parse, urllib.request

STATE = "/tmp/.hx/web.json"
LEDGER = "/tmp/.hx/writes.jsonl"
SEEN = "/tmp/.hx/seen.jsonl"           # chữ của các trang đã mở, để người soát có chứng cứ gốc của từng bản ghi thay cho lời kể
VOID = {"input", "br", "img", "meta", "link", "hr", "col", "source", "wbr", "frame", "area"}
BLOCK = {"p", "div", "h1", "h2", "h3", "h4", "tr", "table", "form", "section", "main", "header", "footer", "nav", "aside", "ul", "ol", "li",
         "pre", "blockquote", "dl", "dt", "fieldset", "article", "label", "option", "thead", "tbody"}
try:
    _S = json.load(open(STATE))
except Exception:
    _S = {"base": "", "cookie": ""}


def config(base, cookie="", curl=False):
    _S.update(base=base, cookie=cookie)
    os.makedirs("/tmp/w", exist_ok=True)
    json.dump(_S, open(STATE, "w"))
    rc, jar = os.path.dirname(STATE) + "/.curlrc", os.path.dirname(STATE) + "/cookies.txt"
    if cookie and (curl or os.path.exists(rc)):                               # curl dùng sẵn phiên này, chỉ khi có đúng một tệp phiên; hũ cookie chỉ gửi cho đúng máy chủ này và nhường cho -b của model
        host = urllib.parse.urlsplit(base).hostname or ""
        with open(jar, "w") as f:
            f.write("# Netscape HTTP Cookie File\n" + "".join(f"{host}\tFALSE\t/\tFALSE\t0\t{k.strip()}\t{v.strip()}\n" for k, _, v in (x.partition("=") for x in cookie.split(";")) if k.strip()))
        open(rc, "w").write(f'cookie = "{jar}"\n')


def _join(base, u):
    """Như urljoin; địa chỉ hỏng ("http://[tai-lieu]") thành một địa chỉ không mở được thay vì làm sập cả trang."""
    try:
        v = urllib.parse.urljoin(base, u)
        urllib.parse.urlsplit(v).port
        return v
    except ValueError:
        return "invalid:" + re.sub(r"[^\w/.-]", "_", str(u))[:200]


sys.setrecursionlimit(20_000)                                                 # trang lồng rất sâu vẫn hiện được


class Node:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag, self.attrs, self.kids, self.parent = tag, {k: (v if v is not None else "") for k, v in attrs}, [], parent

    def walk(self):
        yield self
        for k in self.kids:
            if isinstance(k, Node):
                yield from k.walk()

    def find(self, *tags):
        return [n for n in self.walk() if n.tag in tags and n is not self]


class _P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("root")

    def handle_starttag(self, tag, attrs):
        if tag in ("tr", "td", "th", "li", "option", "dt", "dd"):           # thẻ có thể không đóng
            stop = {"tr": ("table", "tbody", "thead"), "td": ("tr",), "th": ("tr",), "li": ("ul", "ol"), "option": ("select",), "dt": ("dl",), "dd": ("dl",)}[tag]
            n = self.cur
            while n.parent and n.tag not in stop and n.tag not in ("table", "form", "div"):
                if n.tag == tag or (tag in ("td", "th") and n.tag in ("td", "th")) or (tag in ("dt", "dd") and n.tag in ("dt", "dd")):
                    self.cur = n.parent
                    break
                n = n.parent
        if tag in BLOCK and tag not in ("label", "option"):                 # <p> không đóng: thẻ khối tiếp theo kết thúc nó
            n = self.cur
            while n.parent and n.tag in ("a", "b", "i", "u", "em", "span", "font", "small", "strong"):
                n = n.parent
            if n.tag == "p" and n.parent:
                self.cur = n.parent
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.kids.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n and n.tag != tag:
            n = n.parent
        if n and n.parent:
            self.cur = n.parent

    def handle_data(self, d):
        self.cur.kids.append(d)


def _value(n):
    if n.tag == "select":
        o = n.find("option")
        s = [x for x in o if "selected" in x.attrs] or ([] if "multiple" in n.attrs else o[:1])
        return s[0].attrs.get("value", _plain(s[0])) if s else ""
    if n.tag == "textarea":
        return "".join(k for k in n.kids if isinstance(k, str)).removeprefix("\n")
    return n.attrs.get("value", "on" if n.attrs.get("type") in ("checkbox", "radio") else "")


def _name(n):
    """Nhãn của link hay nút không có chữ: title, aria-label, hoặc tên lớp của biểu tượng."""
    for x in n.walk():
        for k in ("title", "aria-label", "data-original-title", "alt"):
            if x.attrs.get(k, "").strip():
                return x.attrs[k].strip()
    return next((f"icon {x.attrs['class'].strip()[:40]}" for x in n.walk() if x is not n and x.tag in ("i", "span", "svg") and x.attrs.get("class", "").strip()), "")


def _render(n, show_links=True):
    if isinstance(n, str):
        return re.sub(r"\s+", " ", n)
    t = n.tag
    if t in ("script", "style", "title", "head", "noscript", "svg"):
        return ""
    if t == "br":
        return "\n"
    if t == "input":
        ty = n.attrs.get("type", "text")
        if ty == "hidden":
            return ""
        if ty in ("submit", "button"):
            return f"<{n.attrs.get('value', 'Submit')}>"
        if ty in ("checkbox", "radio"):
            return f"({'x' if 'checked' in n.attrs else ' '}){{{n.attrs.get('name', '')}={_value(n)}}}"
        return f"{{{n.attrs.get('name', '')}={_value(n)}}}"
    if t == "select":
        ops = [(o.attrs.get("value", _plain(o)), _plain(o)) for o in n.find("option")]
        lab = "/".join(v if v == l else f"{v}:{l}" for v, l in ops[:25]) + (f"/ +{len(ops) - 25} more, all in p.forms[i].options" if len(ops) > 25 else "")
        return f"{{{n.attrs.get('name', '')}={_value(n)} of {lab}}}"
    if t == "textarea":
        return f"{{{n.attrs.get('name', '')}={_value(n)}}}"
    if t == "pre":
        return "\n" + "".join(k if isinstance(k, str) else _render(k) for k in n.kids) + "\n"
    if t == "img":
        return f"[img {n.attrs.get('alt', '')}]({n.attrs.get('src', '')[:120]})"
    if t in ("frame", "iframe") and n.attrs.get("src") and show_links:       # trang kiểu cũ đặt cả nội dung trong khung
        return f"\n[frame {n.attrs.get('name', '')}]({n.attrs['src']})\n"
    body = "".join(_render(k, show_links) for k in n.kids)
    if t == "a":
        h = n.attrs.get("href", "")
        body = body if body.strip() else _name(n)
        return f"[{body.strip()}]({h})" if show_links and h and not h.startswith("javascript") else body
    if t == "button":
        return f"<{body.strip() or _name(n)}>"
    if t in ("td", "th"):
        return body.strip().replace("\n", " ")
    if t == "tr":
        return "\n" + " | ".join(_render(k, show_links) for k in n.kids if isinstance(k, Node)) + "\n"
    if t == "dt":
        return "\n" + body.strip() + ": "
    if t == "dd":
        return body.strip() + "\n"
    if t in BLOCK:
        return "\n" + body + "\n"
    if t in ("span", "b", "strong", "em", "i", "small") and body and not body.endswith(" "):
        return body + ("" if t in ("b", "strong", "em", "i") else " ")
    return body


def _tidy(s):
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r" ?\n[ \n]*", "\n", s)
    return s.strip()


def _plain(n):
    s = "".join(_render(k, False) for k in n.kids) if n.tag in ("td", "th", "tr") else _render(n, False)
    return _tidy(s.replace("\n", " "))


def _cell(n):
    f = [x for x in n.find("input", "select", "textarea") if x.attrs.get("type") not in ("hidden", "submit", "button")]
    if f and not _tidy("".join(k for x in n.walk() for k in x.kids if isinstance(k, str) and x.tag not in ("option", "button", "textarea"))):
        return " ".join(_value(x) for x in f)
    return _plain(n)


class Form:
    def __init__(self, n, url, outside=()):
        self.method = n.attrs.get("method", "get").lower()
        self.action = _join(url, n.attrs.get("action") or url)
        self.enctype = n.attrs.get("enctype", "")
        self.fields, self.options, self.buttons, self.uploads, self.targets = {}, {}, [], [], {}
        self.hidden = {}                                                     # giá trị ẩn đi cùng tên với ô tích (hidden active=0 cạnh checkbox active=1): luôn được gửi
        mine, off = n.attrs.get("id"), {id(x) for g in n.find("fieldset") if "disabled" in g.attrs for x in g.walk()}
        for x in [*(x for x in n.find("input", "select", "textarea", "button") if x.attrs.get("form", mine) == mine and id(x) not in off), *outside]:
            name, ty = x.attrs.get("name"), x.attrs.get("type", "submit" if x.tag == "button" else "text")
            if x.tag == "button" or ty in ("submit", "image"):
                if ty not in ("reset", "button"):
                    if x.attrs.get("formaction") or x.attrs.get("formmethod"):       # nút có địa chỉ gửi riêng
                        self.targets[len(self.buttons)] = (_join(url, x.attrs.get("formaction") or self.action), x.attrs.get("formmethod", self.method).lower())
                    self.buttons.append((name, x.attrs.get("value", ""), _tidy("".join(_render(k, False) for k in x.kids)) if x.tag == "button" else x.attrs.get("value", "")))
                continue
            if not name or "disabled" in x.attrs:
                continue
            if ty == "file":
                self.uploads.append(name)
            if x.tag == "select":
                self.options[name] = [(o.attrs.get("value", _plain(o)), _plain(o)) for o in x.find("option")]
                if "multiple" in x.attrs:                                    # giữ mọi lựa chọn đang có, như trình duyệt; không chọn gì thì không gửi trường này
                    for o in x.find("option"):
                        if "selected" in o.attrs:
                            self._add(name, o.attrs.get("value", _plain(o)))
                    continue
            if ty in ("checkbox", "radio"):
                self.options.setdefault(name, []).append((_value(x), ""))
                if "checked" in x.attrs:
                    self._add(name, _value(x))
                continue
            if ty == "hidden":
                self.hidden.setdefault(name, []).append(_value(x))
            self._add(name, _value(x))

    def _add(self, k, v):
        if k in self.fields:
            old = self.fields[k]
            self.fields[k] = (old if isinstance(old, list) else [old]) + [v]
        else:
            self.fields[k] = v

    def __repr__(self):
        f = {k: v for k, v in list(self.fields.items())[:30]}
        more = f" ... +{len(self.fields) - 30} fields" if len(self.fields) > 30 else ""
        o = {k: [v if v == l or not l else f"{v}:{l}" for v, l in x[:12]] + ([f"+{len(x) - 12} more"] if len(x) > 12 else []) for k, x in list(self.options.items())[:6]}
        up = f" file_fields={self.uploads}" if self.uploads else ""
        return f"Form({self.method.upper()} {self.action} fields={f}{more}{up} options={o} buttons={[b[2] or b[1] for b in self.buttons]})"


class Page:
    def __init__(self, status, url, ctype, body, reason=""):
        self.status, self.url, self.ctype, self.body, self.reason = status, url, ctype, body, reason
        self.json, self.root, self.paging, self.fname = None, Node("root"), "", ""          # paging: header phân trang của máy chủ; fname: tên tệp máy chủ đặt
        self.html = body.decode("utf-8-sig", "replace") if not re.search(r"pdf|image|octet|zip", ctype) else ""
        if "json" in ctype:
            try:
                self.json = json.loads(self.html or "null")
            except ValueError:                                               # trang lỗi HTML mang nhãn JSON: giữ nguyên văn trong text
                pass
        elif "html" in ctype:
            p = _P()
            p.feed(self.html)
            self.root = p.root

    def __reduce__(self):
        return Page, (self.status, self.url, self.ctype, self.body, self.reason)

    @property
    def text(self):
        if self.json is not None:
            return json.dumps(self.json, ensure_ascii=False)
        return (_tidy(_render(self.root)) + (f"\n[this page forwards to]({self.forward})" if self.forward else "")) if self.root.kids else (self.html or f"<{self.ctype} {len(self.body)} bytes>")

    @property
    def main(self):
        """Text without the navigation bar."""
        if self.json is not None or not self.root.kids:
            return self.text
        nav = {id(n) for n in self.root.find("nav", "aside")}
        def strip(n):
            m = Node(n.tag, n.attrs.items())
            m.kids = [k if isinstance(k, str) else strip(k) for k in n.kids if isinstance(k, str) or id(k) not in nav]
            return m
        return _tidy(_render(strip(self.root)))

    @property
    def files(self):
        """Links to attachments and embedded pictures."""
        if self.json is not None:
            v = re.findall(r'"((?:https?://|/)[^"\s]+)"', self.html)
        else:
            v = [a.attrs.get("href", "") for a in self.root.find("a")] + [a.attrs.get("src", "") for a in self.root.find("img", "iframe", "embed")]
        return list(dict.fromkeys(x for x in v if FILE.search(x) and not x.startswith("data:") and (not _acts(x) or re.search(r"=(download|view|get|xem|tai)\b", x, re.I))))

    @property
    def title(self):
        t = self.root.find("title")
        return _tidy("".join(k for k in t[0].kids if isinstance(k, str))) if t else ""

    @property
    def forward(self):
        """Địa chỉ mà trình duyệt tự chuyển tới ngay (meta refresh), "" nếu không có. Hẹn giờ dài là hết phiên làm việc, không phải chuyển trang."""
        for a in self.root.find("meta"):
            if a.attrs.get("http-equiv", "").lower() == "refresh" and (m := re.search(r"url\s*=\s*['\"]?([^'\"]+)", a.attrs.get("content", ""), re.I)) and float((re.match(r"\s*(\d+)", a.attrs.get("content", "")) or [0, 0])[1]) <= 5:
                return _join(self.url, m[1].strip())
        return ""

    @property
    def links(self):
        return [(_plain(a) or _name(a), a.attrs["href"]) for a in self.root.find("a") if a.attrs.get("href")] + [(f"frame {a.attrs.get('name', '')}".strip(), a.attrs["src"]) for a in self.root.find("frame", "iframe") if a.attrs.get("src")]

    @property
    def forms(self):
        all_ = self.root.find("form")
        inside = {id(x) for f in all_ for x in f.walk()}
        far = [x for x in self.root.find("input", "select", "textarea", "button") if x.attrs.get("form")]          # ô và nút đặt ngoài <form> nhưng thuộc về nó
        return [Form(f, self.url, [x for x in far if f.attrs.get("id") == x.attrs["form"] and not (id(x) in inside and any(x is y for y in f.walk()))]) for f in all_]

    @property
    def tables(self):
        """List of tables, each a list of row dicts keyed by header text; "_href" is the first link of the row."""
        out = []
        for t in self.root.find("table"):
            rows = [r for r in t.find("tr") if [c for c in r.kids if isinstance(c, Node) and c.tag in ("td", "th")]]
            if not rows:
                continue
            cells = [[c for c in r.kids if isinstance(c, Node) and c.tag in ("td", "th")] for r in rows]
            if all(c.tag == "th" for c in cells[0]):
                head, data = [_plain(c) for c in cells[0]], list(zip(rows, cells))[1:]
            else:
                head, data = [], list(zip(rows, cells))
            res = []
            for r, cs in data:
                d = {}
                for i, c in enumerate(cs):
                    k = head[i] if i < len(head) and head[i] else f"c{i}"
                    d[k if k not in d else f"{k}_{i}"] = _cell(c)
                a = [x.attrs["href"] for x in r.find("a") if x.attrs.get("href")]
                if a:
                    d["_href"] = next((h for h in a if not _acts(h)), a[0])
                res.append(d)
            out.append(res)
        return out


_VERB = "approve|reject|delete|remove|destroy|cancel|confirm|send|unlock|close|duyet|tu-choi|xoa|huy|mo-khoa|gui|xac-nhan|dong"
ACTION = re.compile(rf"/(?:{_VERB}|lock|khoa|phe-duyet)/?(?:[?#]|$)|/(?:{_VERB})/[\w-]*\d[\w-]*/?(?:[?#]|$)|[?&](?:action|do|thao_tac|hanh_dong)=", re.I)       # link làm thay đổi dữ liệu: /don/5/duyet, /don/duyet/5
AWAY = re.compile(r"logout|log-out|sign-?out|dang-?xuat|[/?&=]thoat(?:$|[/?&#.])", re.I)
FILE = re.compile(r"\.(pdf|docx?|xlsx?|csv|txt|png|jpe?g|webp|gif|tiff?|zip|xml|eml)(\?|$)|/(files?|attachments?|tep|dinh-kem|download|tai-ve)/[^/]+|/(download|tai-ve|tai-tep)\?", re.I)


def _keep(headers):
    """Giữ cookie máy chủ vừa đặt, để các lệnh sau đi cùng phiên như trình duyệt."""
    new = dict(x.split(";")[0].strip().split("=", 1) for x in headers.get_all("Set-Cookie") or [] if "=" in x.split(";")[0])
    if new:
        old = dict(x.strip().split("=", 1) for x in _S["cookie"].split(";") if "=" in x)
        if any(old.get(k) != v for k, v in new.items()):
            config(_S["base"], "; ".join(f"{k}={v}" for k, v in (old | new).items()))


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _keep(headers)
        a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if _cap[0] and (b.netloc != a.netloc or _acts(newurl) or AWAY.search(newurl)):
            raise RuntimeError(f"it redirects to {newurl[:120]}, which the survey does not open")
        if req.get_method() != "GET" and code in (307, 308):                 # máy chủ bảo gửi lại nguyên lệnh ghi ở địa chỉ khác: chỉ theo trong cùng máy chủ
            if (a.scheme, a.netloc) != (b.scheme, b.netloc):
                raise urllib.error.HTTPError(req.full_url, code, f"write NOT delivered: the server redirects it to another host ({newurl}); not followed", headers, fp)
            h = {k: v for k, v in req.header_items() if k.lower() not in ("host", "content-length", "cookie")}
            r = urllib.request.Request(newurl, data=req.data, method=req.get_method(), headers=h, origin_req_host=req.origin_req_host, unverifiable=True)
        else:
            r = super().redirect_request(req, fp, code, msg, headers, newurl)
            if r is not None:
                r.remove_header("Cookie")
        if r is not None and _S["cookie"] and b.netloc == urllib.parse.urlsplit(_S["base"]).netloc:
            r.add_header("Cookie", _S["cookie"])
        return r


_opener = urllib.request.build_opener(_Redirect)


_cap = [None]          # chỉ khi khảo sát: (giây tối đa cho mỗi trang, thời điểm phải dừng cả lượt)


def _read(r):
    """Đọc có trần: trang nhỏ giọt mãi không xong thì bỏ, trang đứt giữa chừng không được coi là đã đọc."""
    b, t = b"", time.time()
    while c := r.read1(65536):
        b += c
        if time.time() - t > _cap[0][0]:
            raise TimeoutError(f"still sending after {_cap[0][0]}s")
    if len(b) < int(r.headers.get("content-length") or 0):
        raise TimeoutError("cut before the end")
    return b


def _remember(p):
    try:
        if p.status == 200 and (p.json is not None or p.root.kids) and (not os.path.exists(SEEN) or os.path.getsize(SEEN) < 12_000_000):
            with open(SEEN, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": time.time(), "url": re.sub(r"^https?://[^/]+", "", p.url), "text": p.main[:4000]}, ensure_ascii=False) + "\n")
    except Exception:                                                        # ghi chứng cứ hỏng thì bỏ qua, không được làm hỏng việc mở trang
        pass


def _open(req, timeout=30):
    for i in range(3):
        if _cap[0]:
            timeout = min(_cap[0][0], _cap[0][1] - time.time())
            if timeout < 0.5:
                raise TimeoutError("survey time is up")
        try:
            r = _opener.open(req, timeout=timeout)
            _keep(r.headers)
            p = Page(r.status, r.url, r.headers.get("content-type", ""), _read(r) if _cap[0] else r.read())
            p.fname = r.headers.get_filename() or ""
            if req.get_method() == "GET":
                _remember(p)
            p.paging = "; ".join(f"{k}: {v}" for k, v in r.headers.items() if re.match(r"(link|content-range|x-.*(total|page|count|next).*)$", k, re.I))[:400]
            return p
        except urllib.error.HTTPError as e:
            return Page(e.code, e.url, e.headers.get("content-type", ""), e.read(), str(e.reason or ""))
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError):
            if req.get_method() != "GET" or i == 2 or _cap[0]:            # không tự gửi lại lệnh ghi
                raise
            time.sleep(0.5)


def _url(path):
    u = _join(_S["base"], path)
    p = urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe="/%:@+,;=~!$&'()*"),
                                    urllib.parse.quote(p.query, safe="=&%+/:,;@!$'()*?[]~"), ""))


def _headers(url, extra=()):
    h = {"User-Agent": "Mozilla/5.0"}
    if _S["cookie"] and urllib.parse.urlsplit(url).netloc == urllib.parse.urlsplit(_S["base"]).netloc:      # không gửi phiên sang máy khác
        h["Cookie"] = _S["cookie"]
    return h | dict(extra)


CLOSED = "/tmp/.hx/closed.json"      # địa chỉ mà bước khảo sát đã cân nhắc và để đóng: {địa chỉ: tên}


def _shut(urls, how):
    """Nói ra trước khi gửi: với các địa chỉ này, mở đã có thể là làm. Model đọc xong vẫn mở được bằng sure=True."""
    try:
        closed = json.load(open(CLOSED, encoding="utf-8")) if _cap[0] is None else {}
    except (OSError, ValueError):
        return
    bare = lambda u: urllib.parse.urldefrag(_url(u))[0].rstrip("/")
    if hit := [u for u in urls if bare(u) in closed]:
        raise RuntimeError(f"NOT SENT: {hit[0]}{f' and {len(hit) - 1} more' if len(hit) > 1 else ''}. The survey left it closed because it may be an operation and not a page to read: {closed[bare(hit[0])][:150]}. "
                           f"Opening such an address can itself carry the operation out; there is no way to look first. If the task asks for that operation, or needs something that only this page can show, call {how}, sure=True). Otherwise leave it closed.")


def get(path, params=None, sure=False):
    if params:
        path += ("&" if "?" in path else "?") + urllib.parse.urlencode(params)
    u = _url(path)
    if not sure:
        _shut([u], "get(path")
    return _open(urllib.request.Request(u, headers=_headers(u)))


def download(path, dest):
    p = get(path)
    if p.status != 200:
        raise RuntimeError(f"HTTP {p.status} for {path}")
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    open(dest, "wb").write(p.body)
    return dest


def _ledger(lost=None):
    """Các lệnh ghi đã gửi. Mỗi lệnh có dòng "đã gửi" và dòng kết quả, dòng sau thắng. Dòng cụt (tiến trình bị giết khi đang ghi) được đếm vào `lost`."""
    try:
        lines = open(LEDGER, encoding="utf-8", errors="replace").read().split("\n")
    except FileNotFoundError:
        return []
    rows = {}
    for i, x in enumerate(lines):
        if x.strip():
            try:
                w = json.loads(x)
                rows[w.get("id", i)] = {**rows.get(w.get("id", i), {}), **w}
            except (ValueError, AttributeError):
                if lost is not None:
                    lost.append(x)
    return [w for w in rows.values() if not w.get("void")]


_said, _hush = [None], [False]


def _log(url, shown, status, msg, **kw):
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write("\n" + json.dumps({"url": url, "data": shown, "status": status, "msg": msg, **({"ts": time.time()} if status is None else {}), **kw}, ensure_ascii=False) + "\n")


def _sig(url, content):
    """Dấu của toàn bộ nội dung một lệnh ghi, bỏ các mã chống giả mạo mà máy chủ đổi mỗi lần hiện trang."""
    if isinstance(content, list):
        content = sorted((k, v) for k, v in content if not re.search(r"csrf|xsrf|_token$|authenticity|nonce|verificationtoken|__viewstate|__eventvalidation", k, re.I))
    return hashlib.sha1(json.dumps([url, content], sort_keys=True, ensure_ascii=False).encode("utf-8", "replace")).hexdigest()


def _write(url, data, ctype, shown, again, sig):
    """Gửi một lệnh ghi đúng một lần. HTTP 200 chưa chứng tỏ dữ liệu đã đổi, nên câu trả lời của trang được in ra (stderr, để không lẫn vào tệp kết quả)."""
    old = [] if again else [w for w in _ledger() if w.get("sig") == sig and (w["status"] is None or w["status"] < 300 or w["status"] >= 500)]
    if old and (old[-1]["status"] or 500) >= 500:
        raise RuntimeError(f"This exact write was sent before but {'its answer was lost' if old[-1]['status'] is None else 'the server answered HTTP ' + str(old[-1]['status'])}, so it may have been applied. Read the current state; pass again=True only if the change is not there.")
    if old:
        raise RuntimeError("This exact write was already accepted once. Read the current state first; pass again=True only if a second identical write is intended."
                           + (f" The answer then was: {old[-1]['msg'][:200]}" if old[-1].get("msg") else ""))
    key = os.urandom(6).hex()
    _log(url, shown, None, "sent, no answer recorded", id=key, sig=sig)          # ghi trước khi gửi: tiến trình bị giết giữa chừng vẫn còn dấu
    try:
        p = _open(urllib.request.Request(url, data=data, method="POST", headers=_headers(url, {"Content-Type": ctype, "Referer": url})))
    except Exception as e:
        refused = isinstance(getattr(e, "reason", e), ConnectionRefusedError)      # bị từ chối kết nối thì chắc chắn chưa gửi được gì
        _log(url, shown, None, f"answer lost: {type(e).__name__}", id=key, void=refused)
        if not refused:
            print("!! WRITE OUTCOME UNKNOWN: no answer came back. Read the current state before sending it again.", file=sys.stderr)
        raise
    msg = p.text if p.json is not None else " ".join(_plain(n) for n in p.root.walk() if re.search(r"loi|error|alert|thong-bao|flash|toast|msg", n.attrs.get("class", "") + n.attrs.get("role", "")))
    msg = (_tidy(msg) or _tidy(p.main))[:300]
    _log(url, shown, p.status, msg, id=key)
    if p.status >= 300:
        print(f"!! WRITE {'REJECTED' if p.status < 500 else 'OUTCOME UNKNOWN (server error; read the current state before sending it again)'}: HTTP {p.status} {(p.reason if p.status < 400 else '') or _tidy(p.text)[:400]}")
    else:
        kind = (p.status, re.sub(r"\d+", "#", msg))
        if kind != _said[-1] and not _hush[0]:                                                    # vòng lặp nhiều lệnh: chỉ in khi câu trả lời đổi dạng
            _said.append(kind)
            print(f"[write answered HTTP {p.status}: {msg}]".replace("\n", " / "), file=sys.stderr)
    return p


def submit(form, data=None, button=None, again=False, dry=False, **kw):
    """Submit a form as a browser would. Unknown field names raise an error; select labels are accepted for values. dry=True only returns what would be sent."""
    changes = {**(data or {}), **kw}
    f = dict(form.fields)
    for k, v in changes.items():
        if k not in f and k not in form.options:
            raise ValueError(f"no field {k!r} in form; fields: {list(f)[:60]}, options: {list(form.options)[:20]}")
        if k in form.options:
            vals, many, picked = [a for a, _ in form.options[k]], isinstance(v, (list, tuple)), []
            if not many and all(not l for _, l in form.options[k]) and str(v) not in vals:      # ô tích, nút chọn: False, 0, None, "" là bỏ dấu; True là tích ô duy nhất
                v, many = ([], True) if v in (None, False, 0, "0", "") else ([vals[0]], True) if v is True and len(vals) == 1 else (v, False)
            for x in v if many else [v]:
                if str(x) not in vals:
                    hit = [a for a, l in form.options[k] if l == str(x)]
                    if not hit:
                        raise ValueError(f"{x!r} is not an option of {k!r}: {form.options[k]}")
                    x = hit[0]
                picked.append(x)
            v = picked if many else picked[0]
            if all(not l for _, l in form.options[k]) and form.hidden.get(k):
                v = [*form.hidden[k], *(v if isinstance(v, list) else [v])]
        f[k] = v
    b = [x for x in form.buttons if button is not None and button in (x[2], x[1], x[0])]
    if button is not None and not b:
        raise ValueError(f"no button {button!r}; buttons: {form.buttons}")
    if button is None and (len({x[:2] for x in form.buttons if x[0]}) > 1 or form.targets and len(form.buttons) > 1):
        raise ValueError(f"form has several submit buttons, pass button=...: {form.buttons}")
    b = b or form.buttons[:1]
    if b and b[0][0]:
        f[b[0][0]] = b[0][1]
    action, method = form.targets.get(form.buttons.index(b[0]), (form.action, form.method)) if b else (form.action, form.method)
    pairs = [(k, str(x)) for k, v in f.items() for x in (v if isinstance(v, list) else [v])]
    if dry:
        return {"method": method, "url": action, "fields": pairs}
    if method == "get":
        return get(action.split("?")[0] + "?" + urllib.parse.urlencode(pairs), sure=True)
    shown = {k: v for k, v in f.items() if k in changes or len(f) <= 25}
    if "multipart" in form.enctype:
        bd, body = "----b7f3c1", b""
        for k, v in pairs:
            head, data = f'--{bd}\r\nContent-Disposition: form-data; name="{k}"', v.encode()
            if k in form.uploads:                                            # giá trị của ô chọn tệp là đường dẫn trong container
                head += f'; filename="{os.path.basename(v)}"\r\nContent-Type: application/octet-stream'
                data = open(v, "rb").read() if v else b""
            body += head.encode() + b"\r\n\r\n" + data + b"\r\n"
        return _write(action, body + f"--{bd}--\r\n".encode(), f"multipart/form-data; boundary={bd}", shown, again, _sig(action, pairs))
    return _write(action, urllib.parse.urlencode(pairs).encode(), "application/x-www-form-urlencoded", shown, again, _sig(action, pairs))


def post_json(path, obj, again=False):
    return _write(_url(path), json.dumps(obj, ensure_ascii=False).encode(), "application/json", obj, again, _sig(_url(path), obj))


EACH = "/tmp/.hx/each.json"          # các mục của kế hoạch ghi đã làm xong, để gọi lại cùng danh sách thì làm tiếp
_ITEM_KEYS = {"page", "button", "set", "confirm", "expect", "form", "post", "json"}


def _pick_form(p, button, form=None):
    """Form của trang có nút này; `form` (số thứ tự hay một đoạn địa chỉ gửi) phân định khi có nhiều form."""
    fs = p.forms
    hit = [fs[form]] if isinstance(form, int) and form < len(fs) else [f for f in fs if (form is None or str(form) in f.action) and (button is None or any(button in (b[2], b[1], b[0]) for b in f.buttons))]
    if len(hit) != 1:
        raise ValueError(f"{p.url} (HTTP {p.status}): {len(hit)} forms have the button {button!r}" + (f" and {form!r} in their address" if form is not None else "") + f". Forms there: {[(f.action, [b[2] or b[1] for b in f.buttons]) for f in fs][:12]}")
    return hit[0]


def write_each(plan, dry=False):
    """Ghi lần lượt từng mục của kế hoạch: mở trang, điền form có nút đã nêu, gửi, bấm nút xác nhận nếu có, mở lại trang, in phần đã đổi. Cả kế hoạch được thử khô trước khi gửi lệnh đầu tiên;
    dừng ngay ở mục đầu tiên không ra kết quả mong đợi, nên một cách hiểu sai chỉ sai một bản ghi."""
    plan = list(plan)                                                        # generator chỉ đi qua được một lần
    dry = dry or any(isinstance(it, dict) and it.get("dry") for it in plan)
    plan, bad = [{k: v for k, v in it.items() if k != "dry"} if isinstance(it, dict) else it for it in plan], []
    lines = lambda p: [l.strip() for l in (json.dumps(p.json, ensure_ascii=False, indent=0) if p.json is not None else p.main).split("\n") if l.strip()]
    try:
        done, idle = map(set, json.load(open(EACH, encoding="utf-8")))           # idle: form đã gửi mà bản ghi không đổi gì, nên gửi lại (kèm bước xác nhận) là an toàn
    except (OSError, ValueError):
        done, idle = set(), set()
    key = lambda it: json.dumps(it, sort_keys=True, ensure_ascii=False, default=str)
    first = lambda it: key({k: it.get(k) for k in ("page", "button", "set", "form")})
    offers = lambda s: re.sub(r'(?m)^"[^"]*",?$', "", re.sub(r" of [^{}]*\}", "}", s))      # bỏ các lựa chọn còn đang chào mời (danh sách của form, mảng JSON): ghi xong chúng có thể biến mất cùng form

    def keep():
        with open(EACH, "w", encoding="utf-8") as f:
            json.dump([sorted(done), sorted(idle)], f, ensure_ascii=False)
    todo = [it for it in plan if key(it) not in done]
    keys = [key(it) for it in todo]

    def check(it):
        if not isinstance(it, dict) or set(it) - _ITEM_KEYS or not it.get("page") or ("post" in it) != ("json" in it):
            return f"{it!r}: an item needs \"page\", and may have {sorted(_ITEM_KEYS - {'page'})}"
        try:
            p = get(it["page"], sure=True)
            if p.status != 200:
                return f"{it['page']} answers HTTP {p.status}"
            if "post" not in it:
                submit(_pick_form(p, it.get("button"), it.get("form")), it.get("set"), it.get("button"), dry=True)
        except (ValueError, OSError) as e:
            return f"{it['page']}: {e}"
    with cf.ThreadPoolExecutor(6) as ex:
        bad = [f"item {i}: {x}" for i, x in enumerate(ex.map(check, todo), 1) if x]
    if len(set(keys)) < len(keys):
        bad.append("the same item stands twice in the plan")
    if bad:
        raise ValueError(f"NOTHING WAS SENT. {len(bad)} of {len(todo)} items do not fit the site:\n" + "\n".join(x[:600] for x in bad[:8]))
    if dry:
        print(f"write_each, dry run: all {len(todo)} items fit the forms of their pages; nothing was sent")
        return True
    out, stop = [], ""
    _hush[0] = True                                                          # câu trả lời của từng lệnh ghi đã nằm trong dòng của mục đó
    try:
        for n, it in enumerate(todo, 1):
            old = lines(get(it["page"], sure=True))
            if "post" in it:
                q = post_json(it["post"], it["json"])
            else:
                q = submit(_pick_form(get(it["page"], sure=True), it.get("button"), it.get("form")), it.get("set"), it.get("button"), again=first(it) in idle)
                if it.get("confirm") and q.status < 300:
                    try:
                        q = submit(_pick_form(q, it["confirm"]), None, it["confirm"])
                    except ValueError as e:
                        stop = f"the first form was sent, but the answer page has no single button {it['confirm']!r}: {e}"
            p = get(it["page"], sure=True)
            new = [l for l in lines(p) if l not in old]
            if not stop and q.status >= 300:
                stop = f"HTTP {q.status}"
            if not stop and p.status == 200 and not new:
                ask = [b[2] or b[1] for f in q.forms if f.method == "post" for b in f.buttons]
                idle.add(first(it))
                keep()
                stop = "the page of the record did not change" + (f"; the answer page still has buttons {ask[:6]}: perhaps one of them must be named as \"confirm\"" if ask else "")
            if not stop and it.get("expect"):                                # chữ có sẵn từ trước (một lựa chọn trong danh sách, một dòng lịch sử) không chứng minh gì: phải có thêm một chỗ
                a, b = "\n".join(lines(p if p.status == 200 else q)), "\n".join(old) if p.status == 200 else ""
                now, was = a.count(it["expect"]), b.count(it["expect"])
                if now <= was and offers(a).count(it["expect"]) <= offers(b).count(it["expect"]):
                    stop = f"the page changed, but {it['expect']!r} is " + ("not on it" if not now else "there no more often than before the write, so it does not show that the write did what you want")
            print(f"{n}/{len(todo)} {it['page']} {it.get('button') or it.get('post') or ''} {json.dumps(it.get('set') or it.get('json') or {}, ensure_ascii=False)} -> " + (" / ".join(new) if p.status == 200 else f"page now HTTP {p.status}")[:260])
            if stop:
                print(f"!! STOPPED at item {n}: {stop}. The last answer of the site: {' / '.join(l for l in lines(q) if l not in old)[:400]!r}. {len(todo) - n} items were not sent. Read the current state of this record before you send anything for it again; then call write_each with the remaining items.")
                break
            out.append(it)
            done.add(keys[n - 1])
            idle.discard(first(it))
            keep()
    finally:
        _hush[0] = False
    print(f"write_each: {len(out)} written and seen on their pages, {len(plan) - len(todo)} were already done by an earlier call, {len(todo) - len(out) - bool(stop)} not sent")
    return not stop


PAGE_KEY = r"(?:p|pg|page|trang|so_trang|tr|page_?(?:index|no|num|number)|current_?page)"
SIZE_KEY = r"(?:size|limit|per_?page|page_?size|rows|so_dong|kich_thuoc|pagesize|n)"


def _list(j):
    """Danh sách bản ghi trong một câu trả lời JSON và đối tượng chứa nó: {"items": [...]}, {"data": {"list": [...]}}, hay chính là một mảng."""
    if isinstance(j, list):
        return j, {}
    if not isinstance(j, dict):
        return [], {}
    lists = {k: v for k, v in j.items() if isinstance(v, list)}
    best = next((v for v in lists.values() if v and isinstance(v[0], dict)), None)
    if best is None:
        for v in j.values():
            if isinstance(v, dict) and _list(v)[0] and isinstance(_list(v)[0][0], dict):
                return _list(v)[0], {**j, **_list(v)[1]}
        best = next((lists[k] for k in ("items", "data", "results", "rows", "records", "list") if k in lists), next(iter(lists.values()), []))
    return best, j


def _crawl(path, limit=200, get=get, into=None, enough=lambda rows: False):
    """HTML: rows of the largest table on each page. JSON: the list under any key. `into`: nơi nhận các dòng, để đứt giữa chừng vẫn giữ phần đã có; `enough`: hỏi trước mỗi trang kế tiếp xem có dừng không."""
    rows = [] if into is None else into
    p = get(path)
    if p.status != 200:
        raise RuntimeError(f"HTTP {p.status} for {path}: {p.text[:200]}")
    if p.json is not None:
        seen = set()
        while True:
            items, j = _list(p.json)
            rows += items
            nk = next((k for k in j if k.lower().startswith("next") and j[k] not in (None, "", False)), None)
            if not nk or str(j[nk]) in seen or len(seen) > limit or enough(rows):
                return rows
            seen.add(str(j[nk]))
            if isinstance(j[nk], str) and "/" in j[nk]:
                p = get(j[nk])
            else:
                key = nk[4:].lstrip("_").lower() or "page"
                p = get(path, {key: j[nk]})
    base = urllib.parse.urlsplit(p.url)
    q0 = dict(urllib.parse.parse_qsl(base.query))
    todo, done = [(-1, p.url)], set()
    keys, head, first, walked = set(), None, None, {p.url}
    pages = {p.url: p}
    while todo and len(done) < limit and not enough(rows):
        todo.sort()
        num, u = todo.pop(0)
        if num in done:
            continue
        done.add(num)
        pg = pages.get(u) or get(u)
        t = next((x for x in pg.tables if x and head and set(x[0]) - {"_href"} == head), None) or max(pg.tables, key=len, default=[])      # trang cuối ít dòng: đừng lấy nhầm bảng khác
        head = head or (set(t[0]) - {"_href"} if t else None)
        if t and t == first:                                                 # link dẫn về chính trang đầu
            continue
        for r in t:
            k = json.dumps(r, sort_keys=True, ensure_ascii=False)
            if k not in keys or "_href" not in r:
                keys.add(k)
                rows.append(r)
        more = []
        for text, h in pg.links:
            x = urllib.parse.urlsplit(_join(pg.url, h))
            if (x.netloc, x.path) != (base.netloc, base.path):
                continue
            q = dict(urllib.parse.parse_qsl(x.query))
            diff = {k: v for k, v in q.items() if q0.get(k) != v and not re.fullmatch(SIZE_KEY, k, re.I)}
            if len(diff) == 1 and not (set(q0) - set(q)):
                k, v = next(iter(diff.items()))
                if v.isdigit() and re.fullmatch(rf"{PAGE_KEY}|start|offset", k, re.I):
                    more.append((int(v), urllib.parse.urlunsplit(x), k, text.strip()))
        if first is None and more:                                           # trang đầu là trang số mấy: theo địa chỉ của nó; không có thì 0 nếu nơi này đếm từ 0 (link "2" dẫn tới page=1), 1 nếu số khớp chữ
            k = more[0][2]
            zero = any(n == 0 or t == str(n + 1) for n, _, _, t in more) or re.fullmatch("start|offset", k, re.I)
            done |= {int(q0[k])} if q0.get(k, "").isdigit() else {0} if zero else {1} if any(t == str(n) for n, _, _, t in more) else set()
        first = t if first is None else first
        todo += [(n, v) for n, v, *_ in more if n not in done]
        if not more and not todo and (v := _next(pg)) and v not in walked:     # phân trang theo con trỏ: đi từng trang một
            walked.add(v)
            todo.append((max(done) + 1, v))
    return rows


def _left(p, rows, cap=700):
    """Nguyên văn phần của trang không nằm trong các dòng đã trả: tổng, ghi chú, bảng khác, nút, link."""
    if p.json is not None:
        short = lambda x: {k: short(v) for k, v in x.items()} if isinstance(x, dict) else f"<{len(x)} items>" if isinstance(x, list) and len(x) > 3 else x
        s = json.dumps(short(p.json), ensure_ascii=False)
    else:
        key = lambda r: json.dumps(r, sort_keys=True, ensure_ascii=False)
        mine = {key(r) for r in rows}
        tabs = [t for t in p.root.find("table") if [r for r in t.find("tr") if [c for c in r.kids if isinstance(c, Node) and c.tag in ("td", "th")]]]
        drop = {id(n) for n in p.root.find("nav", "aside", "script", "style", "head")} | {id(r) for t, x in zip(tabs, p.tables) if x and not t.find("table") and all(key(r) in mine for r in x) for r in t.find("tr")}

        def strip(n):
            m = Node(n.tag, n.attrs.items())
            m.kids = [k if isinstance(k, str) else strip(k) for k in n.kids if isinstance(k, str) or id(k) not in drop]
            return m
        s = _tidy(_render(strip(p.root)))
    return s if len(s) <= cap else s[:cap // 2] + " ...[cut]... " + s[-(cap // 2):]


REST = "/tmp/w/crawl.txt"
_notes = [0, 0]        # số ký tự, số dòng đã in ra stderr trong tiến trình này


def _note(path, pages, rows):
    """Nói phần nào của trang không có trong các dòng trả về. Vòng lặp gọi crawl nhiều lần thì chỉ vài lần đầu in đủ, sau đó in một dòng; bản đủ luôn ở REST, để không đẩy kết quả thật ra khỏi đầu ra."""
    head = f"crawl {path}: {len(rows)} rows from {len(pages)} page(s)"
    try:
        first, last = [_left(p, rows) for p in (pages[0], pages[-1])]
        more = last if pages[0].json is not None else first
        if more is first and len(pages) > 1:
            new = [l for l in last.split("\n") if l not in first]
            more += ("\nonly on the last page: " + " / ".join(new)[:200]) if new else ""
        more += f"\nresponse headers: {pages[-1].paging}" if pages[-1].paging else ""
        more += "\nNo table rows were found, but the page has scripts: the data may be inside p.html or be loaded by them." if not rows and pages[0].root.find("script") else ""
        text = f"[{head}. Also on that page, not in the rows:\n{more}]"
    except Exception as ex:
        text = f"[{head}. The rest of the page could not be shown ({type(ex).__name__}).]"
    with open(REST, "a", encoding="utf-8") as f:
        f.write(text + "\n")
    if _notes[0] + len(text) > 2200:
        text = f"[{head}; rest of the page in {REST}]" if _notes[1] < 12 else f"[later crawl notes are only in {REST}]" if _notes[1] == 12 else ""
        _notes[1] += 1
    else:
        _notes[0] += len(text)
    if text:
        print(text, file=sys.stderr)


def crawl(path, limit=200, sure=False):
    """Rows of a paginated list, as far as this function can follow it. What else the page says (totals, other tables, buttons, links) is printed to stderr: read it to see whether rows are missing."""
    pages = []
    rows = _crawl(path, limit, lambda p, params=None: pages.append(get(p, params, sure)) or pages[-1])
    _note(path, pages, rows)
    return rows


def details(rows, path=None, limit=500, soft=None, sure=False):
    """Open the page of every row (or path string) and return one dict per record: the row plus path, text, fields {label: value}, tables, files."""
    def safe(r):
        if soft is None:
            return one(r)
        try:
            return one(r)
        except Exception as ex:                                              # khảo sát: một trang hỏng không làm mất các trang khác
            soft.append(f"{r.get('_href') or path.format(**r)}: {type(ex).__name__} {str(ex)[:80]}")
            return {}

    def one(r):
        u = path.format(**r) if path else r if isinstance(r, str) else r.get("_href", "")
        d = dict(r) if isinstance(r, dict) else {}
        if not u:
            return d
        if not path and isinstance(r, dict) and _acts(u):
            held.append(u)
            return {**d, "path": u, "status": None, "text": "", "fields": {}, "tables": [], "files": [], "forms": []}
        p = get(u, sure=True)
        d.update(path=u, status=p.status, text=p.main, files=p.files, forms=[repr(f)[:700] for f in p.forms])
        if p.json is not None:
            d["json"] = p.json
        else:
            f = {}
            for l in d["text"].split("\n"):
                for part in ([] if " | " in l else re.split(r" [·•] ", l)):
                    m = re.match(r"([^:|\[{]{2,45}):\s+(.+)$", part)
                    if m:
                        v = re.fullmatch(r"\{[^{}=]+=(.*?)(?: of [^{}]*)?\}", m[2].strip())
                        f.setdefault(m[1].strip(), v[1] if v else m[2].strip())
            for t in p.root.find("table"):                                   # bảng dọc: ô tiêu đề bên trái, giá trị bên phải
                for tr in t.find("tr"):
                    c = [x for x in tr.kids if isinstance(x, Node) and x.tag in ("th", "td")]
                    if len(c) == 2 and c[0].tag == "th" and c[1].tag == "td":
                        f.setdefault(_plain(c[0]).rstrip(":"), _cell(c[1]))
            d.update(fields=f, tables=p.tables)
        return d
    held = []
    if not sure:
        _shut([u for r in rows[:limit] if (u := path.format(**r) if path else r if isinstance(r, str) else r.get("_href", ""))], "details(rows")
    with cf.ThreadPoolExecutor(6) as ex:
        out = list(ex.map(safe, rows[:limit]))
    if held:
        print(f"!! details(): {len(held)} rows were NOT opened, because the only link of the row looks like an operation, for example {held[0]}. If opening it is what the task asks for, call get() on it.", file=sys.stderr)
    texts = [set(d["text"].split("\n")) for d in out if d.get("status") == 200]
    if len(texts) > 2:                                                       # thanh điều hướng lặp ở mọi trang: bỏ
        nav = {l for l in set.intersection(*texts) if re.fullmatch(r"(\s*\[[^\]]*\]\([^)]*\)[\s|·•-]*)+", l)}
        for d in out:
            if d.get("status") == 200:
                d["text"] = "\n".join(l for l in d["text"].split("\n") if l not in nav)
    return out


def _sample(d, cap=700):
    """Dạng thật của một bản ghi trong SITE, để model viết mã đọc nó mà không phải in thử."""
    x = {k: v for k, v in d.items() if k not in ("text", "forms", "json", "status")} | {"tables": [t[:1] for t in d.get("tables", [])]} | ({"json": d["json"]} if "json" in d else {})
    s = json.dumps(x, ensure_ascii=False)
    return s if len(s) <= cap else s[:cap] + "..."


def _brief(p, cap):
    s = re.sub(r"(\n[^\n]*\|[^\n]*){7,}", lambda m: "\n".join(m[0].split("\n")[:5]) + f"\n... ({m[0].count(chr(10)) - 4} more rows)", p.text)
    return s if len(s) <= cap + 250 else s[:cap] + " ...[cut]... " + s[-200:]          # cuối trang hay có tổng số và phân trang


FEW = 45          # danh sách ngắn hơn mức này thì cho model xem các trang chi tiết đã mở
MID = 420         # danh sách cỡ này được tải vào SITE, chỉ cho xem một mẫu
SITE = "/tmp/w/site.json"
TOUR = "/tmp/.hx/tour.pkl"
PAGE_S, TOUR_S, PAGES = 6, 40, 14
LISTED = 3000     # ký tự dành cho một danh sách nhãn phải nêu đủ


def _kind(label, u):
    """Loại của một link trong một nhóm: dạng địa chỉ và dạng nhãn, bỏ số."""
    return re.sub(r"\d+", "#", u), re.sub(r"\d+", "#", label.strip().lower())


def _show(recs, cap):
    """Các trang chi tiết đã mở, gọn trong `cap` ký tự; bản đầy đủ nằm ở SITE."""
    out, used, lists = [], 0, set()
    for d in recs:
        t = re.sub(r"\n<[^<>\n]{1,40}>", "", (d.get("text") or "").strip())
        t = t if len(t) <= 1500 else t[:1500] + " ...[cut]"
        if used + len(t) > cap:
            out.append(f"... {len(recs) - len(out)} more detail pages, not shown here; read them from {SITE}")
            break
        if d.get("forms") and d.get("list") not in lists:
            t += "\n" + "\n".join(f"p.forms[{i}] = {f}" for i, f in enumerate(d["forms"][:5]))
        lists.add(d.get("list"))
        used += len(t) + 30
        out.append(f"== {d['path']}\n{t}")
    return out


def _acts(u):
    """Link làm thay đổi một bản ghi cụ thể ("/don/5/duyet"); trang liệt kê tên giống thế ("/phe-duyet") thì không phải."""
    return bool(ACTION.search(u)) and bool(re.search(r"\d|[?&]\w+=", u.split("//")[-1].partition("/")[2]))


PAGED = re.compile(rf"[?&]{PAGE_KEY}=(\d+)", re.I)
NEXT = re.compile(r"\W*(?:(?:xem )?(?:trang )?(?:sau|tiếp|kế)(?: tiếp| theo)?|(?:xem|tải) thêm|next(?: page)?|older|more)?\W*", re.I)
CURSOR = r"cursor|after|from|since|start|offset|marker|token|next|tu|sau|tiep|bat_?dau"


def _next(p):
    """Link "Trang sau" của một danh sách phân trang theo con trỏ (?tu=TK-313): cùng đường dẫn, chỉ khác một tham số, nhãn là chữ hay dấu "tiếp", và tham số mang tên con trỏ hoặc nhãn nói rõ là trang. "" nếu không có.

    "Tiếp" với một tham số lạ thì chưa chắc là trang sau: ở bảng gọi số, "Tiếp" /quay?goi=A-014 là gọi khách kế tiếp."""
    base = urllib.parse.urlsplit(p.url)
    q0 = dict(urllib.parse.parse_qsl(base.query))
    for text, h in p.links if p.tables else ():
        u = urllib.parse.urldefrag(_join(p.url, h))[0]
        x, q = urllib.parse.urlsplit(u), dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(u).query))
        diff = [k for k in q if q[k] != q0.get(k)]
        if ((x.netloc, x.path) == (base.netloc, base.path) and len(diff) == 1 and not _acts(u) and NEXT.fullmatch(text.strip()) and re.search(r"[^\W_]|[›»>→]", text)
                and (re.fullmatch(CURSOR, diff[0], re.I) or re.search(r"trang|page|thêm|more|older", text, re.I)) and not re.search(r"trước|prev|«|‹|<|←", text, re.I)):
            return u
    return ""


class Tour:
    """Khảo sát chỉ đọc theo lượt. Mã chỉ tự mở trang gốc mà đề cho; từ đó nó liệt kê những gì có thể mở tiếp, model chọn, mã mở đúng những mục được chọn.

    GET hay link trong menu không chứng minh là an toàn, nên không có gì được mở chỉ vì nó trông giống một link điều hướng. Mỗi trang có trần thời gian riêng,
    trang hỏng được ghi vào `notes` và không làm mất phần đã đọc."""

    def __init__(self):
        self.used, self.recs, self.rest, self.notes, self.asked, self.offer = 0.0, [], [], [], set(), []
        self.full = []                                                  # trang được chọn nhưng không còn chỗ
        self.named = set()                                              # trang kế tiếp đã được nêu trong một mục "row links"
        self.addr, self.unsure = {}, set()                              # địa chỉ của mỗi mục đã đưa ra; mục mà việc chọn bị hỏng nên chưa ai cân nhắc
        self.said, self.took = {}, set()                                # mọi mục đã đưa ra để chọn, và những mục được chọn
        self.js, self.api, self.items, self.lists = "", {}, {}, {}      # items: các dòng của mỗi endpoint dạng danh sách; lists: ghi chú về danh sách đã mở
        p, hops = get(_S["base"]), 0                                         # trang gốc: chờ và gửi lại như bình thường
        while p.forward and hops < 3 and self.may(p.forward) and urllib.parse.urlsplit(p.forward).netloc == urllib.parse.urlsplit(p.url).netloc and p.forward != p.url:
            p, hops = get(p.forward), hops + 1                               # trang chỉ để chuyển tiếp: đi theo như trình duyệt
        self.base = urllib.parse.urldefrag(p.url)[0]
        self.pages = [(self.base, p)]
        self.bad = f"GET {_S['base']} -> HTTP {p.status} {p.text[:200]}" if p.status != 200 else ""
        src = [n.attrs["src"] for n in p.root.find("script") if n.attrs.get("src")]
        inline = ["".join(k for k in n.kids if isinstance(k, str)) for n in p.root.find("script") if not n.attrs.get("src")]
        away = [h for _, h in p.links if not h.lower().startswith("javascript:") and urllib.parse.urldefrag(_join(p.url, h))[0] != self.base and self.may(h)]
        self.spa = not self.bad and len(re.sub(r"\[[^\]]*\]\([^)]*\)", "", p.text)) < 120 and bool(src or "".join(inline).strip()) and not away      # menu của ứng dụng chỉ là neo trong trang
        if self.spa:                                                         # mã phía khách mà trình duyệt cũng phải tải để hiện trang
            got = [self.read(x) for x in src]
            self.js = "\n".join([g.html for g in got if g] + inline)
            open("/tmp/w/app.js", "w", encoding="utf-8").write(self.js)

    def timed(f):
        def g(self, *a):
            t0, _cap[0] = time.time(), (PAGE_S, time.time() + TOUR_S - self.used)
            try:
                return f(self, *a)
            finally:
                _cap[0], self.used = None, self.used + time.time() - t0
        return g

    def read(self, u):
        own = _cap[0] is None
        _cap[0] = _cap[0] or (PAGE_S, time.time() + TOUR_S)
        try:
            p = get(u)
            if p.status == 200:
                return p
            self.notes.append(f"{u}: HTTP {p.status}")
        except Exception as ex:
            self.notes.append(f"{u}: {type(ex).__name__} {str(ex)[:80]}")
        finally:
            _cap[0] = None if own else _cap[0]

    # ---- liệt kê
    def choices(self):
        """Những gì có thể mở tiếp và chưa được hỏi. Chỉ đọc các trang đã có, không gửi gì."""
        self.offer = []
        if not self.bad and self.used < TOUR_S - 3:
            (self._api if self.spa else self._links)()
        self.offer = self.offer[:60]
        self.asked |= {o["key"] for o in self.offer} | {u for o in self.offer for u in o.get("urls", ())}      # địa chỉ đã được hỏi một lần thì không hỏi lại qua trang khác
        self.said |= {o["key"]: o["say"] for o in self.offer}
        self.addr |= {o["key"]: [_url(u) for u in o.get("urls") or ([o["url"]] if "url" in o else [f"{o['page']}/{r['id']}" for r in o.get("rows", ()) if "id" in r])] for o in self.offer}
        return [o["say"] for o in self.offer]

    def add(self, key, say, **kw):
        if key not in self.asked and all(o["key"] != key for o in self.offer):
            self.offer.append({"key": key, "say": say[:LISTED + 300 if "urls" in kw else 330], **kw})

    def _links(self):
        host, one = urllib.parse.urlsplit(self.base).netloc, lambda v: v if urllib.parse.urlsplit(v).path else v + "/"
        have = {one(u) for u, _ in self.pages} | {one(q.url) for _, q in self.pages} | {_join(self.base, d["path"]) for d in self.recs + self.rest}
        short = lambda v: v.split(host, 1)[-1] or "/"
        for u, q in self.pages:
            rows = [r for t in q.tables for r in t if "_href" in r and self.may(r["_href"]) and one(_join(q.url, r["_href"])) not in have | self.asked]
            body = q.text

            def near(h):
                """Chữ đứng ngay trước link trên cùng dòng: nhãn hay câu dẫn cho biết link làm gì."""
                i = body.find(f"]({h})")
                x = re.sub(r"\[[^\]]*\]\([^)]*\)", "", body[body.rfind("\n", 0, max(i, 0)) + 1:max(i, 0)])
                x = re.sub(r"\s+", " ", x[:x.rfind("[")] if "[" in x else x).strip(" |·•-")[-70:].strip()
                return f' (after the words "{x}")' if len(x) > 2 else ""
            mine, names, alike, after = {_join(q.url, r["_href"]) for t in q.tables for r in t if "_href" in r}, {}, {}, _next(q)
            if rows and after:
                self.named.add(after)
            for text, h in q.links:
                v = one(urllib.parse.urldefrag(_join(q.url, h))[0])
                names.setdefault(v, text)
                if urllib.parse.urlsplit(v).netloc == host and v not in have | self.asked and v not in mine and v not in self.named and self.may(v) and not PAGED.search(v) and not re.search(r"[?&](?:sort|sap_xep)=", v):
                    alike.setdefault(re.sub(r"\d+", "#", v), {}).setdefault(v, (text, near(h)))
            for g in alike.values():
                if len(g) <= 3:
                    for v, (t, x) in g.items() if len(self.pages) < PAGES else ():
                        self.add(v, f'the page "{t[:60]}" {short(v)}{x}', url=v)
                    continue
                for part in self._parts({v: t for v, (t, _) in g.items()}, short):       # danh sách không nằm trong bảng
                    n, ls = len(part["urls"]), part.pop("listed")
                    self.add(f"{u} {part['urls'][0]}", f"the {n} {part['what']} linked from {short(u)}{g[part['urls'][0]][1]}{ls}", rows=[{"link": g[v][0], "_href": v} for v in part["urls"]], page=u, **part)
            if rows:
                more = max([int(m[1]) for _, h in q.links if (m := PAGED.search(h))] or [2 if after else 1])
                at = {}
                for r in rows:
                    at.setdefault(one(_join(q.url, r["_href"])), r)
                for part in self._parts({v: names.get(v, "") for v in at}, short):
                    n, ls = len(part["urls"]), part.pop("listed")
                    self.add(f"{u} rows {part['urls'][0]}", f"the row links of the table on {short(u)}{f' and those of the same kind on its other pages, {f'{more} or more in all, reached by opening "{names.get(after, "")[:30]}" {short(after)} and so on' if after else f"about {more} in all"}' if more > 1 else ''}, {n} {part['what']} on this page{ls}", rows=[at[v] for v in part["urls"]], page=u, more=more, **part)

    @staticmethod
    def _parts(g, short):
        """Tách các link cùng chỗ thành mục để chọn. Nhãn lặp lại ("Xem chi tiết" nhiều lần) là một loại, mỗi loại một mục; nhãn chỉ có một lần là tên riêng hoặc một nút lạ,
        nên được nêu đủ từng cái. Địa chỉ nào không nêu ra được thì không nằm trong mục, để không có gì được mở mà người chọn chưa thấy."""
        kinds = {}
        for v, t in g.items():
            kinds.setdefault(_kind(t, v) if t.strip() else v, []).append(v)
        for k, vs in kinds.items():
            if len(vs) > 1:
                yield {"kind": k, "urls": vs, "what": f'addresses of one form labelled like "{g[vs[0]][:60]}"', "listed": ", for example: " + ", ".join(f'"{g[v][:40]}" {short(v)}' for v in vs[:3])}
        lone, text = [], ""
        for v in [vs[0] for vs in kinds.values() if len(vs) == 1]:
            x = f', "{g[v][:70]}" {short(v)}'
            if len(text) + len(x) > LISTED:
                break
            lone, text = lone + [v], text + x
        if lone:
            yield {"kind": None, "urls": lone, "what": "addresses with a label of their own", "listed": ", every one of them: " + text[2:]}

    @staticmethod
    def may(u):
        return not AWAY.search(u) and not FILE.search(u) and not _acts(u)

    def _api(self):
        code = lambda x, n=2: " ... ".join(re.sub(r"\s+", " ", self.js[max(0, m.start() - 50):m.start()].split("\n")[-1] + self.js[m.start():m.end() + 40].split("\n")[0]).strip() for m in list(re.finditer(re.escape(x), self.js))[:n])
        for m in re.finditer(r"""["'`](/[\w./-]*api[\w./-]*?/[\w-]+)["'`]""", self.js):
            if m[1] not in self.api:
                self.add(m[1], f"GET {m[1]} , in the client code: {code(m[1])}", url=m[1])
        for e, rows in self.items.items():
            if "id" in rows[0]:
                self.add(e + "/<id>", f"GET {e}/<id> for each of the {len(rows)} items of {e}; in the client code: {code(e + '/', 2) or '(this address does not appear)'}", rows=rows, page=e)

    # ---- mở
    @timed
    def open(self, nums):
        for o in [self.offer[i] for i in nums if 0 <= i < len(self.offer)]:
            self.took.add(o["key"])
            if "rows" in o:
                self._records(o)
            elif self.spa:
                g = self.read(o["url"])
                self.api[o["url"]] = g
                j = g.json if g else None
                items, j = _list(j)
                if items and isinstance(items, list) and isinstance(items[0], dict):
                    total = next((v for k, v in j.items() if re.search(r"total|count", k, re.I) and isinstance(v, int)), None)
                    if any(k.lower().startswith("next") and j[k] for k in j) and (total or 9999) <= MID:
                        more, ended = self._all(o["url"])
                        items = more or items
                        if not ended:
                            self.notes.append(f"{o['url']}: the list goes on after the {len(items)} items seen here")
                    self.items[o["url"]] = items
            elif len(self.pages) >= PAGES:
                self.full.append(o["url"])
            elif g := self.read(o["url"]):
                if "html" in g.ctype:
                    self.pages.append((o["url"], g))
                else:
                    self.notes.append(f"{o['url']}: {g.ctype}, {len(g.body)} bytes, not a page; read it with get() or download()")

    def _all(self, u, names=None):
        """(các dòng trên mọi trang của danh sách, đã đi hết chưa). Danh sách hóa ra quá dài, hay chậm tới mức ăn quá nửa giờ còn lại, thì dừng và giữ phần đã có."""
        rows, cut, half = [], [], (time.time() + _cap[0][1]) / 2

        def enough(r):
            if len(r) > MID or time.time() > half:
                cut.append(1)
            return bool(cut)

        def get_(path, params=None):
            p = get(path, params)
            for t, h in p.links if names is not None else ():
                names.setdefault(urllib.parse.urldefrag(_join(p.url, h))[0], t)
            return p
        try:
            _crawl(u, get=get_, into=rows, enough=enough)
        except Exception as ex:
            cut.append(1)
            self.notes.append(f"{u}, its other pages: {type(ex).__name__} {str(ex)[:80]}")
        return rows, not cut

    def _records(self, o):
        """Mở trang chi tiết của một danh sách được chọn; danh sách quá dài thì chỉ mở một mẫu."""
        u, rows, more = o["page"], o["rows"], o.get("more", 1)
        n, ended = more * len(rows), True                                    # số dòng của cả danh sách: ước lượng, tới khi đi hết các trang
        if more > 1 and n <= MID:
            names, at, up = {}, lambda h: urllib.parse.urldefrag(_join(u, h))[0], lambda v: _kind("", v)[0].rsplit("/", 1)[0]
            whole_list, ended = self._all(u, names)
            if not ended:
                self.notes.append(f"{u}: the list goes on; {len(whole_list)} rows were seen when the survey stopped following its pages, and only records of the first page were opened. crawl() gives all rows")
            elif len(whole_list) < (more - 1) * len(rows):
                self.notes.append(f"{u}: only {len(whole_list)} rows could be collected although it has {more} or more pages; use get() on its page links to read the others")
            rest = [r for r in whole_list if "_href" in r and self.may(r["_href"])]
            shape = {up(v) for v in o["urls"]}                               # tên riêng trong địa chỉ thì mỗi địa chỉ một dạng: so theo thư mục chứa nó
            alike = [_kind(names.get(at(r["_href"]), ""), at(r["_href"])) for r in rest]
            same = [r for r, k in zip(rest, alike) if at(r["_href"]) in o["urls"] or (k == o["kind"] if o["kind"] else up(at(r["_href"])) in shape and alike.count(k) == 1)]
            if ended and len(same) < len(rest):
                self.notes.append(f"{len(rest) - len(same)} rows on the pages of {u} have a link of another kind than the approved one; not opened")
            rows = same if ended and same else rows
            n = len(rows) if ended else max(n, len(whole_list))
        have, whole = {_join(self.base, d["path"]) for d in self.recs + self.rest}, len(rows)
        rows = [r for r in rows if self.spa or _join(u, r["_href"]) not in have]
        small = n <= MID or not ended                                        # đứt giữa chừng thì vẫn mở các bản ghi của trang đầu
        lost = []
        opened = [{**d, "list": u} for d in details([r if self.spa else {**r, "_href": _join(u, r["_href"])} for r in rows][:MID if small else 1], u + "/{id}" if self.spa else None, soft=lost)]
        got, failed = [d for d in opened if d.get("status") == 200], [d for d in opened if d.get("status") not in (200, None)]
        if failed:
            self.notes.append(f"{len(failed)} of the {len(rows)} records of {u} did not open: " + ", ".join(f"{d['path'].split(urllib.parse.urlsplit(self.base).netloc, 1)[-1]} HTTP {d['status']}" for d in failed[:6]) + (" ..." if len(failed) > 6 else ""))
        for d in got:
            d["path"] = d["path"].split(urllib.parse.urlsplit(self.base).netloc, 1)[-1]
        if lost:
            self.notes.append(f"{len(lost)} of the {len(rows)} records of {u}: {lost[0]}")
        if len(rows) > FEW or not small or not ended:
            self.lists[u + " "] = f"({f'{n} rows or more, {len(got)} detail pages of the first page saved in {SITE}' if not ended else f'{whole} rows in total, {len(got)} detail pages saved in {SITE}' if small else f'long list, about {n} rows'}; one sample shown)"
            self.rest += got[1:]
            got = got[:1]
        self.recs += got

    # ---- văn bản cho model
    def card(self, cap=5500, detail_cap=9000):
        self.fold = ""                                                       # đoạn harness được bỏ khỏi các lượt sau: mọi trang trừ vài trang đầu, đều đã nằm trong SITE
        if self.bad:
            return self.bad, []
        out = self._api_text() if self.spa else []
        for u, q in [] if self.spa else self.pages:
            t = f"== {u} '{q.title}'\n{_brief(q, 1100 if u == self.base else 800)}"
            if u != self.base:
                t = t.replace(_tidy("".join(_render(n) for n in q.root.find("nav", "aside"))) + "\n", "")
            out.append((u, t + ("\n" + self.lists[u + " "] if u + " " in self.lists else "")))
        text, hid = "", []
        for u, t in out:                                                     # cắt theo trang, trang nào không hiện thì nói tên
            if len(text) + len(t) <= cap or not text:
                text += t[:cap] + "\n"
            else:
                hid.append(u)
        text = text.rstrip() + ("\nRead but not shown here for lack of room (open them with get): " + ", ".join(hid) if hid else "")
        if self.spa:
            text += self._posts()
        if self.recs:
            shown = _show(self.recs, detail_cap)
            self.fold = "\n".join(shown[3:])
            json.dump(self.recs + self.rest, open(SITE, "w", encoding="utf-8"), ensure_ascii=False)
            text += (f"\n\nDETAIL {'RECORDS ALREADY FETCHED' if self.spa else 'PAGES ALREADY OPENED'} ({len(self.recs) + len(self.rest)}; saved in {SITE} as a list of dicts with path, list, "
                     + ("full record under 'json'" if self.spa else "fields, tables, text, files") + f"; the first one, without its text: {_sample(self.recs[0])}):\n" + "\n".join(shown))
        left = [k for k in self.said if k not in self.took]
        for shut, head in ((True, "NOT OPENED BY THIS SURVEY, because each may be an operation and not a page to read. Opening one with get() or curl may itself carry the operation out; there is no way to look first. "
                                  "Open one only if the task asks for that operation, or needs something that only that page can show"),
                           (False, "NOT OPENED BY THIS SURVEY and not judged either. Opening one may do something, not only show something: decide from its name before you open it")):
            if some := [x if len(x) <= 130 else x[:130] + "..." for k in left if (k not in self.unsure) == shut for x in [self.said[k]]]:
                text += f"\n\n{head}:\n- " + "\n- ".join(some[:12]) + (f"\n- and {len(some) - 12} more" if len(some) > 12 else "")
        seen = {_url(u) for u, _ in self.pages} | {q.url for _, q in self.pages} | {_url(d["path"]) for d in self.recs + self.rest}
        with open(CLOSED, "w", encoding="utf-8") as f:
            json.dump({urllib.parse.urldefrag(u)[0].rstrip("/"): self.said[k] for k in left if k not in self.unsure for u in self.addr[k] if u not in seen}, f, ensure_ascii=False)
        if self.full:
            text += f"\n\nCHOSEN BUT NOT OPENED, the survey stops at {PAGES} pages; read them with get(): " + ", ".join(self.full[:40])
        if self.notes:
            text += "\n\nNOT READ BY THIS SURVEY:\n- " + "\n- ".join(x[:200] for x in self.notes[:12]) + (f"\n- and {len(self.notes) - 12} more" if len(self.notes) > 12 else "")
        return text, self.recs

    def _api_text(self):
        out = [("", 'This site is a single-page app backed by a JSON API; its client code is saved in /tmp/w/app.js. Use get(...).json, crawl(...), details(rows, "/api/.../{id}"), post_json(...).' + (f"\nThe page itself: {self.pages[0][1].text[:300]}" if self.pages[0][1].text.strip() else ""))]
        for e, g in self.api.items():
            if not g or g.json is None:
                continue
            j, rows = g.json, self.items.get(e)
            if rows is None:
                out.append((e, f"GET {e} -> {json.dumps(j, ensure_ascii=False)[:900]}"))
                continue
            first, j = _list(j)
            meta = {k: v for k, v in j.items() if v is not first and not (isinstance(v, dict) and first in v.values())}
            whole = len(rows) > len(first) or not any(k.lower().startswith("next") and v for k, v in meta.items())
            x = f"GET {e} -> {json.dumps(meta, ensure_ascii=False)[:400]}, "
            x += f"all {len(rows)} items:\n" + "\n".join(json.dumps(i, ensure_ascii=False)[:260] for i in rows[:12]) + ("\n..." if len(rows) > 12 else "") if len(rows) <= FEW and whole \
                else f"{'' if whole else 'first '}{len(rows)} items, items[0]={json.dumps(rows[0], ensure_ascii=False)[:450]}"
            out.append((e, x + ("\n" + self.lists[e + " "] if e + " " in self.lists else "")))
        return out

    def _posts(self):
        """Lệnh ghi thấy trong mã phía khách: đường dẫn và tên trường của hộp thoại gần nhất."""
        lines, posts, live = self.js.splitlines(), {}, [e for e, g in self.api.items() if g]
        for i, l in enumerate(lines):
            for m in re.finditer(r"""api\(([`"'])(/[^`"']+)\1\s*,""", l):
                res = re.sub(r"\$\{[^}]*\}+", "<id>", m[2])
                if not any(res == e or res.startswith(e + "/") for e in live):
                    continue
                near = "\n".join(lines[max(0, i - 9):i + 1])
                near = near[max(near.rfind("dialog("), near.rfind("confirmAction("), 0):]
                posts.setdefault(res, list(dict.fromkeys(re.findall(r'name: "(\w+)"', near))))
        return ("\nWrite calls in the client code (POST JSON; check field names and options in app.js before use):\n" + "\n".join(f"POST {k} fields={v}" for k, v in posts.items())) if posts else ""

    def save(self):
        with open(TOUR, "wb") as f:
            pickle.dump(self, f)
        return self


KINDS = (("pdf", ".pdf"), ("wordprocessing", ".docx"), ("spreadsheetml", ".xlsx"), ("csv", ".csv"), ("png", ".png"), ("jpeg", ".jpg"), ("webp", ".webp"), ("gif", ".gif"), ("json", ".json"), ("xml", ".xml"), ("text/plain", ".txt"), ("zip", ".zip"))


def fetch_files(recs, folder="/tmp/w/dl", limit=120, seconds=30):
    """Tải các tệp đính kèm của những trang đã mở. Trả {đường dẫn cục bộ: đường dẫn trên web} và các tệp không tải được."""
    os.makedirs(folder, exist_ok=True)
    out, urls, lost, end = {}, list(dict.fromkeys(f for d in recs for f in d.get("files", []))), [], time.time() + seconds
    urls, lost = urls[:limit], urls[limit:]
    for u in urls:
        _cap[0] = (15, end)
        try:
            p = get(u)
            if p.status == 200 and "html" not in p.ctype:
                name = re.sub(r"[^\w.-]", "_", p.fname or urllib.parse.unquote(urllib.parse.urlsplit(u).path.rstrip("/").split("/")[-1])) or "file"
                if not re.search(r"\.\w{2,5}$", name):                      # /attachments/11: đuôi tệp lấy theo loại máy chủ khai, để phần đọc tài liệu nhận ra
                    name += next((e for k, e in KINDS if k in p.ctype), "")
                dest = f"{folder}/{name}"
                if dest in out:
                    dest = f"{folder}/{len(out)}_{name}"
                open(dest, "wb").write(p.body)
                out[dest] = u
            else:
                lost.append(u)
        except Exception:
            lost.append(u)
        finally:
            _cap[0] = None
    return out, lost


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(get(a).text)


def behind(room=16_000):
    """Chứng cứ gốc cho các lệnh ghi: trang của đúng bản ghi đó như nó hiện ra trước khi ghi, và trang cùng loại của những bản ghi không bị ghi.
    Nối chắc khi địa chỉ ghi và địa chỉ trang có cùng cặp (loại, mã), ví dụ /phieu/7/duyet và /phieu/7. Chỉ có mã trùng (mã nằm trong dữ liệu gửi) thì nêu là "có thể", và không trang nào có mã
    xuất hiện trong một lệnh ghi được kể là không bị ghi."""
    try:
        seen = [json.loads(x) for x in open(SEEN, encoding="utf-8") if x.strip()]
    except (OSError, ValueError):
        return ""
    writes = [w for w in _ledger() if w["status"] is None or w["status"] < 400 or w["status"] >= 500]          # lệnh bị từ chối thì chưa ghi gì
    code = r"[\w.-]*\d[\w.-]*"
    parts = lambda u: [x for x in re.split(r"[/?&=#]", urllib.parse.unquote(re.sub(r"^https?://[^/]+", "", u))) if x]
    pairs = lambda u: {(a, b) for a, b in zip(["", *parts(u)], parts(u)) if re.fullmatch(code, b) and not re.fullmatch(r"v\d+", b) and not re.fullmatch(rf"{PAGE_KEY}|{SIZE_KEY}|start|offset", a, re.I)}
    shape = lambda u: re.sub(code, "#", urllib.parse.unquote(u))
    everywhere = set.intersection(*[pairs(p["url"]) for p in seen]) if len({p["url"] for p in seen}) > 1 else set()
    own = lambda u: pairs(u) - everywhere
    before, maybe, kinds, touched = {}, {}, set(), set()
    for w in writes:
        t, mine, sent = w.get("ts") or 1e12, own(w["url"]), w.get("data")
        keys = {b for _, b in mine}
        if isinstance(sent, dict):
            keys |= {str(v) for x in sent.values() for v in (x if isinstance(x, list) else [x]) if isinstance(v, (str, int)) and re.fullmatch(code, str(v)) and len(str(v)) < 30}
        touched |= keys
        old = {p["url"]: p for p in seen if p["ts"] < t and own(p["url"])}                                       # bản mới nhất trước khi ghi của từng địa chỉ
        best = max((len(mine & own(u)) for u in old), default=0)
        if best:
            hit = [u for u in old if len(mine & own(u)) == best and len(own(u)) == best] or [u for u in old if len(mine & own(u)) == best]
            before.update({u: old[u]["text"] for u in hit[:3] if u not in before})
        else:
            hit = [u for u in old if keys & {b for _, b in own(u)}]
            maybe.update({u: old[u]["text"] for u in hit[:6] if u not in maybe})
        kinds |= {shape(u) for u in hit}
    maybe = {u: t for u, t in maybe.items() if u not in before}
    order = list(before)
    first = min((w.get("ts") or 1e12 for w in writes), default=1e12)
    others = {}
    for p in seen:
        if p["url"] not in before and p["ts"] < first and own(p["url"]) and not touched & {b for _, b in own(p["url"])} and (shape(p["url"]) in kinds if kinds else True):
            others[p["url"]] = p["text"]
    bare = [set(t.split("\n")) for t in [*before.values(), *maybe.values(), *others.values()]]
    common = set.intersection(*bare) if len(bare) > 2 else set()              # thanh điều hướng, chân trang lặp ở mọi trang

    def show(u, t, cap):
        t = " / ".join(re.sub(r"\]\([^)]*\)", "]", l).strip() for l in t.split("\n") if l.strip() and l not in common)
        return f"[{u}] " + (t if len(t) <= cap else t[:cap * 2 // 3] + " ... " + t[-cap // 3:])
    out = ["LINES THAT ALL THESE PAGES SHARE: " + " / ".join(l.strip() for l in ([*before.values(), *maybe.values(), *others.values()][0]).split("\n") if l in common and l.strip())[:700]] if common else []
    if order:
        cap = max(250, min(1500, room * 2 // 3 // len(order)))
        out += ["PAGES OF THE RECORDS THAT WERE WRITTEN TO, as they were before the write:"] + [show(u, before[u], cap) for u in order[:60]]
    if maybe:
        cap = max(250, min(1200, room // 3 // len(maybe)))
        out += ["PAGES THAT A WRITE MAY CONCERN (a code in the data sent also stands in their address; it can be a coincidence):"] + [show(u, t, cap) for u, t in list(maybe.items())[:40]]
    if others and len(others) <= 80:
        cap = max(120, min(900, room // 3 // len(others)))
        out += ["PAGES OF THE SAME KIND THAT WERE READ, WITH NO WRITE RECORDED:" if writes else "PAGES OF SINGLE RECORDS THAT WERE READ:"] + [show(u, t, cap) for u, t in others.items()]
    return "\n".join(out)[:room + 4000]
