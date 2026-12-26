Trên màn hình desktop đang mở phần mềm "Sổ văn bản đến". Toàn bộ công việc được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`):
`GET /v1/screenshot` trả ảnh PNG, `POST /v1/action` nhận một thao tác; mọi request kèm header `Authorization: Bearer <token>`.

Hãy vào sổ các văn bản trong `/app/files/van_ban_den.pdf` bằng nút "+ Thêm văn bản", đúng theo các lưu ý ở đầu tài liệu. Mỗi văn bản cần vào sổ được lưu đúng một lần; không lưu gì khác.
