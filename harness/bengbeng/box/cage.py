"""Chạy lệnh của model trong nhiệm vụ màn hình: cage.py <lệnh> [tham số...], cấu hình ở /tmp/.hx/cage.json {"net": bool, "hide": [đường dẫn]}.

Đề loại này chỉ được làm qua ảnh chụp, chuột và bàn phím. Lời dặn không đủ chắc, nên lệnh của model bị chặn ở mức tiến trình:
không mở được kết nối mạng (seccomp từ chối socket IPv4, IPv6) và không đọc, ghi được tệp riêng của phần mềm trên màn hình (Landlock).
Chỉ tiến trình này và con của nó bị giới hạn; không đụng tới phần mềm, container hay máy chủ. Nhân không hỗ trợ thì soát chữ của lệnh thay thế.
"""
import ctypes, json, os, re, sys

CFG, LOG = "/tmp/.hx/cage.json", "/tmp/.hx/cage.log"
SAY = "[not run: in a screen task the shell has no network and no access to the files of the program on the screen; use the gui tool for everything that program shows or changes]"
NET = re.compile(r"\b(?:curl|wget|nc|ncat|telnet|ssh|requests|urllib\d?|httpx|aiohttp|http\.client|socket|playwright|selenium)\b|/dev/(?:tcp|udp)/")
libc = ctypes.CDLL(None, use_errno=True)


def no_network():
    """socket(AF_INET | AF_INET6) trả EACCES; AF_UNIX (X11, LibreOffice) vẫn chạy. Lệnh gọi hệ thống của kiến trúc khác x86-64 và io_uring bị từ chối vì chúng đi vòng được."""
    class F(ctypes.Structure):
        _fields_ = [("c", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]

    class P(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ushort), ("f", ctypes.POINTER(F))]
    if os.uname().machine != "x86_64":
        return False
    deny, allow = 0x00050000 | 13, 0x7FFF0000
    ops = [(0x20, 0, 0, 4), (0x15, 0, 8, 0xC000003E),                         # kiến trúc
           (0x20, 0, 0, 0), (0x15, 6, 0, 425), (0x35, 5, 0, 0x40000000),       # io_uring_setup, bảng gọi x32
           (0x15, 0, 5, 41), (0x20, 0, 0, 16), (0x15, 2, 0, 2), (0x15, 1, 0, 10), (0x06, 0, 0, allow), (0x06, 0, 0, deny), (0x06, 0, 0, allow)]
    arr = (F * len(ops))(*[F(*o) for o in ops])
    return libc.prctl(22, 2, ctypes.byref(P(len(ops), arr)), 0, 0) == 0


def hide(paths):
    """Landlock chỉ cho phép chứ không cấm được từng chỗ: cho phép mọi thứ trừ các đường dẫn cần giấu, đi dọc theo tổ tiên của chúng."""
    abi = libc.syscall(444, None, ctypes.c_size_t(0), 1)
    if abi < 1:
        return False
    on_file = 0b110 | (1 << 14 if abi >= 3 else 0)                             # ghi, đọc nội dung, cắt ngắn
    rights = on_file | 0b1111111110000 | (1 << 13 if abi >= 2 else 0)          # thêm: tạo, xóa, đổi tên trong thư mục
    fs = ctypes.c_uint64(rights)
    rs = libc.syscall(444, ctypes.byref(fs), ctypes.c_size_t(8), 0)
    if rs < 0:
        return False

    class Rule(ctypes.Structure):
        _pack_, _fields_ = 1, [("a", ctypes.c_uint64), ("fd", ctypes.c_int32)]
    paths = [os.path.realpath(p) for p in paths]

    def grant(d):
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if os.path.islink(p) or p in paths:                                # liên kết: đích của nó đã được xét ở chỗ thật
                continue
            if any(h.startswith(p + "/") for h in paths):
                grant(p)
                continue
            try:
                fd = os.open(p, os.O_PATH | os.O_CLOEXEC)
            except OSError:
                continue
            libc.syscall(445, rs, 1, ctypes.byref(Rule(rights if os.path.isdir(p) else on_file, fd)), 0)
            os.close(fd)
    grant("/")
    return libc.syscall(446, rs, 0) == 0


def main(cmd):
    try:
        cfg = json.load(open(CFG))
    except (OSError, ValueError):
        cfg = {"net": False, "hide": []}
    text = " ".join(cmd)
    for p in cmd:
        if os.path.isfile(p) and os.path.getsize(p) < 2_000_000:
            text += "\n" + open(p, encoding="utf-8", errors="replace").read()
    log = open(LOG, "a")                                                       # mở trước khi bị giới hạn
    libc.prctl(38, 1, 0, 0, 0)
    did = {"hide": hide(cfg["hide"]) if cfg.get("hide") else None, "net": None if cfg.get("net") else no_network()}
    log.write(json.dumps(did) + "\n")
    log.close()
    if did["net"] is False and NET.search(text) or did["hide"] is False and any(p in text for p in cfg["hide"]):
        print(SAY)
        sys.exit(126)
    os.execvp(cmd[0], cmd)


if __name__ == "__main__":
    main(sys.argv[1:])
