# BengBeng: VNPT AI Hackathon 2026, Track 2 (The Builder)

Harness điều khiển ba model VNPT AI tự làm nhiệm vụ văn phòng và CNTT tiếng Việt, mỗi nhiệm vụ trong một container Docker riêng, tối đa 10 phút. Bộ chấm xét trạng thái thật của môi trường, không xét lời agent nói.

Nhánh `v4` chứa toàn bộ V4: mã, phép thử, đề tự viết, số liệu từng lượt chạy, công cụ đo và nhật ký làm việc. Trang này viết để người khác trong đội đọc và nghiên cứu lại từ đầu.

> Repo đang ở chế độ công khai trên GitHub. Không đưa khóa, dữ liệu đề của BTC, trajectory, ZIP nộp hay Docker image lên đây.

## 1. Đọc trước: V4 đang ở đâu

Cập nhật 26/12/2026, 16:30.

- **Batch `v4-20261226` đang dừng ở 73/100 đề**, chờ chủ dự án cho chạy tiếp. Chưa nộp, chưa có điểm. Không ai tự `resume` batch này.
- **V4 chưa giải được bài toán V Pro của đội.** Cả batch ước tốn khoảng 20 triệu token V Pro. Hạn mức là 40 triệu mỗi ngày cho cả đội, chia bốn người là 10 triệu. Mục 3 và 4 nói vì sao và còn đường nào.
- **Mã đã đóng băng** ở `4e4e9f2` (tag cục bộ `track2-v4.0.0`). Các commit sau đó trên nhánh này chỉ thêm tài liệu và số liệu.

| Phiên bản | Commit | Điểm portal | Hoàn thành | V Pro cả batch | Chi tiết |
|---|---|---:|---:|---:|---|
| **V4** (4.0.0) | `4e4e9f2` | chưa nộp | 73 / 100, 2 hết giờ | 12,7 triệu cho 73 đề, ước 19,8 triệu cho 100 | trang này |
| V3 (3.0.0) | `734d4b2` | 93,8 (chủ dự án báo) | 100 / 100, 4 hết giờ | 22,9 triệu | [results/v3-20261225.md](results/v3-20261225.md) |
| V2.1 (2.1.0) | `c1aabe4` | không nộp | dừng ở 64 / 100 | | [results/v21-20261224.md](results/v21-20261224.md) |
| V2 (2.0.0) | `47b0362` | **94,1** | 100 / 100, 3 hết giờ | 20,0 triệu | [results/v2-20261224.md](results/v2-20261224.md) |
| V1 (1.1.0) | `b2d8aac` | 86,6 | 100 / 100, 12 hết giờ | 19,1 triệu | [results/v1-20261223.md](results/v1-20261223.md) |

V Pro ở bảng này là token gateway đã xác nhận, chưa cộng phần ước lượng cho request hỏng (V4: khoảng 1,1 triệu cho 73 đề, gồm cả ba model).

## 2. Ràng buộc của BTC phải nhớ

| | V Flash | V Swift | V Pro |
|---|---:|---:|---:|
| Token mỗi ngày, cả đội | 60 triệu | 50 triệu | 40 triệu |
| **Chia bốn người, mỗi ngày** | **15 triệu** | **12,5 triệu** | **10 triệu** |
| Token mỗi phút, vòng 1 | 80.000 | 66.700 | 53.300 |
| Token mỗi phút, vòng 2 | 120.000 | 100.000 | 80.000 |
| Hệ số quy đổi khi chấm hiệu quả | 1 | 2 | 4 |

- Cả ba model chung 20 request mỗi phút ở vòng 1, 30 ở vòng 2. Hạn mức ngày đặt lại lúc 00:00.
- Điểm vòng 2: độ chính xác 70, đúng cả ba lượt 20, hiệu quả token 10.
- **Hạn mức phút còn chặt hơn hạn mức ngày.** Batch V4 chạy từng đề một đã dùng trung bình 45.000 token V Pro mỗi phút, tức khoảng 85% hạn mức phút của cả đội. Hai người chạy batch A+ cùng lúc là chạm trần, dù hạn mức ngày còn.
- Hạn: vòng 1 đóng 23:59 ngày 30/12/2026. Vòng 2 chỉ nhận trong ngày 31/12, tối đa ba lần, lấy lần cuối.

Nguồn: FAQ Track 2 ngày 25/12, API Integration v1.2, Submission Guide vòng 2 bản 1.0.

## 3. V Pro đi đâu hết

Đo trên 73 đề đã xong. Bảng từng đề: [results/v4-20261226-tung-de.csv](results/v4-20261226-tung-de.csv).

| Vai của V Pro | Token | Tỷ lệ |
|---|---:|---:|
| **Lái vòng lặp, phần đọc vào** | 11,11 triệu | **87%** |
| Lái vòng lặp, phần sinh ra | 0,75 triệu | 6% |
| Soát bài cuối | 0,77 triệu | 6% |
| Chọn link, đọc ảnh dự phòng | 0,07 triệu | dưới 1% |

Trong cùng 73 đề đó, V Swift chỉ dùng 0,05 triệu và V Flash 0,37 triệu. Phần lớn hạn mức của hai model này bỏ không.

**Bốn điều rút ra**

1. **A+ chuyển nhầm phần nhỏ.** V4 giao việc đọc ảnh cho V Flash, nhưng ở V3 việc đó chỉ chiếm 1,9% V Pro. Vì vậy trên cùng 73 đề V4 chỉ giảm 14% V Pro so với V3, hơn nửa phần giảm nằm ở nhóm d4 (scan, hóa đơn), khoảng một phần ba ở d1.
2. **Tiền nằm ở việc gửi lại ngữ cảnh.** Mỗi đề có khoảng 11 lời gọi lái, mỗi lời gọi đọc lại khoảng 13.000 token. Riêng phần luôn lặp lại (lời nhắc, đề, khảo sát) chiếm 42% đầu vào của vai lái. Bớt một lời gọi là bớt khoảng 14.000 token.
3. **Giao đề dễ cho model rẻ không cứu được.** 33 trong 73 đề dùng dưới 100.000 token V Pro, nhưng cộng lại chỉ là 14% tổng. Mười đề nặng nhất chiếm 38%.
4. **Thử nghiệm cũng tốn không kém batch.** Ngày 26/12 các lượt thử dùng 18,1 triệu V Pro, batch dùng 12,7 triệu.

| Nhóm | Số đề | V Pro mỗi đề, V4 | V Pro mỗi đề, V3, cùng đề | Giây mỗi đề, V4 |
|---|---:|---:|---:|---:|
| d1 | 17 | 200.600 | 240.900 | 240 |
| d2 | 17 | 131.300 | 133.900 | 171 |
| d3 | 17 | 190.900 | 192.900 | 221 |
| d4 | 16 | 92.900 | 164.900 | 125 |
| d5 | 6 | 388.600 | 405.300 | 469 |
| d5 còn lại, d6 | 27 | chưa chạy | 303.900 | |

**Vì sao đi lệch.** V4 chọn cấu hình theo độ đúng và token quy đổi (F + 2S + 4P), vì đó là cách BTC chấm. Hạn mức V Pro mỗi ngày của bốn người không nằm trong tiêu chí chọn. Đây là thiếu sót của thiết kế, không phải do gateway.

## 4. Đường về 10 triệu V Pro

Phần này để nghiên cứu lại. **Đã đo** là số từ lượt chạy thật, **tính từ nhật ký** là phép cộng trên log có sẵn, **chưa thử** là giả thuyết.

### 4.1. Cấu hình đã thử, nhìn theo V Pro

Bảng đầy đủ 113 lượt: [results/v4-thu-nghiem.csv](results/v4-thu-nghiem.csv). Đã đo. Mốc so là A+, cấu hình đang dùng: V Pro lái và soát, V Flash đọc ảnh. Mỗi dòng chỉ tính những đề mà cả hai cùng chạy.

| Cấu hình | Số đề | Đạt: cấu hình / A+ | V Pro mỗi đề: cấu hình / A+ | V Pro so với A+ |
|---|---:|---:|---:|---:|
| B: V Pro làm hết | 3 | 100% / 100% | 209.000 / 235.000 | −11% |
| **D: V Pro mở đầu 2 bước, V Swift lái tiếp, V Pro cứu và soát** | 12 | 75% / 94% | 96.600 / 150.400 | **−36%** |
| E: V Pro lập danh sách, V Swift bấm màn hình | 3 | 100% / 96% | 212.000 / 206.000 | +3% |
| V Swift lái một mình | 3 | 0% / 100% | 0 | −100% |
| V Flash lái một mình | 2 | 0% / 100% | 0 | −100% |

"Đạt" là tỷ lệ lượt được đúng 1,0 điểm, trung bình theo đề. Mẫu nhỏ, đừng đọc các tỷ lệ này như điểm thi.

**D đáng xem lại.** Lúc chọn, D bị loại vì token quy đổi chỉ rẻ hơn khoảng 8% mà sai nhiều hơn. Nhìn theo V Pro thì nó giảm 36%, và bằng chứng về độ sai chưa chắc:

- D trượt 3 trong 12 đề, gần như mỗi đề chỉ chạy một lượt: `d1.tra-cuu-doanh-so.s0001`, `f-3`, `x-1`.
- Hai trong ba đề đó A+ cũng không ổn định: `d1` đạt 3/4 lượt, `x-1` đạt 7/13. Chỉ `f-3` là A+ đạt 3/3 còn D trượt.
- Chiều ngược lại: khi chạy cùng một mã trên sáu đề đầu, A+ đạt 6/6 còn D đạt 4/6. Lỗi của D là loại nguy hiểm, V Swift báo "đã lưu" khi chưa lưu, hoặc tự kết luận kết quả sai là đúng.
- D chưa được chạy lại sau các bản sửa màn hình và ô ký (mục 5).

Áp tỷ lệ −36% vào batch thì D cũng còn khoảng 12,7 triệu V Pro. **Riêng D chưa đủ về 10 triệu.**

### 4.2. V Pro ít nhất có thể là bao nhiêu

Tính từ nhật ký: giả sử V Pro chỉ lái vài bước đầu, vẫn chọn link và soát, phần còn lại do model khác làm và không phải gọi V Pro cứu lần nào.

| V Pro lái | 73 đề V4 | Cả 100 đề, theo nhật ký V3 |
|---|---:|---:|
| 1 bước đầu | 1,3 triệu | 1,8 triệu |
| 2 bước đầu | 2,1 triệu | 2,8 triệu |
| 4 bước đầu | 3,9 triệu | 5,4 triệu |
| 6 bước đầu | 5,3 triệu | 8,1 triệu |
| Tất cả (A+) | 12,7 triệu | ước 19,8 triệu |

Vậy 10 triệu là khả thi về số học. Câu hỏi là model lái tiếp có làm đúng không, và V Pro phải quay lại cứu bao nhiêu lần.

### 4.3. Hướng nên thử, chưa thử hướng nào

1. **Trần cứng 100.000 token V Pro mỗi đề.** 100 đề thì không bao giờ quá 10 triệu. 33/73 đề đã ở dưới mức này nên không đổi gì. Khi gần chạm trần, giữ lại phần cho bước soát và chuyển người lái sang V Swift. Harness hiện chỉ có trần cho cả tiến trình (`HARNESS_TOKEN_CAP`), chưa có trần theo model và theo đề.
2. **Cắt phần lặp lại.** 42% đầu vào của vai lái là phần cố định. Sau vài bước chỉ giữ lại đề và một bản tóm tắt sự kiện, phần khảo sát để ở tệp. Rủi ro: V4 từng cắt trí nhớ quá tay và sinh lỗi sai âm thầm (mục 5, "Trí nhớ").
3. **Bớt số lời gọi bằng mã.** Gộp nhiều thao tác vào một lời gọi đã có tác dụng: `x-1` giảm từ 28 xuống 16 lời gọi màn hình, `g-1` đọc 13 phiếu trong 2 lời gọi. Ứng viên tiếp theo: bảng quyết định bằng Python, ghi hàng loạt bằng `write_each`.
4. **D cộng kiểm tra bằng mã.** Lỗi chính của V Swift là báo xong khi chưa xong. Mã có thể tự đọc lại trạng thái sau mỗi lần ghi (web: mở lại bản ghi; màn hình: chụp lại dòng vừa lưu) rồi mới cho đi tiếp, thay vì tin lời model.
5. **V Pro chỉ xử lý ngoại lệ.** V Flash và V Swift trích dữ kiện, Python áp quy định, V Pro chỉ xem các bản ghi mâu thuẫn hoặc sát ngưỡng.

**Cách đo đỡ tốn.** Dùng 18 đề tự viết có bộ chấm (mục 7), chạy xen kẽ hai cấu hình trong cùng giờ, mỗi đề ít nhất ba lượt. Đặt trước hai tiêu chí: V Pro mỗi đề và số đề đúng cả ba lượt. Báo đội trước khi chạy vì chung một khóa.

## 5. V4 đã làm những gì

63 commit so với `main`, gồm cả V2 tới V3; phần riêng của V4 bắt đầu từ `3dba410`. Mỗi dòng dưới đây đều có phép thử đi kèm.

**Gateway và thời gian**

- Giới hạn riêng từng model theo phút đồng hồ, nhận câu trả lời theo luồng, cắt request treo ngay khi chữ đầu tiên không tới (`3dba410`, `69b8d2a`).
- Sau lời gọi thành công đầu tiên, không lỗi gateway nào làm lượt kết thúc bằng ngoại lệ. Chờ đường mạng thông rồi mới cho đồng hồ của đề chạy (`7e8252a`).
- Đo được gateway giữ mỗi request 1 tới 13 giây trước chữ đầu tiên, tùy giờ. Phần chờ này ở phía máy chủ, kết nối của máy chỉ mất 0,1 giây.

**Đọc scan và chữ ký**

- V Flash đọc chữ, số, ô gạch bỏ ngang V Pro.
- V Flash hay chép ô ký trống thành đã ký: chỉ thấy 21/38 ô trống. Thêm bước hỏi hẹp cho V Swift: thấy 57/60 ô trống và đúng 120/120 ô có ký (`86e4fd6`). Đề `h-4` từ 0,46 lên 1,0.

**Màn hình**

- Co ảnh về 1000x1000 để vị trí trong ảnh trùng tọa độ phải gửi. Cú bấm đầu bị nhầm thang giảm từ 10/22 xuống 0/22 (`11eadc9`).
- Từ 5 ảnh trong một lời gọi, V Flash chép tất cả thành chữ và lưu JSON cho script: đúng 24/24 hồ sơ, khoảng 4 giây (`2bcac6c`).
- Gõ chữ mà màn hình không đổi thì chuỗi thao tác dừng trước nút lưu.
- Lệnh của model trong đề màn hình chạy trong lồng chặn mạng và chặn thư mục riêng của phần mềm, để không đi đường nào ngoài màn hình.
- Đề khó nhất `x-1`: từ 0 đến 0,4 điểm ở nhiều lượt giữa chừng, lên 3/3 lượt đạt sau các bản sửa.

**Trí nhớ**

- Lỗi sai âm thầm: model nêu một ngày hết hạn không hề có trên màn hình, vì ảnh cũ bị bỏ và suy luận cũ bị cắt còn 500 ký tự đầu và cuối. Sửa: suy luận viết ngay sau khi xem ảnh được giữ tới 5.000 ký tự (`fa63676`).

**Web**

- `write_each` ghi hàng loạt theo kế hoạch, dừng ở mục đầu tiên không cho kết quả như đã nêu. V Pro chọn link nào được mở, vì một link GET cũng có thể là một thao tác (`d9c441c`, `5807b85`).

**Soát bài**

- Người soát nhận trang gốc của bản ghi, không nhận lời kể của model lái (`fa05154`). Lời soát bị cắt thì ghi là chưa xác minh, không ghi là sạch.

**Đóng gói vòng 2** theo Submission Guide: xem [docker/README.md](docker/README.md). Image chạy đúng giới hạn của BTC: không mạng, chỉ đọc, uid 65534, 2 vCPU, 4 GB.

Hai đợt kiểm độc lập tìm ra 14 và 9 lỗi; tất cả đã sửa và có phép thử (`6e76cbd`, `71898db`).

### Đã thử và bỏ

| Ý tưởng | Vì sao bỏ |
|---|---|
| Lời nhắc riêng cho bản ghi bị chuyển kỳ | Phát lại đúng điểm sai: có hay không có câu dặn đều sai 6/6 |
| Cho V Pro rà chương trình của chính nó trước khi nộp | Trên một bài sai vẫn trả lời "OK" 4/4 lần, mà mất 34 tới 127 giây |
| V Swift hoặc V Flash làm người soát | Nghi oan bài đúng, hoặc hết chỗ trước khi kết luận |
| V Swift chép loạt ảnh màn hình | Trả mục trống cho lô 6 ảnh, 3/3 lần; sai dấu tiếng Việt |
| Chỉ dặn bằng lời để model đọc nhiều hồ sơ một lần | Lúc nghe lúc không. Thay bằng mã nêu sự kiện đúng lúc |

## 6. Kết quả batch, 73 đề đầu

| | V4, 73 đề |
|---|---:|
| Kết thúc bình thường / hết giờ / ngoại lệ | 71 / 2 / 0 |
| Thời gian mỗi đề, trung vị / trung bình | 146 / 214 giây |
| Đề dùng hơn 500 giây | 10 |
| Người soát: sạch / có nghi ngờ / soát hỏng / chưa soát | 54 / 2 / 8 / 9 |
| Token quy đổi mỗi đề | 703 nghìn |
| 429 / request treo hoặc lỗi | 1 / 65 |

"Sạch" là đánh giá nội bộ của harness, không phải điểm. Bộ public không kèm bộ chấm nên chưa ai biết 73 đề này đúng bao nhiêu.

Bộ giữ kín tám đề `h-1` tới `h-8`, người viết không biết mã harness: A+ đạt 7/8 ngay lần đầu. Đề trượt là `h-4` vì ô ký trống, sửa xong chạy lại đạt.

**Hạn chế đã biết**

- `x-1` là đề không ổn định nhất: 7/13 lượt tính trên mọi bản mã. Vòng 2 chấm đúng cả ba lượt nên loại đề này mất điểm nhiều.
- Lời soát không bắt được lỗi hiểu sai quy định mà chính V Pro cũng mắc.
- Khi gateway giữ request trên 10 giây, đề màn hình nhiều bản ghi có thể hết giờ.

## 7. Có gì trong nhánh này

| Đường dẫn | Nội dung |
|---|---|
| [harness/](harness/README.md) | Mã V4 và phép thử. Chế độ `b`, `a`, `d`, `e` chọn bằng `--ak mode=` |
| [docker/](docker/README.md) | Image và cách đóng gói vòng 2 |
| [experiments/v4/](experiments/v4/README.md) | Đề tự viết kèm bộ chấm, công cụ đo, kế hoạch và nhật ký 21 đợt thử |
| `results/v4-20261226-tung-de.csv` | Batch: mỗi đề một dòng, gồm V Pro của V3 trên cùng đề |
| `results/v4-thu-nghiem.csv` | 113 lượt thử: cấu hình, điểm, giây, token từng model |
| [results/log-chay/](results/log-chay/README.md) | Từng bước của từng đề trong batch, và từng request của các lượt thử |
| `results/v4-bao-cao-nhap.pdf` | Bản nháp báo cáo kỹ thuật, còn ô trống chờ đội điền |
| [work.log](work.log) | Nhật ký đầy đủ, việc mới nhất ở cuối |
| [VNPT_V4_MULTIMODEL_RESEARCH.md](VNPT_V4_MULTIMODEL_RESEARCH.md) | Nghiên cứu viết **trước** khi làm V4. Chỗ nào khác trang này thì tin trang này |
| `docs/`, các tệp `VNPT_V1…V3` | Thể lệ, phân tích và nghiên cứu các bản trước |

**Thứ tự nên đọc:** mục 3 và 4 của trang này, [harness/README.md](harness/README.md), `results/v4-20261226-tung-de.csv`, vài tệp trong `results/log-chay/v4-20261226/tung-buoc/`, rồi `harness/bengbeng/agent.py`.

## 8. Chạy thử

Cần kit của BTC, Docker, Python 3.13 và tệp `.env.team` tự tạo trong thư mục kit. Repo không chứa kit và không chứa khóa.

Kiểm thử không tốn token:

```bash
cd harness && for t in test_llm test_agent test_verdict test_v3 test_v4; do python -m unittest tests.$t; done
```

Chạy một đề tự viết với cấu hình D, trong thư mục kit, thay `<repo>` bằng đường dẫn repo này:

```bash
pip install . -r <repo>/harness/requirements.lock
export PYTHONPATH=<repo>/harness PYTHONUTF8=1 HARNESS_PROFILE=public
track2 doctor
track2 run -p <repo>/experiments/v4/de-tu-viet/a/tasks -i "*f-1*" --agent-import-path bengbeng.agent:HarnessAgent --ak mode=d -n 1
```

Một đề tốn khoảng 100.000 tới 300.000 token V Pro với A+. **Báo cả đội trước khi chạy batch 100 đề.**

## 9. Bảo mật

- Không commit khóa API, `.env.team`, trajectory, ZIP nộp hay Docker image. Kiểm tra repo đang private hay public trước mỗi lần đẩy.
- Kit, đề và tài liệu của BTC không có ở đây vì đội chưa có quyền phân phối. Log chỉ giữ độ dài và loại của từng bước, không có đề bài, câu lệnh hay bài làm. Các tệp đo có trích đề ví dụ của BTC cũng được bỏ ra.
- `docs/task_catalog.csv` chỉ để phân tích, không được đưa vào harness. Lời nhắc và mã không được chứa mã đề, tên họ đề, ngưỡng nghiệp vụ hay lời giải.
