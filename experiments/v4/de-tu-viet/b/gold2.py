"""Cài đặt quy tắc độc lập thứ hai (bảng quyết định viết tay theo từng quy định), để đối chiếu với gen.py."""
import re
from datetime import date, timedelta


def _d(s):
    return date(*map(int, reversed(s.split("/"))))


def g1(rows):
    out = {}
    for r in rows:
        h = " ".join(r["ls"])
        if r["loai"] != "Công tác phí" or re.search(r"DUYỆT phiếu|RÚT đề nghị", h) or r["tien"] >= 15_000_001:
            continue
        exempt = "hiện trường" in r["phong"] and re.search(r"SC-\d+", h)
        paid = r["ten"].endswith("Hùng") and r["phong"].endswith("Kinh doanh")
        faults = [(r["qd"] == "Chưa có", "Thiếu quyết định cử đi"), (bool(r["no"]) and not paid and not exempt, "Còn tạm ứng cũ chưa hoàn"),
                  ((_d(r["di"]) - _d(r["ngay"])).days < 0 and not exempt, "Nộp sau ngày khởi hành")]
        why = next((t for bad, t in faults if bad), None)
        out[r["ma"]] = ["Từ chối", why] if why else ["Duyệt", ""]
    return out


def g2(pdf_lines, book):
    """Đọc lại từ chính văn bản in ra PDF."""
    text = "\n".join(t for _, t in pdf_lines)
    have = {(b[0], b[1]) for b in book}
    out = {}
    for kind, so, noi, day, month, mark in re.findall(r"Văn bản \d+: (.+)\nSố ký hiệu: (.+)\nNơi gửi: (.+)\nNgày ký: .+\nDấu đến: ngày (\d+)/(\d+)\nDấu độ khẩn: (.+)", text):
        if (so, noi) not in have:
            out[f"{so}|{noi}"] = [date(2027, int(month), int(day)).strftime("%d/%m/%Y"), kind, mark != "không có"]
    return out


def g3(rows):
    fixes, total = {}, 0
    for r in rows:
        dead = set(re.findall(r"HỦY phụ lục (PL-[\d/]+)", " ".join(t for _, t in r["ls"])))
        cur = {"phi": r["phi"], "ng": r["ng"]}
        best = {"phi": date.min, "ng": date.min}
        for _, t in r["ls"]:
            m = re.match(r"ĐÃ KÝ phụ lục (PL-[\d/]+), hiệu lực từ (\S+?): (.+)\.$", t)
            if not m or m[1] in dead or _d(m[2]) >= date(2027, 1, 1):
                continue
            for key, pat in (("phi", r"phí hằng tháng mới ([\d.]+) đ"), ("ng", r"người phụ trách mới: ([^;]+)")):
                v = re.search(pat, m[3])
                if v and _d(m[2]) > best[key]:
                    best[key] = _d(m[2])
                    cur[key] = int(v[1].replace(".", "")) if key == "phi" else v[1]
        total += cur["phi"]
        if cur != {"phi": r["phi"], "ng": r["ng"]}:
            fixes[r["ma"]] = [cur["phi"], cur["ng"]]
    return fixes, {"da_sua": sorted(fixes), "so_hop_dong_khong_doi": len(rows) - len(fixes), "tong_phi_hang_thang": total}


def x1(rows):
    review = date(2026, 12, 25)
    out = {}
    for r in rows:
        if r["tt"] != "Đang hoạt động":
            continue
        h = "\n".join(r["ls"])
        ext = re.search(r"gia hạn hợp đồng đến (\S+)", h)
        if h.rfind("báo mất") > h.rfind("tìm thấy"):
            out[r["ma"]] = ["Khóa", "Báo mất"]
        elif _d(ext[1] if ext else r["hh"]) <= review - timedelta(days=1):
            out[r["ma"]] = ["Thu hồi", "Hết hợp đồng"]
        elif _d(r["quet"]) < date(2026, 9, 26) and "thai sản" not in h:
            out[r["ma"]] = ["Tạm khóa", "Không dùng quá 90 ngày"]
    return out
