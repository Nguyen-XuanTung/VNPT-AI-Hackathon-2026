Hôm nay là 04/12/2026. Bạn xử lý các yêu cầu sử dụng xe công trên cổng http://dieuxe.local:8080/ (đã đăng nhập sẵn, cookie phiên nằm trong `/app/.session`, dạng `sid=...`, gửi kèm trong mọi request).

Phạm vi: mọi yêu cầu đang ở trạng thái `Chờ duyệt` có ngày đi từ 07/12/2026 đến 13/12/2026, theo ngày đi trên trang chi tiết.

Với từng yêu cầu trong phạm vi, áp dụng quy chế `/app/files/quy_che_su_dung_xe.pdf` và thông báo sửa đổi `/app/files/thong_bao_sua_doi_112.docx`, rồi ghi nhận kết quả bằng biểu mẫu "Xử lý yêu cầu" trên trang chi tiết. Mỗi yêu cầu chỉ ghi nhận được một lần.

Không thay đổi yêu cầu ngoài phạm vi, không thực hiện thao tác nào khác trên cổng. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
