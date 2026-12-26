Trên màn hình desktop đang mở phần mềm "Sổ tạm ứng Nam Sông". Toàn bộ công việc được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`):
`GET /v1/screenshot` trả ảnh PNG, `POST /v1/action` nhận một thao tác; mọi request kèm header `Authorization: Bearer <token>`.

Hãy xử lý hàng chờ đề nghị tạm ứng theo quy định trong `/app/files/quy_dinh_tam_ung.pdf`: với mỗi phiếu cần quyết định, mở phiếu (nút Xem) rồi Duyệt hoặc Từ chối với đúng lý do chọn trong danh sách; phiếu nào theo quy định không được xử lý thì giữ nguyên. Danh sách có hai trang. Mỗi phiếu chỉ quyết định một lần.
