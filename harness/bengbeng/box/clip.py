"""In một tệp đầu ra của lệnh, cắt giữa khi quá dài; nếu Python báo lỗi trong script nháp thì in thêm mã quanh dòng lỗi.
Có tham số thứ ba (tệp lệnh vừa chạy): dòng cuối nêu các tệp nháp mới hay vừa đổi và dạng dữ liệu của chúng, để model khỏi mở lại chỉ vì quên cấu trúc."""
import json, os, re, sys
p, cap = sys.argv[1], int(sys.argv[2])
s = open(p, "rb").read().decode("utf-8", "replace").replace("\r\n", "\n")
if len(s) <= cap:
    sys.stdout.write(s)
else:
    a, b = int(cap * 0.62), int(cap * 0.33)
    sys.stdout.write(s[:a] + f"\n...[{len(s) - a - b} chars cut; full output in {p}]...\n" + s[-b:])
hit = [m for m in re.finditer(r'File "([^"]+\.py)", line (\d+)', s[-4000:]) if m[1].startswith(("/tmp/w/", "/app/")) or not m[1].startswith("/")]
if hit and re.search(r"^\w*(Error|Exception|Interrupt|Exit)\b", s[-3000:], re.M):
    f, n = hit[-1][1], int(hit[-1][2])
    f = next((x for x in (f, "/tmp/w/" + f, "/app/" + f) if os.path.isfile(x)), None)
    if f:
        L = open(f, encoding="utf-8", errors="replace").read().split("\n")
        print(f"\n[{f} around line {n}]\n" + "\n".join(f"{i + 1:4d}{'>' if i + 1 == n else ' '}{L[i][:220]}" for i in range(max(0, n - 7), min(len(L), n + 5))))


def form(p):
    """Một dòng mô tả tệp: kiểu và phần tử đầu của JSON, dòng tiêu đề của CSV, tệp mà một script ghi ra."""
    size = os.path.getsize(p)
    if size > 8_000_000:
        return f"{size} bytes"
    t = open(p, encoding="utf-8", errors="replace").read()
    if p.endswith(".json"):
        d = json.loads(t)
        def cut(x, deep=1):
            if isinstance(x, dict):
                return {a: cut(b, deep - 1) for a, b in list(x.items())[:9]} if deep >= 0 else "..."
            return ([cut(b, deep - 1) for b in x[:2]] if deep > 0 else "...") if isinstance(x, list) else x

        few = lambda x, k: json.dumps(cut(x, k - 1), ensure_ascii=False)
        if isinstance(d, dict):
            return f"dict of {len(d)}, first: {json.dumps(next(iter(d)), ensure_ascii=False) if d else ''}: {few(next(iter(d.values())), 1)[:170] if d else ''}"
        return f"list of {len(d)}, first: {few(d[0], 2)[:230] if d else ''}" if isinstance(d, list) else type(d).__name__
    if p.endswith((".csv", ".tsv")):
        return f"{t.count(chr(10))} lines, first: {t.split(chr(10))[0][:150]}"
    if p.endswith(".py"):
        w = re.findall(r"""open\(\s*f?["']([^"']+)["']\s*,\s*["'][wa]""", t) + re.findall(r"""(?:\.save|write_text)\(\s*["']([^"']+\.\w+)["']""", t)
        return f"{t.count(chr(10))} lines" + (f", writes {', '.join(dict.fromkeys(w))}"[:150] if w else "")
    return f"{size} bytes"


if len(sys.argv) > 3:
    try:
        born, made = os.stat(sys.argv[3]).st_mtime, {}
        for f in sorted((f for f in os.scandir("/tmp/w") if f.is_file()), key=lambda f: f.stat().st_mtime):       # is_file: symlink hỏng thì bỏ qua
            if f.stat().st_mtime >= born and re.search(r"\.(json|csv|tsv|py|txt|sh)$", f.name) and not re.fullmatch(r"o\d+\.txt|crawl\.txt|pages\d+\.json", f.name):
                try:
                    made[f.path] = form(f.path)
                except Exception:
                    made[f.path] = f"{f.stat().st_size} bytes"
        if made:
            print("\n\x1eMADE " + json.dumps(made, ensure_ascii=False).encode("utf-8", "replace").decode())
    except Exception:                                                        # chỉ là danh sách tiện dụng: hỏng thì thôi, không được làm lệnh của model trông như thất bại
        pass
