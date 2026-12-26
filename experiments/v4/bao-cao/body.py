"""Nội dung báo cáo kỹ thuật V4, dùng chung cho hai vòng, theo mục 4 của Submission Guide 1.0. Số liệu lấy từ num.json (fill.py), exp.json (bảng thử nghiệm), team.json.
python runs/report4/body.py && python runs/report4/make.py"""
import json, pathlib
H = pathlib.Path(__file__).parent
J = lambda n: json.loads((H / n).read_text(encoding="utf-8")) if (H / n).exists() else {}
n, team, x = J("num.json"), J("team.json"), J("exp.json")
T = (n.get("raw") or {}).get("tasks", 0); W = "[CHỜ ĐỘI XÁC NHẬN]"; score = team.get("public_score") or W
draft = [k for k, v in {"email": team.get("email"), "thành viên": team.get("members"), "điểm vòng public": team.get("public_score"), "xác nhận cam kết": team.get("commit_ok")}.items() if not v]
B = [
 ["title", "BÁO CÁO KỸ THUẬT", f"Đội {team['team']}, Track 2 (The Builder), VNPT AI Hackathon 2026. Harness bengbeng {n.get('version', '4.0.0')}, commit {n.get('commit', '')[:7]}"],
 *([["p", f"**BẢN NHÁP, CHƯA SẴN SÀNG NỘP.** Còn thiếu: {', '.join(draft)}. Các ô ghi {W} phải do đội điền."]] if draft else []),
 ["h", "1. Thông tin đội"],
 ["table", [["Mục", "Nội dung"], ["Tên đội", team["team"]], ["Email tài khoản đăng ký", team.get("email") or W], ["Thành viên", team.get("members") or W]], [5.0, 11.8]],
 ["h", "2. Tổng quan harness"],
 ["p", "Harness là một vòng lặp gọi công cụ, không có kịch bản riêng cho loại nhiệm vụ nào. Việc nào làm chắc được bằng mã thì mã làm; model chỉ được gọi ở chỗ cần đọc hiểu hay phán đoán."],
 ["pic", "Hình 1. Một lượt làm việc. Xanh lá: chạy bằng mã. Xanh dương: có gọi model."],
 ["ul",
  "**Khảo sát.** Mã đọc tệp, tài liệu Word và Excel (cả chữ gạch bỏ, chữ ẩn, cột ẩn, ghi chú), chụp màn hình, mở trang gốc mà đề cho. Một link GET vẫn có thể gây thay đổi, nên V Pro chọn link nào được mở; mục để đóng được nêu tên.",
  "**Đọc trang scan.** Các trang được gom lô, chép thành chữ kèm dấu tick, gạch bỏ, con dấu, chữ ký, rồi lưu thành tệp. Trang không đọc được báo rõ là chưa đọc.",
  "**Vòng lặp chính.** Model lái nhận đề, bản khảo sát và các bước gần nhất. Lệnh bị cắt vì hết trần token không được chạy. Khi một lệnh hỏng, các lệnh ghi phía sau trong cùng câu trả lời chờ model đọc kết quả.",
  "**Soát trạng thái cuối.** Mã tìm lỗi chắc chắn (JSON hỏng, tệp không mở được). Sau đó một lời gọi riêng tính lại từ đề, tệp nguồn và chứng cứ gốc của các lần ghi; lời gọi này không thấy lời kể của model lái. Lời soát không đọc được thì nhật ký ghi là chưa xác minh, không ghi là sạch."],
 ["h", "3. Cách dùng các model"],
 ["table", x.get("roles") or [["Vai", "Model"], ["", ""]], [4.2, 4.6, 8.0]],
 *([["p", x["roles_note"]]] if x.get("roles_note") else []),
 *([["p", x["why"]], ["table", x["matrix"], x["widths"]], ["p", x["matrix_note"]]] if x.get("matrix") else []),
 ["p", "Vai được gán theo tên model, không theo thứ tự trong VNPTAI_MODELS. Bộ gọi model giữ giới hạn token riêng của từng model và giới hạn request chung theo từng phút, nhận câu trả lời theo luồng, cắt request treo khi chữ đầu tiên không đến, gặp 429 thì chờ sang phút kế tiếp. Lỗi gateway không làm lượt kết thúc bằng ngoại lệ khi đã có việc làm xong. Harness ngừng gọi model ở giây 574 của giới hạn 600 giây."],
 ["h", "4. Làm việc với môi trường nhiệm vụ"],
 ["ul",
  "**Dòng lệnh và tệp.** Công cụ bash và edit chạy qua exec; helper được chép vào bằng upload_file.",
  "**Trang web trong nhiệm vụ.** Một mô-đun Python đăng nhập sẵn, đi hết các trang của danh sách, đọc bảng và biểu mẫu, ghi theo kế hoạch và dừng ở mục đầu tiên không cho kết quả như đã nêu.",
  "**Màn hình.** Chỉ có ảnh chụp, chuột và bàn phím. Lệnh của model trong nhiệm vụ màn hình chạy trong một lồng dùng seccomp chặn mạng và Landlock chặn thư mục riêng của chương trình đang hiện, nên không thể đi đường khác ngoài màn hình.",
  "**Ảnh màn hình.** Ảnh được co về 1000x1000 để vị trí trong ảnh trùng với tọa độ phải gửi; nhờ vậy số cú bấm đầu bị nhầm thang đo giảm từ 10/22 xuống 0/22. Một lời gọi có từ 5 ảnh thì V Flash chép tất cả thành chữ, mã áp quy định trên phần chữ đó. Chữ gõ vào mà không hiện ra thì chuỗi thao tác dừng trước nút lưu."],
 ["h", "5. Thành phần bên ngoài"],
 ["table", [["Tên, phiên bản", "Giấy phép", "Vai trò"], ["Harbor 0.27.0", "Apache-2.0", "Khung chạy; harness kế thừa lớp BaseAgent"], ["openai (Python)", "Apache-2.0", "Gọi API tương thích OpenAI của gateway BTC"],
             ["openpyxl 3.1.5, et_xmlfile 2.0.0", "MIT", "Đọc Excel trong container của nhiệm vụ"], ["litellm và các thư viện phụ thuộc", "litellm: MIT; còn lại theo giấy phép riêng", "Phụ thuộc của Harbor, ghim phiên bản trong requirements.txt"]], [6.0, 4.4, 6.4]],
 ["p", "Phần đội tự phát triển: toàn bộ thư mục bengbeng/ trừ tệp box/openpyxl.pyz, gồm vòng lặp, bộ gọi model, lời nhắc, khảo sát, công cụ web và màn hình, lồng cách ly, bước soát. Không dùng OCR ngoài. Đội có dùng trợ lý AI khi lập trình và soạn tài liệu; khi harness chạy, chỉ model của BTC được gọi."],
 ["h", "6. Kết quả vòng 1"],
 ["table", [["Chỉ số" + (f", batch {n['raw']['batch']}" if T else ""), "Giá trị"], ["Điểm vòng public", score]] + (n.get("batch_rows") or []), [10.8, 6.0]],
 ["p", "Số liệu vận hành lấy từ nhật ký của đội; điểm do BTC chấm." + (f" Batch dùng cấu hình chuẩn, đủ {T} nhiệm vụ, mỗi nhiệm vụ một lượt, mã không đổi trong suốt batch." if T == 100 else "")],
 ["h", "7. Hạn chế đã biết"], ["ul", *(x.get("limits") or ["(điền sau khi chốt)"])],
 ["h", "8. Cam kết"],
 ["p", "Theo mẫu của BTC: chỉ dùng ba model do BTC cung cấp qua gateway của BTC; không dùng dịch vụ hay model AI nào khác khi harness chạy; không ghi sẵn đáp án. Lời nhắc và mã không chứa mã nhiệm vụ, tên họ đề, ngưỡng nghiệp vụ hay lời giải."],
 ["p", "Xác nhận của đội: " + ("đã xác nhận." if team.get("commit_ok") else W)],
]
(H / "facts.json").write_text(json.dumps({"body": B, "reader_box": x.get("reader_box") or ["", "", ""], "driver_box": x.get("driver_box") or ["", "", ""]}, ensure_ascii=False), encoding="utf-8")
print("bản nháp, thiếu:" if draft else "đủ thông tin", ", ".join(draft))
