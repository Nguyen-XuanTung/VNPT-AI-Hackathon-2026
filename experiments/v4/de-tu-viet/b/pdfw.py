"""PDF tối giản có lớp chữ (Arial nhúng, Identity-H), sinh tất định, không cần thư viện ngoài."""
import struct
import zlib

FONT = "C:/Windows/Fonts/arial.ttf"


def _load():
    b = open(FONT, "rb").read()
    n = struct.unpack(">H", b[4:6])[0]
    t = {}
    for i in range(n):
        tag, _, off, ln = struct.unpack(">4sIII", b[12 + 16 * i:28 + 16 * i])
        t[tag.decode()] = (off, ln)
    u16 = lambda o: struct.unpack(">H", b[o:o + 2])[0]
    upm = u16(t["head"][0] + 18)
    nh = u16(t["hhea"][0] + 34)
    hm = t["hmtx"][0]
    c = t["cmap"][0]
    sub = None
    for i in range(u16(c + 2)):
        pid, eid, off = struct.unpack(">HHI", b[c + 4 + 8 * i:c + 12 + 8 * i])
        if pid == 3 and eid == 1:
            sub = c + off
    seg = u16(sub + 6) // 2
    e, s = sub + 14, sub + 16 + 2 * seg
    d, r = s + 2 * seg, s + 4 * seg
    cmap = {}
    for i in range(seg):
        end, st, delta, ro = u16(e + 2 * i), u16(s + 2 * i), u16(d + 2 * i), u16(r + 2 * i)
        for ch in range(st, min(end, 0xFFFE) + 1):
            if ro:
                g = u16(r + 2 * i + ro + 2 * (ch - st))
                g = (g + delta) & 0xFFFF if g else 0
            else:
                g = (ch + delta) & 0xFFFF
            if g:
                cmap[ch] = g
    width = lambda g: u16(hm + 4 * min(g, nh - 1)) * 1000 // upm
    return b, cmap, width


def write(path, lines):
    """lines: danh sách (cỡ chữ, chuỗi); tự xuống dòng và sang trang."""
    font, cmap, width = _load()
    used = {}
    pages, cur, y = [], [], 800
    for size, text in lines:
        out, line = [], ""
        for w in text.split(" "):
            cand = (line + " " + w) if line else w
            if sum(width(cmap[ord(c)]) for c in cand) * size / 1000 > 500 and line:
                out.append(line)
                line = w
            else:
                line = cand
        out.append(line)
        for ln in out:
            if y < 50:
                pages.append(cur)
                cur, y = [], 800
            gs = []
            for ch in ln:
                g = cmap[ord(ch)]
                used[g] = ord(ch)
                gs.append("%04X" % g)
            if gs:
                cur.append("BT /F %d Tf 48 %d Td <%s> Tj ET" % (size, y, "".join(gs)))
            y -= int(size * 1.55)
    pages.append(cur)
    objs = []

    def add(body):
        objs.append(body)
        return len(objs)

    def stream(data, extra=b""):
        z = zlib.compress(data, 9)
        return b"<</Length %d/Filter/FlateDecode%s>>stream\n" % (len(z), extra) + z + b"\nendstream"

    add(b"<</Type/Catalog/Pages 2 0 R>>")
    add(b"")
    ff = add(stream(font, b"/Length1 %d" % len(font)))
    fd = add(b"<</Type/FontDescriptor/FontName/ArialMT/Flags 32/FontBBox[-665 -325 2000 1006]/ItalicAngle 0/Ascent 905/Descent -212/CapHeight 716/StemV 80/FontFile2 %d 0 R>>" % ff)
    ws = " ".join("%d[%d]" % (g, width(g)) for g in sorted(used))
    cid = add(("<</Type/Font/Subtype/CIDFontType2/BaseFont/ArialMT/CIDSystemInfo<</Registry(Adobe)/Ordering(Identity)/Supplement 0>>/FontDescriptor %d 0 R/CIDToGIDMap/Identity/W[%s]>>" % (fd, ws)).encode())
    items = sorted(used.items())
    cm = "/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /U def /CMapType 2 def 1 begincodespacerange <0000> <FFFF> endcodespacerange\n"
    for i in range(0, len(items), 100):
        part = items[i:i + 100]
        cm += "%d beginbfchar\n" % len(part) + "".join("<%04X> <%04X>\n" % p for p in part) + "endbfchar\n"
    cm += "endcmap CMapName currentdict /CMap defineresource pop end end"
    tu = add(stream(cm.encode()))
    f0 = add(b"<</Type/Font/Subtype/Type0/BaseFont/ArialMT/Encoding/Identity-H/DescendantFonts[%d 0 R]/ToUnicode %d 0 R>>" % (cid, tu))
    kids = []
    for p in pages:
        c = add(stream("\n".join(p).encode()))
        kids.append(add(b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F %d 0 R>>>>/Contents %d 0 R>>" % (f0, c)))
    objs[1] = ("<</Type/Pages/Count %d/Kids[%s]>>" % (len(kids), " ".join("%d 0 R" % k for k in kids))).encode()
    out = bytearray(b"%PDF-1.6\n")
    off = []
    for i, o in enumerate(objs, 1):
        off.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in off)
    out += b"trailer\n<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    open(path, "wb").write(bytes(out))
