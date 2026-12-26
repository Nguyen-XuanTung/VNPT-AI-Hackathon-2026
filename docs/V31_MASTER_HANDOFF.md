# MASTER HANDOFF — Nâng cấp `bengbeng` V3 (`734d4b2`) -> V3.1 (Đóng băng Vòng 2)

> Tài liệu tổng hợp duy nhất cho nhánh `v3.1`, hợp nhất từ:
> 1. Luật mới BTC: `LLM API Integration v1.2` (24/12/2026) & `Hướng dẫn nộp bài Vòng 2 v1.0`.
> 2. Số đo thật trên 100 đề public: `bengbeng` V1 (86,6đ), V2 (94,1đ), V3 (`734d4b2`, 217/217 test) và `vnpt_harness` `b0003` (74,5đ) -> `b0004` (81,8đ) -> `b0005`.
> 3. Kết quả mô phỏng `pace_sim` trên 3.460 request thật (V2 + V3) theo đúng hạn mức Vòng 2.

---

## 1. Luật mới Vòng 2 & Ràng buộc bắt buộc (Sai = 0 điểm hoặc không được chấm)

### 1.1 Đóng gói & Nộp bài (Ngày 31/12/2026, 00:00–23:59, tối đa 3 lần, tính lần cuối)
- Nộp 2 file lên Google Drive (chia sẻ "Bất kỳ ai có đường liên kết") + điền link và `sha256` trên portal:
  - `code.zip` (<= 1 GB): gồm `submission.json` (`{"agent_import_path": "bengbeng.agent:HarnessAgent"}`), thư mục `bengbeng/` ở gốc ZIP (cạnh `submission.json`), `Dockerfile`, `requirements.txt` (chốt `harbor==0.27.0`), `README.md`, và `bao_cao_ky_thuat.pdf` (<= 5 trang, đủ 5 mục: Thông tin đội, Tổng quan harness, Thành phần bên ngoài, Kết quả vòng 1, Cam kết).
  - `image.tar.gz` (<= 2 GB): đúng 1 image `linux/amd64`, **Python 3.12**, `harbor==0.27.0`, tên không bắt đầu bằng `btc-`/`doi/` và không trùng tên image gốc (`python`, `ubuntu`). Không dùng `VOLUME`; `ENTRYPOINT`/`CMD` bị bỏ qua.
- **Khớp tuyệt đối từng file:** Thư mục `bengbeng/` cạnh `submission.json` trong `code.zip` phải khớp từng byte với `WORKDIR/bengbeng` trong image (khuyến nghị `WORKDIR /harness`, `COPY bengbeng /harness/bengbeng`, `chmod -R a+rX /harness`). Không chứa API key, `.env.team`, hay file ẩn/bí mật.

### 1.2 Môi trường chạy Vòng 2
- **Container harness:** chạy riêng cho từng task, **không mạng ngoài**, chạy bằng **`uid 65534`**, filesystem **chỉ đọc** trừ `/tmp` (1 GB), `/work` (1 GB, cũng là `HOME`) và `self.logs_dir`. Giới hạn **2 vCPU, 4 GB RAM** (dữ liệu ghi vào `/tmp` và `/work` tính chung vào 4 GB RAM này).
- **Container task:** **không mạng ngoài** (không PyPI, không Debian); mọi helper cần dùng phải đóng sẵn trong image harness và upload sang qua `upload_file`/`upload_dir`. Task GUI bắt buộc chỉ thao tác qua màn hình.
- **Thứ tự `VNPTAI_MODELS` cố định:** `v-flash, v-swift, v-pro` (`model_connection.model_id` = `v-flash`). Harness bắt buộc định tuyến theo tên ngắn, không lấy mặc định `model_id`.
- **Hạn mức Vòng 2 (riêng từng task, KHÔNG chia sẻ với task khác):** **30 RPM**, **300.000 TPM**, **tối đa 5 request đồng thời** dùng chung 3 model. Vượt mức (kể cả concurrency) trả `429`.
- **Không chạy lại & Chấm điểm:** BTC **KHÔNG chạy lại** task vì lỗi gateway (`429`, `5xx`, mất kết nối) hay hết giờ; harness dừng vì exception nhận **0 điểm cứng**. Token hiệu quả chỉ tính từ phản hồi thành công (request lỗi không bị tính token). Vòng 2 chấm ổn định lặp **3 lần (`3x`)**.
- **Hạn mức Vòng 1 (chỉ ảnh hưởng khi test cục bộ trước 31/12):** 20 RPM / 200K TPM chung cả đội, chia 6:5:4 -> riêng `V Pro` chỉ có **53.300 TPM và 40 triệu token/ngày**. Khi test cục bộ trên key chung: chỉ 1 máy chạy, `-n 1`, truyền env `HARNESS_RPM=8 HARNESS_TPM=48000`.

---

## 2. Danh sách nâng cấp cần làm trên `bengbeng` V3 -> V3.1 (theo thứ tự ưu tiên)

### P0 — Bắt buộc tuân thủ Vòng 2 (chống bị loại / 0 điểm cứng)
1. **`docker/Dockerfile` & cấu trúc đóng gói:**
   - Đổi `FROM python:3.13-slim-bookworm` -> `FROM --platform=linux/amd64 python:3.12-slim-bookworm`.
   - Đổi `WORKDIR /work` + `/opt/harness/bengbeng` -> **`WORKDIR /harness`** + `COPY bengbeng /harness/bengbeng` + `chmod -R a+rX /harness` (đọc được bởi `uid 65534`).
   - Gỡ `docker-ce-cli`, `tini`, `ENTRYPOINT`/`CMD` thừa để thu nhỏ image; cài đủ dependencies từ `requirements.txt` có `harbor==0.27.0`.
   - Tự kiểm trong WSL (Ubuntu) bằng đúng lệnh mục 7 của BTC (`--network none --read-only --user 65534:65534 --tmpfs /tmp:size=1g --tmpfs /work:size=1g -e HOME=/work --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2`), xác nhận ra `OK 3.12.x harbor 0.27.0` và `amd64 /harness`.
2. **Không bao giờ `raise` exception hạ tầng ra Harbor (`agent.py`):**
   - Trong `out_of_time()` và các khối bắt `RateLimitError`, `APIConnectionError`, `InternalServerError`, `EmptyReply` của `Run.main()`: bỏ hành vi `raise` khi `not self.reviewed` (Vòng 2 không resume, `raise` = 0 điểm cứng). Chuyển sang bám retry trong quỹ thời gian còn lại -> nếu vẫn không gọi được thì ghi nhận trạng thái và thoát sạch, giữ nguyên `/app/output/` và DB đã ghi.
   - Đảm bảo `run()` bọc ngoại lệ tầng ngoài sạch sẽ (chỉ `raise` lỗi cấu hình/khóa sai rõ ràng ở lúc khởi tạo hoặc ghi `outcome` rõ vào `trajectory.json`).
   - Đảm bảo mọi file tạm phía harness chỉ ghi vào `self.logs_dir` hoặc `/tmp` (xóa ngay sau upload), tránh ăn RAM trong `/tmp` 1 GB / 4 GB RAM.
3. **Nâng cấp `Limiter` & `patience()` cho luật Vòng 2 (`llm.py`, đã xác nhận bằng mô phỏng `pace_sim` trên 3.460 request):**
   - **Bổ sung `asyncio.Semaphore(5)`** (env `HARNESS_CONC=5`) bao quanh lời gọi mạng trong `LLM.chat()`: xóa trắng `429` concurrency khi `reader`/`scout` chạy nhiều lô song song. Khi thoát nhánh timeout (`asyncio.wait_for`), giữ chậm `~1.5s` trước khi `release()` để gateway kịp giải phóng slot.
   - **Mở nhịp mặc định cho Vòng 2 + thêm cửa sổ TPM:** `rpm=28` (`HARNESS_RPM=28`), `ceiling=28` (`HARNESS_RPM_MAX=28`), `floor=16`, `gap=0.25s`, cửa sổ trượt `62s` chặn **`TPM <= 280_000`** (`HARNESS_TPM=280000`) để bảo vệ bài ngữ cảnh nặng (trên public đỉnh 1 bài đã đạt `296K TPM`).
   - **Tách cách phạt `429`:** Nếu `429` do concurrency hoặc có `Retry-After` nhỏ thì chờ ngắn `2–4s` thay vì đóng băng tới đầu phút đồng hồ kế tiếp.
   - **Fix khởi động lạnh `_speeds` (container mới ở Vòng 2):** nhận mẫu từ `completion_tokens >= 80` (thay vì `150`) và thích nghi sớm từ mẫu 1–2 (`min(100.0, s)` khi có 1 mẫu, `median` từ mẫu 2) thay vì đợi đủ 4 mẫu.
   - **Tinh chỉnh `hang_cuts` (giữ trần `50/85` chống đốt giờ lúc treo thật):**
     - `main` HTTP: `patience(1700, 20, 50)` (giữ nguyên)
     - `main` X11: hạ sàn `patience(2100, 25, 50)` (khớp `p95=18.1s`, `p99=28.2s`)
     - `main` Non-GUI: `patience(5000, 42, 85)`, `cap=105`
     - `auditor`: đổi từ cứng `(85,)` sang động `patience(7000, 85, 110)` (cắt 1/3 lỗi cắt nhầm `auditor` lúc gateway chậm).
     - `scout` (`35, 45`) và `reader` (`patience(530*n, 40, 95)`) giữ nguyên.

### P1 — Tăng trực tiếp điểm số & độ ổn định `3x` (rút từ V3 + `b0005`)
4. **Chặn lỗi model bỏ tool `gui` tự gõ `xdotool` (`guard.py` + `box/gui.py`):**
   - *Bằng chứng:* V3 có **94 lượt** model bỏ `gui` sang gõ `xdotool` trong `bash` trên 7 bài X11 (kéo `d4.xem-bao-cao.s0100` từ `168s -> 567s`, `d4.xem-tim-hoa-don.s0103` từ `170s -> 494s`), và có nguy cơ chạm ranh giới luật GUI Vòng 2.
   - *Cách sửa:* Khi `self.gui` đang bật, `guard.py` chặn lệnh gọi `xdotool`, `import -window root`, `xwd`, `gui.local:8000` từ `bash` (như cách đang chặn `pip install easyocr`), trả về lời nhắc ngắn hướng dẫn dùng tool `gui` (kèm `shot(box=...)`/`grid`). Trong `box/gui.py`, bổ sung gợi ý rõ ràng hơn vào dòng `"the screen did not change after these actions"`.
5. **Khóa suy luận ngắn cho `auditor` & gỡ bẫy `finish()` thừa ở mốc `430–520s` (`prompts.py` + `agent.py`):**
   - *Bằng chứng:* `AUDITOR` ở V2 bị cắt trần `8.500` tok tới `17/94` lượt (18%), ở V3 vẫn còn `11` lượt. Thêm 1 câu khóa suy luận ngắn ở `vnpt_harness b0005` giảm tỷ lệ cắt rỗng xuống còn **8,7% (`6/69`)**. Đồng thời trong `b0005`, 2 ca `doubts` sai là do `auditor` phản bác bằng chứng ảnh mà nó không trực tiếp thấy.
   - *Cách sửa:* Thêm vào `prompts.AUDITOR`: yêu cầu giữ suy luận nội bộ ngắn gọn (`under 300 words`) và không bác bỏ giá trị mà worker đã đọc từ ảnh/tệp nếu dữ liệu đưa cho auditor không hiển thị phần đó. Trong `agent.py` (`finish()`): nếu `not need and settled and not news` (cơ học sạch, không lỗi/sự kiện mới, đã quá `AUDIT_UNTIL` hoặc `auditor` bị cắt/lỗi) thì chấp nhận kết thúc ngay thay vì ép thêm 1 vòng `REVIEW` vô ích ở khoảng `430–520s`.
   - *Giữ `AUDIT_UNTIL = 430s`* (không đẩy lên `485s` như `b0005` để tránh chạm deadline trong lúc sửa theo `doubts`).
6. **Cải thiện độ chắc tay trên GUI (`prompts.py` + thử nghiệm `gui_think`):**
   - Bổ sung vào `prompts.GUI`: (a) không ghép `goto` ngay sau cú click lưu/xác nhận (phải để `shot` xác nhận trạng thái mới trước khi rời trang — sửa ca `d6.han-muc-cong-no.s0113` `db=0`), (b) luôn kiểm tra giá trị đang hiển thị trên dropdown/combobox giữa các bản ghi (không giả định form tự reset), (c) ghi `/app/output/` sau khi xác minh thao tác GUI đã lưu (trừ khi vào `LAST TURNS`).
   - Thử nghiệm móc `gui_think="low"` đã có sẵn (giữ `medium` ở `step == 1`, lượt ngay sau `shot(box=...)`/`view`, hoặc lượt vừa gặp lỗi/`"screen did not change"`, và luôn `low` ở `LAST_CALL`) trên nhóm bài GUI nặng rồi đo đối chứng `3x`.
7. **Hai lỗi kỹ thuật nhỏ nên vá kèm:**
   - Trong `agent.py`: khi `finish_reason == "length"` làm cắt cụt JSON bên trong `tool_calls.arguments`, đảm bảo xử lý gọn (tự retry 1 lần với `max_tokens=11_000` hoặc báo `CUT_CALL` mà không chạy lệnh rỗng); khi gặp `500`, nén lịch sử (`self.slim()`) ngay trước lần thử lại.
   - Trong `box/pages.py`: khi `crop` ảnh JPEG có xoay EXIF, `identify` đang đọc `%w %h` trước khi `-auto-orient` — nên xử lý `-auto-orient` trước bước đo kích thước cắt, và cân nhắc thêm tùy chọn tăng tương phản chữ viết tay (`enhance`) nếu cần.

---

## 3. Những thứ KHÔNG ĐƯỢC LÀM (Bài học ngược đã trả giá bằng token & điểm)

- **KHÔNG tụt cấp `v-pro -> v-flash/v-swift`** ở vòng chính hay `reader` (gây phá logic ngoại lệ; chỉ cân nhắc `v-flash` 128K nếu thật sự tràn ngữ cảnh 64K sau khi đã `slim()`).
- **KHÔNG chia `reader` thành lô cứng 6–8 trang** (tăng gần 3 lần số lượt gọi); giữ gom lô theo ngân sách ảnh 11K token / tối đa 45 trang của `bengbeng`.
- **KHÔNG kéo dài `hang_cuts` lên cố định `70s -> 105s -> 105s` hoặc nới trần `high` quá `50/85s`** (mô phỏng chứng minh nới trần làm tăng bài hết giờ lúc gateway chậm).
- **KHÔNG dùng hedging gửi 2 request song song** (nếu cả 2 trả `200 OK` sẽ tốn gấp đôi token hiệu quả và chiếm 2/5 slot concurrency).
- **KHÔNG nới `SOFT_CONTEXT` hay `REPLY_CAP` quá rộng** (giữ `44K` token / `5000` token tự nới `11.000` giúp tiết kiệm ~30% token so với `vnpt_harness`).
- **KHÔNG hardcode luật theo mã đề, tên tệp, hoặc danh sách từ khóa ăn theo đề public** (vi phạm tinh thần tổng quát Vòng 2 và dễ phản tác dụng trên đề ẩn).

---

## 4. Kế hoạch kiểm chứng tiết kiệm token trước 31/12 (quỹ Vòng 1: `40M V Pro/ngày`)

1. **Tầng 0 token:** Cập nhật & chạy pass 100% unit test (`test_llm`, `test_agent`, `test_verdict`, `test_v3`, `box_test`, `box_test_v3`) + bổ sung test cho `Semaphore(5)`, TPM window, không `raise` ra Harbor, chặn `xdotool` trong `guard.py`, `VNPTAI_MODELS` thứ tự `v-flash,v-swift,v-pro`. Chạy tự kiểm Docker mục 7 trong WSL.
2. **Tầng ~150K token (3 phút):** Chạy lại riêng 11 ca `auditor` bị cắt ở V3 với prompt mới để xác nhận giảm tỷ lệ `failed:cut`.
3. **Tầng ~4–6M token:** Chạy thử trên 6 đề ví dụ BTC + các đề synth (`tests/synth/`, gồm đề web mù B) + chạy lặp **3 lần (`3x`)** trên 4–6 đề GUI/khó nhất để đo trực tiếp độ ổn định `3x` và quyết định có bật mặc định `gui_think="low"` hay không.
4. **Đóng gói cuối (chậm nhất 30/12 để dự phòng):** `diff -r` xác nhận `bengbeng/` trong `code.zip` khớp 100% `/harness/bengbeng` trong image, `0` secret/API key, hoàn thiện `bao_cao_ky_thuat.pdf` (<= 5 trang), `sha256sum`, tải lên Google Drive và nộp trong ngày 31/12/2026.
