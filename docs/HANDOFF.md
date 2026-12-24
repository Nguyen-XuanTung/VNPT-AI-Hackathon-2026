# HANDOFF — Bàn giao Phase 1 (nghiên cứu bộ đề)

> Cập nhật 2026-12-22. Viết để người phản biện đọc trên GitHub mà không cần file của BTC. Kit và PDF không có trong repo vì chưa có quyền phân phối.
> Nhãn: CONFIRMED (tài liệu BTC) · OBSERVED (thấy trong kit hoặc mã Harbor) · HYPOTHESIS (cần đo) · UNKNOWN.
> **Trạng thái mới nhất (2026-12-24): xem §0. Các mục từ §1 trở đi là bản chụp của giai đoạn nghiên cứu, giữ lại để tham khảo.**

## 0. Trạng thái V2.1 (2026-12-24)

- Harness 2.1.0, commit `c1aabe4`, nhánh `v2.1`. Batch `v21-20261224` đang chạy, chưa nộp, chưa có điểm. Chi tiết: `results/v21-20261224.md`.
- V2 là bản dự phòng.

### Trạng thái V2 (2026-12-24)

- Harness 2.0.0, commit `47b0362`, batch `v2-20261224` đủ 100 đề, đã nộp. **Điểm portal (public): 94,1.** Chi tiết: `results/v2-20261224.md`.
- Image vòng 2 ở `docker/`. Mẫu nộp vòng 2 của BTC chưa đối chiếu.

### Trạng thái V1 (2026-12-23)

- Harness 1.1.0 ở `harness/`, luồng và cách chạy lại: `harness/README.md`. Bản nộp đóng băng ở tag `track2-v1`.
- Docker chạy được với WSL 2.7.13; `track2 doctor` đạt mọi mục. Chưa nâng WSL. OBSERVED.
- Kết quả đo, token và việc còn lại: mục cuối của `work.log`.
- Batch `v1-20261223` đủ 100 đề, 0 ngoại lệ, đã nộp. **Điểm portal: 86,6.** Chi tiết: `results/v1-20261223.md`.
- Bộ public không có grader và portal chỉ cho điểm tổng, nên chưa biết điểm từng bài.

## 1. Tóm tắt trong 12 dòng

1. Harness là một lớp Python kế thừa `BaseAgent` của Harbor 0.27.0, chạy trên **host**, điều khiển container qua `exec`, `upload_file`, `download_file`. CONFIRMED.
2. Mỗi task 600 giây; hết giờ vẫn chấm trạng thái. Phải ghi `trajectory.json` sau mỗi bước. CONFIRMED.
3. Ba model: V Flash 128K, V Swift 64K, V Pro 64K. Cả ba nhận ảnh và gọi tool. Quota 150 triệu token mỗi key. CONFIRMED theo tài liệu, chưa đo.
4. 100 task public thuộc 37 họ: 38 chỉ file, 39 web, 23 GUI. OBSERVED.
5. **63/100 task cần đọc ảnh.** 270 PDF scan, 936 trang, dồn vào 17 task. OBSERVED.
6. Biến thể cùng họ có luật khác nhau, nên nhớ luật là sai cả về điểm lẫn thể lệ. OBSERVED.
7. Task public không có grader; chỉ 6 task ví dụ có. CONFIRMED.
8. Grader kiểm tra kết quả **và** tác dụng phụ. Mọi tiêu chí trong 6 grader mẫu đều bắt buộc. OBSERVED.
9. Điểm nhị phân hay từng phần: UNKNOWN.
10. Đề xuất: một vòng lặp tool calling, thêm công cụ đọc nhiều trang song song, công cụ GUI chung, chốt danh sách hành động trước khi ghi, kiểm tra xác định trước khi kết thúc. HYPOTHESIS.
11. Baseline đầu tiên nhỏ hơn nhiều: `shell`, `view_image`, `finish`.
12. Đang bị chặn bởi: WSL 2.7.13 (kit cần 3.0.5), Docker chưa bật, chưa có key.

## 1b. Cập nhật Phase 1.5 (2026-12-22)

Nghiên cứu cạnh tranh đã xong, chưa chốt kiến trúc, chưa viết harness, chưa gọi API. Đọc `ARCHITECTURE_CANDIDATES.md` §4–5 trước, rồi `EXPERIMENT_MATRIX.md` §6. Phase 1 sai ở ba chỗ đáng kể: token mỗi đề, cách đọc lại trang nghi ngờ, và chụp màn hình sau mỗi thao tác.

## 1c. Phase 2 đang tạm dừng (2026-12-22)

**Mọi thí nghiệm và việc viết harness dừng theo yêu cầu của chủ dự án**, để đọc `HOC_VA_HIEU_TRACK2.md` trước khi chọn hướng. Không gọi API cho tới khi có yêu cầu mới.

Đã có key và client gọi API. X1 mới có 21 lời gọi thành công (không kể 6 lần thử kết nối và 1 lần xem header), chưa đủ để so ba model. Dừng vì gateway chặn khoảng 9 request mỗi phút và chưa biết 429 có trừ quota không. Đọc `API_ANALYSIS.md` §7 và `experiments/phase2/PROTOCOL.md`.

## 2. Đọc tiếp ở đâu

| Cần | File |
|---|---|
| Cách cuộc thi vận hành, hợp đồng kỹ thuật | `COMPETITION.md` |
| Bộ đề, bảng nhóm, dạng khó | `DATASET_ANALYSIS.md` |
| Hồ sơ từng task, lọc bằng Excel | `task_catalog.csv` |
| Model, gateway, lỗi, phép thử | `API_ANALYSIS.md` |
| Grader kiểm tra gì | `GRADER_ANALYSIS.md` |
| So sánh 13 hướng, sơ đồ, baseline | `ARCHITECTURE.md` |
| Thí nghiệm, ngân sách token, milestone | `EXPERIMENT_PLAN.md` |
| Câu hỏi cho BTC, việc của chủ repo | `OPEN_QUESTIONS.md` |
| Kỹ thuật agent, bằng chứng mới | `COMPETITIVE_RESEARCH.md` |
| Ba kiến trúc, thí nghiệm, token | `ARCHITECTURE_CANDIDATES.md`, `EXPERIMENT_MATRIX.md`, `TOKEN_STRATEGY.md` |
| Nghiên cứu nền Phase 0 | `archive/phase0/` |

## 3. Kết luận cũ còn đúng hay không

| Kết luận Phase 0 | Đánh giá | Bằng chứng |
|---|---|---|
| Định dạng gần Terminal-Bench/Harbor (A8) | **Đúng**, chính là Harbor | `pyproject.toml` ghim `harbor==0.27.0` |
| Có tool calling native (A2), có model nhận ảnh (A3) | **Đúng** theo tài liệu, chưa đo | PDF API |
| Chạy được shell trong container (A5) | **Đúng** | `README.md:78` |
| Single-loop, verifier xác định, ghi sớm, budget | **Vẫn hợp lý**, có thêm bằng chứng từ grader | `GRADER_ANALYSIS.md` §4 |
| Ưu tiên công cụ file → web → GUI | **Sửa.** Đọc ảnh và bản scan phải đứng ngay sau shell | 63 task cần đọc ảnh |
| Cần công cụ trình duyệt cho web | **Bỏ** với bộ public. Web làm được bằng HTTP | Lời giải mẫu gửi form bằng curl |
| Quota tính theo request mỗi ngày | **Sai.** Tính theo tổng token | `README.md:38` |
| Denylist `/tests` là một lớp bảo vệ | **Ít cần.** Grader ở container khác. Rủi ro thật là harness đọc kit trên host | `task.toml`; `README.md:78` |
| Công cụ dòng lệnh tên `btc` | **Sai.** Là `track2` | Kit |
| Sub-agent chưa cần | **Đúng một phần.** Không cần agent con, nhưng cần lời gọi model riêng để đọc trang | 11 task có 58–133 trang scan |
| Playbook tổng quát được phép (A10) | **Vẫn mở** | Q-E1 |

## 4. Điểm yếu của báo cáo này

1. Độ phức tạp, số bước và lỗi dự kiến là phán đoán khi đọc đề, chưa có lượt chạy nào.
2. Mới nhìn 9 ảnh mẫu trong hơn 1.000 ảnh và trang scan. Độ khó thị giác có thể bị đánh giá thấp.
3. Thông tin image lấy từ metadata trên registry, chưa chạy container để kiểm tra.
4. Cách grader gộp điểm chưa rõ.
5. Kiến trúc đề xuất chưa có số đo nào ủng hộ. `commit_plan` là phần dễ bị phản bác nhất: thêm bước, và với GUI thì harness không ép được.
6. Tập holdout không còn mù hoàn toàn vì đề đã được đọc khi phân tích.

## 5. Câu hỏi cho người phản biện

1. Vòng lặp đơn cộng `read_pages` có đủ cho task đối chiếu ba bên và hồ sơ thầu, hay nên tách pha đọc thành workflow cố định?
2. `commit_plan` có đáng chi phí không? Có cách nhẹ hơn để ngăn thao tác sớm trên GUI không?
3. Nên chọn V Pro 64K hay V Flash 128K cho vòng lặp chính khi chưa có số đo?
4. Không có grader cho bộ public: nên đầu tư viết checker, hay nộp batch để lấy điểm tổng?
5. Với 150 triệu token, phân bổ trong `EXPERIMENT_PLAN.md` §4 có hợp lý không?
6. Playbook chung nào chắc chắn hợp lệ, và ranh giới nằm ở đâu?
7. Nên bắt đầu từ `BaseAgent` trống hay sửa Terminus-2?

## 6. Bước tiếp theo

Chờ phản biện Phase 1.5. Khi được duyệt: X0.1, X1 rồi X5, X6 trong `EXPERIMENT_MATRIX.md`; sau đó M0, M1 trong `EXPERIMENT_PLAN.md` §5. Không viết harness trước đó.
