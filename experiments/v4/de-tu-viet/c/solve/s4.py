"""Lời giải thứ hai h-4: bảng dưới đây chép tay khi nhìn ảnh từng trang, không lấy từ bộ sinh."""
T = """205 B-018 13 bot 4 6.7 6.7 xanh tot du 10/2025 10/2023 ok
211 B-024 17 bot 8 12.3 12.2 xanh nang du 01/2026 02/2023 huy
201 B-014 12 bot 8 12.4 12.3 xanh tot du 03/2026 05/2023 ok
208 B-021 13 bot 8 12.5 12.5 xanh tot du 06/2026 07/2023 sua-khong-nhay
213 B-023 19 bot 4 6.8 6.8 xanh tot du 11/2026 04/2023 ok
202 B-015 12 co2 5 16.8 16.3 - tot du 04/2026 08/2022 ok
215 B-025 20 co2 5 17.0 16.4 - tot thieu 08/2026 10/2021 ok
207 B-020 13 co2 5 16.9 16.1 - tot du 05/2026 03/2024 ok
210 B-023 12 bot 4 6.8 6.6 do tot du 09/2025 04/2023 ok
203 B-016 12 co2 3 11.2 11.0 - nhe du 02/2024 11/2021 ok
214 B-014 20 bot 8 12.4 12.1 do tot thieu 03/2026 05/2023 khong-dau
209 B-022 16 nuoc 6 9.8 9.8 xanh tot du 07/2026 09/2024 khong-ky
212 B-024 16 bot 8 12.3 12.2 xanh nhe du 01/2026 02/2023 ok
206 B-019 13 bot 8 12.4 12.4 xanh nhe thieu 11/2025 06/2022 ok"""
from decimal import Decimal as D
def thang(s): m, y = map(int, s.split("/")); return 2026 * 12 + 11 - y * 12 - m
hang = [x.split() for x in T.splitlines()]
res = {ma: [None, None, "KIEM_TRA_LAI"] for ma in {h[1] for h in hang}}
for so, ma, ngay, loai, kg, day, can, kim, vo, nc, nap, tl, tt in sorted(hang, key=lambda h: int(h[2])):   # ngày sau ghi đè ngày trước
    if tt != "ok": continue
    hao = (D(day) - D(can)) / D(kg)
    if vo in ("nang", "mop") or thang(tl) > 60: k = "THAY"
    elif kim == "do" or (hao >= D("0.1") if loai == "co2" else thang(nap) > 12): k = "NAP_LAI"
    else: k = "BO_SUNG" if nc == "thieu" else "DAT"
    res[ma] = ["BB-" + so, float(can), k]
