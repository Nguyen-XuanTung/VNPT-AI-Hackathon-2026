"""Biến tệp ảnh và trang PDF thành PNG, in mỗi ảnh một dòng JSON {label, w, h, b64} hoặc {label, error}.

Mục nhận: "/duong/anh.png", "/duong/tep.pdf", "/duong/tep.pdf#3", "/duong/tep.pdf#2-5",
hoặc {"path": ..., "crop": [x0, y0, x1, y1]} với tọa độ 0-1000; vùng cắt được phóng to.
"""
import base64, concurrent.futures as cf, json, os, re, subprocess as sp, struct, sys, tempfile

MAXPX = 1_900_000


def run(*a, **k):
    return sp.run(a, capture_output=True, timeout=k.get("t", 60))


def npages(p):
    m = re.search(rb"Pages:\s+(\d+)", run("pdfinfo", p).stdout)
    return int(m[1]) if m else 0


def dpi_of(p, i):
    rows = [l.split() for l in run("pdfimages", "-list", "-f", str(i), "-l", str(i), p).stdout.decode().splitlines()[2:]]
    big = [int(r[12]) for r in rows if len(r) > 12 and r[2] == "image" and r[12].isdigit() and int(r[3]) > 300]
    return min(max(big[0], 72), 150) if big else 110


def expand(items):
    out = []
    for it in items:
        d = it if isinstance(it, dict) else {"path": it}
        path, _, rng = str(d.get("path", "")).partition("#")
        rng = rng or str(d.get("pages", "") or "")
        crop = d.get("crop")
        enhance = bool(d.get("enhance"))
        if path.lower().endswith(".pdf"):
            n = npages(path)
            if not n:
                out.append((path, None, crop, "cannot open PDF", enhance))
                continue
            sel = []
            for part in (rng.split(",") if rng else [f"1-{n}"]):
                a, _, b = part.strip().lstrip("p").partition("-")
                if a.isdigit():
                    sel += range(int(a), int(b if b.isdigit() else a) + 1)
            out += [(path, i, crop, None if 1 <= i <= n else f"no page {i}, file has {n}", enhance) for i in sel]
        else:
            out.append((path, None, crop, None if os.path.isfile(path) else "no such file", enhance))
    return out


def label_of(job):
    return job[0] + (f"#{job[1]}" if job[1] else "")


def one(job):
    try:
        return draw(job)
    except Exception as e:                                                   # một trang hỏng không được kéo theo cả lô
        return {"label": label_of(job), "error": f"{type(e).__name__}: {e}"[:200]}


def draw(job):
    path, page, crop, err = job[:4]
    enhance = bool(job[4]) if len(job) > 4 else False
    label = label_of(job)
    if err:
        return {"label": label, "error": err}
    with tempfile.TemporaryDirectory() as t:
        src = path
        oriented = False
        if page:
            d = dpi_of(path, page) * (2 if crop else 1)
            r = run("pdftoppm", "-png", "-r", str(d), "-f", str(page), "-l", str(page), path, t + "/p")
            f = [x for x in os.listdir(t) if x.startswith("p")]
            if not f:
                return {"label": label, "error": r.stderr.decode()[:200] or "render failed"}
            src = f"{t}/{f[0]}"
            oriented = True
        ops = []
        if crop:
            if not oriented:
                up = t + "/up.png"
                r = run("convert", src + "[0]", "-auto-orient", up)
                if not os.path.exists(up):
                    return {"label": label, "error": r.stderr.decode()[:200] or "auto-orient failed"}
                src, oriented = up, True
            w, h = map(int, run("identify", "-format", "%w %h ", src + "[0]").stdout.split()[:2])
            x0, y0, x1, y1 = [max(0, min(1000, float(v))) for v in crop]
            cw, ch = max(8, int((x1 - x0) * w / 1000)), max(8, int((y1 - y0) * h / 1000))
            ops += ["-crop", f"{cw}x{ch}+{int(x0 * w / 1000)}+{int(y0 * h / 1000)}", "+repage"]
            if max(cw, ch) < 900:
                ops += ["-resize", f"{min(300, int(90000 / max(cw, ch)))}%"]
        elif page:
            ops += ["-fuzz", "2%", "-trim", "+repage", "-bordercolor", "white", "-border", "10"]    # bỏ lề trống
        if enhance:
            ops += ["-colorspace", "Gray", "-normalize", "-sharpen", "0x1"]
        ops += ["-resize", f"{MAXPX}@>", "-strip", "-define", "png:compression-level=7"]
        out = t + "/o.png"
        orient_op = [] if oriented else ["-auto-orient"]
        r = run("convert", src + "[0]", *orient_op, *ops, out)
        if not os.path.exists(out):
            return {"label": label, "error": r.stderr.decode()[:200] or "convert failed"}
        b = open(out, "rb").read()
        w, h = struct.unpack(">II", b[16:24])
        return {"label": label, "w": w, "h": h, "b64": base64.b64encode(b).decode()}


def render(items):
    """Trả từng trang ngay khi xong, để hết giờ giữa chừng vẫn giữ được các trang đã dựng."""
    jobs = expand(items)
    yield {"expect": [label_of(j) for j in jobs]}
    with cf.ThreadPoolExecutor(8) as ex:
        yield from ex.map(one, jobs)


if __name__ == "__main__":
    for r in render(json.load(open(sys.argv[1], encoding="utf-8"))):
        print(json.dumps(r), flush=True)
