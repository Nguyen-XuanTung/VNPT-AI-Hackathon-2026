"""Chạy một chuỗi thao tác màn hình rồi chụp ảnh. Hai phần thực thi: X11 (xdotool) và desktop điều khiển qua HTTP.

Tọa độ x, y theo thang 0-1000 của ảnh chụp. Mỗi dòng in ra là một JSON: {"log": ...} hoặc {"shot": tên, w, h, b64}.
"""
import base64, contextlib, hashlib, json, os, re, struct, subprocess as sp, sys, tempfile, time, urllib.error, urllib.request

CFG, LAST = "/tmp/.hx/gui.json", "/tmp/.hx/gui_last.json"                    # LAST: cú bấm cuối của lần gọi trước, có thể đang để mở một danh sách thả xuống
KEYS = {"enter": "Return", "return": "Return", "esc": "Escape", "escape": "Escape", "tab": "Tab", "backspace": "BackSpace", "delete": "Delete",
        "del": "Delete", "pagedown": "Next", "page_down": "Next", "pgdn": "Next", "pageup": "Prior", "page_up": "Prior", "pgup": "Prior", "home": "Home",
        "end": "End", "up": "Up", "down": "Down", "left": "Left", "right": "Right", "space": "space", "control": "ctrl", "cmd": "ctrl",
        "-": "minus", "+": "plus", "=": "equal", "/": "slash", ".": "period", ",": "comma", **{f"f{i}": f"F{i}" for i in range(1, 13)}}
SMALL = 1_200_000                                                            # màn hình tới cỡ này (1280x900) thì ảnh được co về 1000x1000
PLAIN = {"next": "pagedown", "prior": "pageup", "return": "enter", "escape": "esc", "minus": "-", "equal": "=", "plus": "=", "slash": "/", "period": ".", "comma": ","}


class X11:
    name, lag = "x11", 0.25                                                  # xdotool trả về ngay, ứng dụng chưa kịp vẽ

    def __init__(self, display=""):
        os.environ["DISPLAY"] = display or os.environ.get("DISPLAY") or ":99"

    def x(self, *a, **k):
        r = sp.run(["xdotool", *map(str, a)], capture_output=True, timeout=30, **k)
        if r.returncode:
            raise RuntimeError(r.stderr.decode()[:200])
        return r.stdout.decode()

    def shot(self):
        r = sp.run(["import", "-window", "root", "png:-"], capture_output=True, timeout=30)
        if not r.stdout:
            raise RuntimeError(r.stderr.decode()[:200] or "no display")
        return r.stdout

    def click(self, x, y, button=1, n=1):
        self.x("mousemove", x, y)
        time.sleep(0.05)
        self.x("click", "--repeat", n, "--delay", 90, button)

    def windows(self):
        """Số cửa sổ đang hiện ngay dưới gốc. Danh sách thả xuống của các bộ giao diện thông dụng là một cửa sổ riêng."""
        r = sp.run(["xdotool", "search", "--onlyvisible", "--maxdepth", "1", "--any", "--name", "--class", ".*"], capture_output=True, timeout=10)
        return len(set(r.stdout.split())) if r.stdout else -1                # đo hỏng: không phải "không có cửa sổ nào"

    def drag(self, x, y, x2, y2):
        self.x("mousemove", x, y, "mousedown", 1)
        time.sleep(0.1)
        self.x("mousemove", x2, y2)
        time.sleep(0.1)
        self.x("mouseup", 1)

    def scroll(self, x, y, dy):
        self.x("mousemove", x, y, "click", "--repeat", max(1, abs(int(dy))), "--delay", 40, 5 if dy > 0 else 4)

    def key(self, keys):
        self.x("key", "--clearmodifiers", "+".join(keys))

    def type(self, text):
        for i, line in enumerate(text.split("\n")):
            if i:
                self.key(["Return"])
            if line.isascii():
                if line:
                    self.x("type", "--delay", "15", "--", line)
                continue
            p = sp.Popen(["xclip", "-selection", "clipboard", "-loops", "0"], stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
            p.stdin.write(line.encode())
            p.stdin.close()
            for _ in range(20):                                    # chờ clipboard thật sự giữ đúng chữ rồi mới dán
                time.sleep(0.1)
                r = sp.run(["timeout", "1", "xclip", "-selection", "clipboard", "-o"], capture_output=True)
                if r.stdout == line.encode():
                    break
            self.key(["ctrl", "v"])
            time.sleep(0.4)

    def clear(self, x, y, more=False):
        self.click(x, y, n=3)
        self.key(["ctrl", "a"])
        self.click(x, y, n=3)
        self.key(["BackSpace"])


class Http:
    name, lag = "http", 0.05                                                 # dịch vụ tự chờ khoảng nửa giây sau mỗi thao tác rồi mới trả lời

    def __init__(self, base, token):
        self.base, self.token = base, token

    def call(self, m, path, body=None):
        r = urllib.request.Request(self.base + path, method=m, data=json.dumps(body).encode() if body is not None else None,
                                   headers={"Authorization": "Bearer " + self.token, "Content-Type": "application/json"})
        try:
            return urllib.request.urlopen(r, timeout=30).read()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf8', 'replace')[:300]}")

    def act(self, **b):
        self.call("POST", "/v1/action", b)

    def shot(self):
        return self.call("GET", "/v1/screenshot")

    def click(self, x, y, button=1, n=1):
        if n == 1:
            self.act(type="click", x=x, y=y, **({} if button == 1 else {"button": {2: "middle", 3: "right"}[button]}))
        else:
            self.act(type="double_click", x=x, y=y)
            if n == 3:
                self.act(type="click", x=x, y=y)

    def windows(self):
        return 0                                                             # dịch vụ không cho biết

    def drag(self, x, y, x2, y2):
        self.act(type="drag", x=x, y=y, to_x=x2, to_y=y2)

    def scroll(self, x, y, dy):
        dy = int(dy) or (1 if dy > 0 else -1)
        while dy:
            d = max(-10, min(10, dy))
            self.act(type="scroll", x=x, y=y, dy=d)
            dy -= d

    def key(self, keys):
        keys = [k.lower() for k in keys]                                     # dịch vụ này dùng tên phím thường, không dùng tên của X11
        if keys[-1] == "plus" and "shift" not in keys and "ctrl" not in keys:
            keys.insert(0, "shift")
        self.act(type="key", keys=[PLAIN.get(k, k) for k in keys])

    def type(self, text):
        for i in range(0, len(text), 1900):
            self.act(type="type", text=text[i:i + 1900])

    def clear(self, x, y, more=False):
        """`more`: sắp gõ chữ mới đè lên phần vừa chọn, khỏi tốn một phím xóa."""
        self.click(x, y)
        self.key(["ctrl", "a"])
        if not more:
            self.key(["BackSpace"])


def backend():
    c = json.load(open(CFG))
    return Http(c["base"], open(c["token_file"]).read().strip()) if c["kind"] == "http" else X11(c.get("display"))


def size(png):
    return struct.unpack(">II", png[16:24])


def emit(name, png):
    w, h = size(png)
    print(json.dumps({"shot": name, "w": w, "h": h, "b64": base64.b64encode(png).decode()}), flush=True)


def digest(png):
    return hashlib.md5(png).digest()


def settle(b, before=None):
    """Chờ màn hình khác `before` (tối đa ~1,8 giây), rồi chờ nó đứng yên 0,3 giây (tối đa ~2 giây). Một ảnh chỉ mất vài chục mili giây, nên nhìn dày thay cho ngủ dài."""
    time.sleep(b.lag)
    t, a = time.time(), b.shot()
    while before is not None and digest(a) == before and time.time() - t < 1.8:
        time.sleep(0.12)
        a = b.shot()
    t = still = time.time()
    while time.time() - t < 2.0:
        time.sleep(0.12)
        c = b.shot()
        if digest(a) != digest(c):
            a, still = c, time.time()
        elif time.time() - still >= 0.3:
            break
    return a


def paint(png, *ops):
    """Vẽ, cắt trên một bản sao của ảnh chụp; màn hình thật và ảnh gốc không đổi."""
    r = sp.run(["convert", "png:-", *map(str, ops), "-strip", "png:-"], input=png, capture_output=True, timeout=20)
    if not r.stdout:
        raise RuntimeError(r.stderr.decode()[:200] or "cannot draw")
    return r.stdout


def square(png):
    """Ảnh đưa cho model: co về 1000x1000, để điểm ảnh của ảnh và thang 0-1000 là cùng một số.

    Đo được: với ảnh 1280x720, model hay đưa điểm ảnh thay cho thang 0-1000, hoặc quy đổi sai cả hàng. Màn hình lớn thì giữ nguyên, co lại sẽ mất chữ."""
    W, H = size(png)
    try:
        return paint(png, "-resize", "1000x1000!") if W * H <= SMALL else png
    except (RuntimeError, OSError, sp.SubprocessError):
        return png


def zoom(png, box):
    """Phóng to một vùng; trả (tên có ghi cách đổi tọa độ, ảnh)."""
    W, H = size(png)
    x0, y0, x1, y1 = [float(v) for v in box]
    if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
        raise ValueError("box must be [x0,y0,x1,y1] with 0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000")
    w, h = max(8, round((x1 - x0) * W / 1000)), max(8, round((y1 - y0) * H / 1000))
    k = max(100, min(400, int(100 * min(1280 / w, 900 / h))))
    out = paint(png, "-crop", f"{w}x{h}+{round(x0 * W / 1000)}+{round(y0 * H / 1000)}", "+repage", "-resize", f"{k}%")
    return f"zoom of x {x0:g}-{x1:g}, y {y0:g}-{y1:g}, for reading only: click with coordinates of the full screen", out


def grid(png):
    W, H = size(png)
    ops = ["-fill", "none", "-stroke", "#ff00ff70", "-strokewidth", 1]
    for i in range(1, 10):
        ops += ["-draw", f"line {i * W // 10},0 {i * W // 10},{H}", "-draw", f"line 0,{i * H // 10} {W},{i * H // 10}"]
    ops += ["-stroke", "none", "-fill", "#c000c0", "-pointsize", 13]
    for i in range(1, 10):
        ops += ["-draw", f"text {i * W // 10 + 2},12 '{i * 100}'", "-draw", f"text 2,{i * H // 10 - 2} '{i * 100}'"]
    return paint(png, *ops)


def around(png, x, y):
    """Vùng quanh điểm vừa bấm, có vòng tròn đỏ ở đúng điểm bấm."""
    W, H = size(png)
    w, h = min(W, 420), min(H, 200)
    x0, y0 = max(0, min(W - w, x - w // 2)), max(0, min(H - h, y - h // 2))
    return paint(png, "-fill", "none", "-stroke", "red", "-strokewidth", 2, "-draw", f"circle {x},{y} {x + 9},{y}", "-crop", f"{w}x{h}+{x0}+{y0}", "+repage", "-resize", "150%")


def misplaced(acts, W, H):
    """Tọa độ ngoài thang 0-1000 thì không thao tác nào được chạy: các số khác trong cùng danh sách nhiều khả năng cũng là pixel."""
    for i, a in enumerate(acts):
        for kx, ky in (("x", "y"), ("to_x", "to_y")):
            if kx not in a and ky not in a:
                continue
            x, y = float(a[kx]), float(a[ky])
            if not (0 <= x <= 1000 and 0 <= y <= 1000):
                px = f" If these are pixels of the {W}x{H} screenshot, send {kx}={x * 1000 / W:.0f}, {ky}={y * 1000 / H:.0f}, and convert every other point the same way." if 0 <= x <= W and 0 <= y <= H else ""
                return f"action {i + 1} FAILED: {kx}={x:g}, {ky}={y:g} is outside the 0-1000 scale; coordinates are normalised, not pixels.{px} No action of this list was carried out"
    return ""


def landed(a, W, H):
    """Màn hình lớn (ảnh không co), cú bấm không có tác dụng: nói nó rơi vào đâu, và tọa độ đúng nếu model đã lỡ đưa điểm ảnh. Đo được: một lượt mất 13 bước chỉ vì nhầm hai thang này."""
    x, y = float(a["x"]), float(a["y"])
    return (f"the last click, x={x:g} y={y:g} on the 0-1000 scale, landed on pixel ({x * W / 1000:.0f}, {y * H / 1000:.0f}) of the {W}x{H} screen. "
            f"If you read {x:g}, {y:g} off the picture as pixels, the right numbers are x={x * 1000 / W:.0f} y={y * 1000 / H:.0f}; convert the other positions the same way")


def typed(b, a, t, spot, opened, px):
    """Gõ chữ rồi xem màn hình có phản ứng không. Không có gì đổi nghĩa là chữ chưa vào ô nào: dừng ở đây, vì thao tác sau thường là nút lưu. Điền lại đúng giá trị cũ không bị coi là lỗi."""
    text, a0 = str(a["text"]), digest(b.shot())
    a1 = a0
    if t == "fill":
        spot = px(a)
        if opened and b.name == "http":                                      # bên X11, clear() đã bấm hai lượt
            b.click(*spot)
        b.clear(*spot, more=bool(text))
        a1 = digest(b.shot())
    b.type(text)
    if not text.strip() or a1 != a0:
        return
    for _ in range(6):
        end = b.shot()
        if digest(end) != a0:
            return
        time.sleep(0.15)
    if spot:
        with contextlib.suppress(Exception):
            emit("where the text was meant to go: the last click is the red circle; if the field is elsewhere, correct the coordinates", around(end, *spot))
    raise RuntimeError("the typed text did not appear, nothing on the screen changed: no field had the focus")


def near(a, b, W, H):
    return abs(a[0] - b[0]) <= 0.04 * W and abs(a[1] - b[1]) <= 0.015 * H


def grew(a, c, spot):
    """Giữa hai ảnh có một mảng cỡ danh sách thả xuống mới hiện sát điểm vừa bấm không."""
    with tempfile.TemporaryDirectory() as t:
        for n, v in (("a", a), ("c", c)):
            with open(f"{t}/{n}.png", "wb") as f:
                f.write(v)
        r = sp.run(["convert", t + "/a.png", t + "/c.png", "-compose", "difference", "-composite", "-colorspace", "gray", "-threshold", "4%", "-format", "%[fx:maxima] %@", "info:"], capture_output=True, text=True, timeout=20)
    m = re.match(r"(\S+) (\d+)x(\d+)([+-]\d+)([+-]\d+)", r.stdout)
    if not m or float(m[1]) == 0:
        return False
    w, h, x, y = map(int, m.groups()[1:])
    return h >= 30 and x - 5 <= spot[0] <= x + w + 5 and y - 40 <= spot[1] <= y + h + 40


def unfold(b, spot, opened, W, H):
    """Mở danh sách thả xuống ở `spot`. Cú bấm trước (`opened`) có thể đang để mở một danh sách, của chính ô này hay ô khác: khi đó cú bấm đầu chỉ đóng nó, phải bấm thêm.
    Không dùng Escape để đóng: khi không có danh sách nào mở thì phím đó đóng cả hộp thoại đang làm."""
    def press(n):
        """Bấm rồi chờ danh sách hiện ra (là một cửa sổ mới): lúc máy bận, phím gửi sớm quá sẽ rơi vào ô còn đóng."""
        b.click(*spot)
        time.sleep(0.35)
        m = b.windows()
        for _ in range(6):
            if b.name == "http" or m > n >= 0:
                break
            time.sleep(0.2)
            m = b.windows()
        return m
    a = b.shot() if opened and b.name == "http" else None
    n = b.windows()
    m = press(n)
    if opened and (m < n or m == n and (near(opened, spot, W, H) or a is not None and not grew(a, b.shot(), spot))):
        time.sleep(0.3)
        press(m)


def main(acts):
    b = backend()
    seen = b.shot()
    W, H = size(seen)
    before, acted = digest(seen), False
    px = lambda a, k="x", l="y": (min(W - 1, round(float(a[k]) * W / 1000)), min(H - 1, round(float(a[l]) * H / 1000)))
    shots, last, spot = 0, None, None
    try:
        opened = tuple(json.load(open(LAST)))                                # có thể còn một danh sách thả xuống đang mở ở đó: cú bấm kế tiếp chỉ đóng nó chứ không tới được ô cần bấm
    except (OSError, ValueError, TypeError):
        opened = None
    wrong = misplaced(acts, W, H)
    if wrong:
        print(json.dumps({"log": wrong}), flush=True)
        acts = []
    for i, a in enumerate(acts):
        t = str(a.get("type") or a.get("action") or "").lower()
        try:
            if t in ("click", "left_click", "double_click", "triple_click", "right_click"):
                n = {"double_click": 2, "triple_click": 3}.get(t, int(a.get("clicks", 1)))
                was, spot = opened, px(a)
                right = t == "right_click" or a.get("button") == "right"
                b.click(*spot, button=3 if right else 1, n=n)
                opened = None if n > 1 or right or was and near(was, spot, W, H) else spot      # bấm lại đúng ô đó là đóng
            elif t == "select":
                nth = int(a["nth"])
                if not 1 <= nth <= 60:
                    raise ValueError("nth is the 1-based position of the option in the list, 1 to 60")
                unfold(b, px(a), opened, W, H)                               # mở danh sách rồi đi bằng phím: không phụ thuộc chỗ danh sách hiện ra
                if b.name == "x11":
                    b.x("key", "--repeat", 60, "--delay", 8, "Up")            # danh sách của Tk không nhận Home
                for k in ["Home", *["Down"] * (nth - 1), "Return"]:
                    b.key([k])
            elif t in ("fill", "type"):
                typed(b, a, t, spot, opened, px)
            elif t == "key":
                ks = a.get("keys") or a.get("key")
                ks = ks if isinstance(ks, list) else str(ks).split("+")
                for _ in range(int(a.get("repeat", 1))):
                    b.key([KEYS.get(str(k).lower(), str(k)) for k in ks])
            elif t == "scroll":
                b.scroll(*(px(a) if "x" in a else (W // 2, H // 2)), float(a.get("dy", 5)))
            elif t == "drag":
                b.drag(*px(a), *px(a, "to_x", "to_y"))
            elif t == "goto":
                b.key(["ctrl", "l"])
                b.type(str(a["url"]))
                b.key(["Return"])
                time.sleep(0.8)
            elif t == "wait":
                time.sleep(min(float(a.get("seconds", 1)), 10))
            elif t in ("shot", "screenshot"):
                if a.get("box") or a.get("grid"):
                    png = settle(b, before if acted else None)
                    emit(*(zoom(png, a["box"]) if a.get("box") else ("0-1000 grid drawn on a copy of the screen", grid(png))))
                elif i < len(acts) - 1:
                    shots += 1
                    last = settle(b, before if acted else None)
                    before, acted = digest(last), False
                    emit(f"shot{shots}", square(last))
            else:
                raise RuntimeError("unknown type; use click, double_click, right_click, fill, select, type, key, scroll, drag, goto, wait, shot")
            if t not in ("wait", "shot", "screenshot"):
                acted = True
                if t in ("fill", "select", "goto", "type", "drag") or t == "key" and str(ks[-1]).lower() in ("escape", "esc", "return", "enter", "tab"):
                    opened = None
                time.sleep(b.lag * 0.6)
        except Exception as e:
            print(json.dumps({"log": f"action {i + 1} ({t}) FAILED: {e}; remaining actions skipped"}), flush=True)
            break
    if acts:
        with open(LAST, "w") as f:
            json.dump(opened, f)
    end = settle(b, before if acted else None)
    if acts and digest(end) == before and acted and last is None:
        print(json.dumps({"log": "the screen did not change after these actions"}))
        real = [str(x.get("type")) for x in acts if x.get("type") not in ("shot", "screenshot", "wait")]
        if spot and real and real[-1].endswith("click"):
            if W * H > SMALL:
                print(json.dumps({"log": landed([x for x in acts if str(x.get("type")).endswith("click")][-1], W, H)}))
            try:
                emit("what is under the last click (red circle), an enlarged piece of the screen; if the target is elsewhere, correct the coordinates", around(end, *spot))
            except Exception:
                pass
    if last is not None and digest(last) == digest(end):
        print(json.dumps({"log": "screen unchanged since the last shot"}))
    else:
        emit("final", square(end))


if __name__ == "__main__":
    main(json.load(open(sys.argv[1], encoding="utf-8")))
