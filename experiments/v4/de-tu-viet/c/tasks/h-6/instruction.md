Hôm nay là 03/12/2026. Bạn lập phiếu thu hồi cho các lô thuốc còn tồn trên cổng http://lothuoc.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`, gửi kèm trong mọi request).

Căn cứ trong `/app/files/`:

- `thong_bao_thu_hoi.pdf`: các thông báo thu hồi đang thực hiện; `dinh_chinh_TB118.docx`: đính chính một thông báo.
- `quy_trinh_xu_ly_thu_hoi.pdf`: cách xác định lô, hình thức xử lý và cách lập phiếu.

Với mỗi lô thuộc diện thu hồi, lập đủ các phiếu phải có bằng biểu mẫu "Lập phiếu thu hồi" trên trang chi tiết của lô. Không lập phiếu thừa.

Không thực hiện thao tác nào khác trên cổng. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
