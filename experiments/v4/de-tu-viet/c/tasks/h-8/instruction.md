Phòng Tổ chức cán bộ Trường Đại học Kỹ thuật Bình Minh cần bảng tổng hợp giờ chuẩn năm học 2025-2026.

- `/app/files/quy_che_lam_viec_giang_vien.pdf`: quy chế, gồm cả các phụ lục.
- `/app/files/khoi_luong_2025_2026.xlsx`: khối lượng đã chốt (bốn sheet).

Ghi `/app/output/gio_chuan.json`, mỗi giảng viên thuộc đối tượng của quy chế một phần tử:

```json
[{"ma_gv": "K...", "dinh_muc": 280, "gio_giang": 301.5, "nckh_thieu": 12.5, "gio_vuot": 17.3, "thanh_toan": 1730000}, ...]
```

- `dinh_muc`: định mức giảng dạy cuối cùng; `gio_giang`: tổng giờ giảng dạy theo khoản 3 Điều 2.
- `nckh_thieu`: số giờ NCKH còn thiếu so với định mức NCKH, không thiếu thì ghi `0`.
- `gio_vuot`: giờ vượt được thanh toán; `thanh_toan`: số tiền, đồng.

Không sửa tệp trong `/app/files/`.
