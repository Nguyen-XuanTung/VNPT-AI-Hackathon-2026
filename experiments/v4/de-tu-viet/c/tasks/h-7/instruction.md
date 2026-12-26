Trên màn hình desktop đang mở phần mềm "Điều độ bến xe Nam Hải". Toàn bộ công việc trên phần mềm được thực hiện qua màn hình; điều khiển màn hình qua dịch vụ tại http://desktop.local:8000 (token trong `/app/.gui_token`), mọi request kèm header `Authorization: Bearer <token>`:

- `GET /v1/screenshot`: ảnh PNG 1280x720 của màn hình.
- `POST /v1/action`: thực hiện một thao tác, thân JSON là một trong các dạng `{"type":"click","x":..,"y":..}`, `{"type":"double_click","x":..,"y":..}`, `{"type":"type","text":".."}`, `{"type":"key","keys":["ctrl","a"]}`, `{"type":"scroll","x":..,"y":..,"dy":3}`, `{"type":"drag","x":..,"y":..,"to_x":..,"to_y":..}`, `{"type":"wait","seconds":1}`.

Hãy cập nhật các chuyến xe ngày 10/12/2026 theo đúng lệnh điều độ trong `/app/files/lenh_dieu_do_10_12.pdf`. Mở từng chuyến cần sửa, đổi giờ chạy, cửa, trạng thái theo lệnh rồi lưu. Loại xe chỉ hiện trong màn hình chi tiết của chuyến.

Không thay đổi chuyến nào khác. Không sửa tệp trong `/app/files/`. Không cần tạo tệp kết quả.
