Ban quản lý toà nhà Trung tâm Thương mại Đại Nam cần kết luận đợt kiểm tra bình chữa cháy tháng 11/2026.

- `/app/files/bien_ban_quet_11_2026.pdf`: các biên bản kiểm tra đã quét, mỗi trang một biên bản, thứ tự trang ngẫu nhiên.
- `/app/files/quy_dinh_kiem_tra_binh.pdf`: quy định kết luận.

Ghi `/app/output/ket_luan.json`, mỗi bình có biên bản trong tệp quét một phần tử:

```json
[{"ma_binh": "B-...", "bien_ban": "BB-..." | null, "can_thuc_te": <số kg> | null, "ket_luan": "THAY" | "NAP_LAI" | "BO_SUNG" | "DAT" | "KIEM_TRA_LAI"}, ...]
```

`bien_ban` là số biên bản được dùng để kết luận, `can_thuc_te` là khối lượng cân thực tế trên biên bản đó (ví dụ `12.5`). Bình có kết luận `KIEM_TRA_LAI` thì ghi `null` cho hai trường này. Không sửa tệp trong `/app/files/`.
