Trên màn hình desktop đang mở phần mềm "Quản lý hợp đồng bảo trì". Toàn bộ công việc được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`):
`GET /v1/screenshot` trả ảnh PNG, `POST /v1/action` nhận một thao tác; mọi request kèm header `Authorization: Bearer <token>`.

Phí hằng tháng và Người phụ trách ghi trên nhiều hợp đồng chưa được cập nhật theo phụ lục. Hãy rà soát cả 8 hợp đồng (mở từng hợp đồng, đọc hết phần Nhật ký ở cuối trang) và sửa cho đúng.

Quy tắc xác định giá trị đúng tại ngày 31/12/2026:
- Chỉ phụ lục ĐÃ KÝ mới làm thay đổi hợp đồng; đề xuất, báo giá không tính.
- Phụ lục đã bị HỦY không tính.
- Chỉ tính phụ lục có ngày hiệu lực không muộn hơn 31/12/2026.
- Với mỗi trường (phí, người phụ trách), lấy giá trị từ phụ lục được tính có ngày hiệu lực mới nhất có nêu trường đó; nếu không phụ lục nào nêu thì giữ giá trị đang ghi.

Chỉ lưu những hợp đồng có ít nhất một trường sai, mỗi hợp đồng lưu đúng một lần; không lưu hợp đồng đã đúng.

Sau đó ghi `/app/output/tong_hop.json` đúng dạng: `{"da_sua": [<mã các hợp đồng đã sửa, tăng dần>], "so_hop_dong_khong_doi": <số nguyên>, "tong_phi_hang_thang": <tổng phí hằng tháng của cả 8 hợp đồng sau khi sửa, số nguyên, đơn vị đồng>}`.
