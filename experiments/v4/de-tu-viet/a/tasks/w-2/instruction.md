Phòng CNTT rà soát tài khoản truy cập đợt tháng 11/2026, ngày rà soát là 30/11/2026, trên cổng http://truycap.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`).

Tài liệu trong `/app/files/`: `quy_dinh_tai_khoan.docx`, `thong_bao_45.txt`, `bien_dong_nhan_su.csv`. Xét từng tài khoản trên cổng và thực hiện ngay trên cổng đúng những thao tác quy định yêu cầu (khóa kèm đúng lý do, hoặc đổi vai trò). Mỗi thao tác chỉ có hiệu lực sau khi bấm Đồng ý ở trang xác nhận. Ngoài các thao tác đó, không được làm thay đổi bất cứ dữ liệu nào trên cổng.

Sau đó ghi `/app/output/ra_soat.json`, gồm đủ và chỉ gồm các tài khoản thuộc phạm vi rà soát:

```json
{"<mã tài khoản>": "KHOA" | "HA_QUYEN" | "GIU" | "DA_KHOA"}
```

Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`.
