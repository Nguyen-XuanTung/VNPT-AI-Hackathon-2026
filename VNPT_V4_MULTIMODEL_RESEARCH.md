# V4 đa mô hình: nghiên cứu và đề xuất

Ngày 25/12/2026. Phiên này dùng 0 request và 0 token VNPT, không chạy batch, không code V4, không commit, push hay nộp.

**Nhãn nguồn.** [BTC] tài liệu ban tổ chức. [Chủ dự án] thông tin được báo lại. [Log] số tính từ nhật ký chạy. [Mã] đọc từ mã V3 `734d4b2`. [Mô phỏng] phát lại nhật ký bằng đồng hồ giả. [Giả thuyết] suy luận chưa thử. [Chưa rõ] không đủ dữ liệu.

---

## 0. Bản đọc ba phút

> **Hạn chót.** Public đóng 23:59 ngày 30/12. Vòng 2 chỉ nhận bài trong ngày 31/12, từ 00:00 đến 23:59, tối đa 3 lần, **chỉ lần cuối được tính**, sau đó không sửa được [BTC].

**Chuyện gì đã thay đổi?** BTC chia hạn mức token mỗi phút thành ba bình riêng cho ba model. V3 chỉ dùng bình Pro. Ở Private, bình Pro là 80.000 token mỗi phút cho mỗi đề. Áp nguyên nhật ký V3 vào, khoảng 44 trên 100 đề có ít nhất một phút vượt mức đó [Log]. Vượt không có nghĩa là sai bài, chỉ là phải đứng chờ.

**Bài V3 đã nộp có cần làm gì ngay không?** Không. Ở vòng Public, bảng xếp hạng lấy điểm cao nhất, nộp thêm không làm tụt hạng [BTC]. Cũng không nên nộp lại V3 lúc này: Public hiện chỉ cho Pro 53.300 token/phút, chật hơn Private, nên cùng một mã có thể ra điểm thấp hơn.

**Vì sao bảng xếp hạng như vừa reset?** Chưa rõ nguyên nhân. Tài liệu chỉ nói quota token làm mới mỗi ngày, không nói gì về điểm. Mục 3 có sẵn tin nhắn hỏi BTC.

**Vì sao V3 hết giờ ở 4 đề?** Mỗi đề một kiểu:

- Một đề rơi vào chuỗi lỗi script: 21 bước và 7 lỗi, trong khi hai đề cùng nhóm xong trong 6–7 bước. Đây là hỏng cách làm, không phải do mạng chậm.
- Một đề mất 43% thời gian vì gateway từ chối và treo.
- Hai đề cùng một nhóm màn hình cần rất nhiều thao tác. Cả nhóm này V3 chưa xong đề nào.

Có dấu hiệu yếu cho giả thuyết "đi sai hướng rồi vòng vo": 4 đề có ba lỗi liên tiếp, 2 trong số đó hết giờ. Còn việc agent có hiểu sai *quy tắc nghiệp vụ* hay không thì nhật ký đã lược nội dung nên không kết luận được.

**Hết giờ không giải thích hết điểm mất.** Nếu mỗi đề nặng như nhau, bốn đề đó lấy đi tối đa 4 trong 6,2 điểm. Ít nhất khoảng 2,2 điểm nằm ở 96 đề đã báo xong.

**Năm phát hiện của phiên này:**

1. **Đề màn hình có rủi ro bị loại.** Ở 9 trên 11 đề màn hình qua HTTP, agent có dùng dòng lệnh gọi thử địa chỉ ứng dụng phía sau, dù lời nhắc đã cấm. BTC không chấm bài làm GUI không qua màn hình, và nếu phát hiện sau khi chạy thì **gỡ đội khỏi bảng kết quả**.
2. **V3 có nhánh mã báo lỗi để kit chạy lại.** Private không chạy lại, nên bài đang đúng có thể thành 0 điểm. Hiếm gặp, nhưng sửa rất rẻ.
3. **Người soát không thật sự độc lập.** Nó được đưa kèm ghi chú của chính agent, nên có thể hiểu sai theo.
4. **V3 không phân biệt được request treo với request chậm,** vì không nhận câu trả lời theo luồng. API v1.2 cho phép việc này.
5. **Hai cách phối hợp model nghe hợp lý nhất lại không có lãi:** "Flash đọc, Pro quyết định" và "mượn Swift khi Pro cạn". Lý do ở mục 7.

**Hướng V4.** Làm một bộ mã, hai chế độ:

- **A+ (bản mặc định để nộp):** Pro lái, Flash đọc trang scan, sửa phát hiện 1–4, rút bớt lịch sử.
- **D (bản cược đa mô hình):** Pro mở đầu và soát, **Swift lái** phần còn lại. Chi phí quy đổi giảm khoảng 30% so với A+, đáng tối đa khoảng 2–3 điểm. Nhưng nếu độ đúng giảm quá 1–2 điểm phần trăm thì lỗ.

**Đã đủ cơ sở chưa?** Đủ để bắt đầu thử V4. **Chưa đủ để thay V3**: đội chưa có lượt nào cho Swift hoặc Flash chạy vòng chính.

**Gói vòng 2 của V3** đã dựng lại đúng định dạng và qua phép tự kiểm của BTC, nhưng **chưa sẵn sàng nộp**: thiếu email, thành viên, xác nhận cam kết, và chưa xử lý phát hiện 1 và 2.

---

## 1. Ba bộ số dễ nhầm

| Bộ số | Ý nghĩa | Dùng để | Không dùng để |
|---|---|---|---|
| **6 : 5 : 4** | Tỷ lệ chia hạn mức Flash : Swift : Pro | Tính lúc nào phải chờ | Giao việc theo tỷ lệ này |
| **1 : 2 : 4** | Hệ số quy đổi token khi chấm hiệu quả | Tính W = F + 2S + 4P | Trừ hạn mức mỗi phút |
| **70 / 20 / 10** | Điểm tối đa cho độ đúng, ổn định, hiệu quả | Cân đánh đổi | Cộng điểm cho tốc độ (không có) |

| Hạn mức [BTC, Q12–Q19] | Public, cả đội | Private, mỗi đề |
|---|---:|---:|
| Flash, token/phút | 80.000 | 120.000 |
| Swift, token/phút | 66.700 | 100.000 |
| Pro, token/phút | 53.300 | 80.000 |
| Request/phút, chung | 20 | 30 |
| Đồng thời, chung | không nêu | 5 |
| Token/ngày, Flash / Swift / Pro | 60 / 50 / 40 triệu | dùng key BTC |

## 2. Quy định mới tác động thế nào

| Giả định cũ | Quy định đã xác nhận | Tác động đến V3 | Việc cho V4 |
|---|---|---|---|
| Ba model chung một quỹ token | Chia cố định 6:5:4, không vay nhau (Q14) | Chỉ dùng được 27% tổng hạn mức | Sổ token riêng từng model |
| Ba model cùng giá | Hệ số 1:2:4 (Q08) | W cao nhất có thể với số token đó | Đo c = W/N |
| Trần 8–14 request/phút | 20 Public, 30 Private | Tự bó mình ([`Limiter`](../v3-frozen/harness/bengbeng/llm.py#L50)) | Đếm token trước, request sau |
| Gateway lỗi thì kit chạy lại | Private không chạy lại; harness dừng vì lỗi là 0 điểm (Q33, Guide §6.3) | Ba nhánh `raise` có thể mất trắng bài | Luôn kết thúc bình thường, giữ trạng thái |
| Không giới hạn lời gọi song song | Tối đa 5 mỗi đề ở Private | Public chưa quá 4; đề rất nhiều trang có thể lên khoảng 8 | Khóa đếm 5 chỗ |
| Đề có thể cài thêm gói | Không mạng, không PyPI (Guide §6.2, Q30) | V3 không cài gói nào trong 100 đề [Log] | Giữ nguyên |
| Image Python 3.13, mã ở `/opt/harness` | Python 3.12, mã trong WORKDIR, hai tệp riêng (Guide §2, §5) | Gói cũ không đạt | Đã dựng lại, mục 11 |
| OCR không được dùng | Cho phép OCR CPU chỉ nhận dạng chữ (Q22–Q24) | Không ảnh hưởng | Chưa đưa vào, mục 9 |

**Chỗ tài liệu lệch nhau.** Guide §6.3 ghi 300.000 token/phút chung cho ba model, còn FAQ Q14 nói chia cố định. Tôi theo Q14 vì mới hơn và cụ thể hơn. Q11 nói Docker và báo cáo nằm trong một ZIP, còn Guide §1–4 và §8 yêu cầu hai tệp riêng. Tôi theo Guide, đúng như Q10 dẫn chiếu.

**Public nay chật hơn Private đối với Pro.** Điểm Public chạy từ nay không so trực tiếp được với 94,1 và 93,8, trừ khi các batch cũ chịu cùng hạn mức.

## 3. Bảng xếp hạng

**Kết luận: chưa rõ nguyên nhân.** [Chưa rõ]

| Khả năng | Bằng chứng | Đánh giá |
|---|---|---|
| Reset quota token | Q12, Q15: làm mới 00:00 hằng ngày | Có thật, nhưng là token, không phải điểm |
| Điểm V3 bị hủy | Không có thông báo nào | Không có căn cứ |
| Đổi công thức hoặc chấm lại | Thông báo ghi tiêu chí chuyên môn giữ nguyên [Chủ dự án] | Không có căn cứ |
| Đổi bộ lọc theo ngày hoặc vòng | Không đăng nhập portal nên không kiểm được | Còn mở |

Tìm web công khai và đọc trang thể lệ ngày 25/12 không thấy thông báo nào về việc này.

**94,1 và 93,8 chỉ so được khi** cùng bộ đề, bộ chấm, công thức và hạn mức. Kể cả vậy, mỗi đề chỉ chạy một lần: sai số ngẫu nhiên của hiệu hai batch vào khoảng 3,4 điểm. Chênh 0,3 điểm không cho biết bản nào tốt hơn.

**Tin nhắn soạn sẵn, chưa gửi:**

> Chào BTC, đội BengBeng xin hỏi về Track 2. (1) Ngày 25/12 bảng xếp hạng như vừa được làm mới. Bài đã nộp trước đó còn hiệu lực không, có cần nộp lại không? (2) Hạn mức theo từng model áp dụng từ giờ nào, điểm trước và sau đó có so trực tiếp được không? (3) Với task GUI, lệnh `xdotool` chạy qua `exec` để mô phỏng chuột và phím có được coi là làm qua màn hình không? (4) Task có cả màn hình và địa chỉ web trong đề thì được gọi web trực tiếp không? Cảm ơn BTC.

---

## 4. V3 so với V2

Số được đếm hai lần bằng hai chương trình độc lập, mọi tổng đều khớp.

| 100 cặp đề [Log] | V2 `47b0362` | V3 `734d4b2` |
|---|---:|---:|
| Điểm [Chủ dự án] | 94,1 | 93,8 |
| Kết thúc / hết giờ | 97 / 3 | 96 / 4 |
| Trên 500 giây | 8 | 14 |
| Chưa soát | 6 | 17 |
| Trung bình / p50 / p90 / p95 (giây) | 228 / 172 / 460 / 551 | 256 / 222 / 525 / 542 |
| Phản hồi thành công | 1.382 | 1.591, đều là Pro |
| 429 | 203 | 123 |
| Treo và lỗi mạng | 62 | 99 |
| Token | 20.048.088 | 22.926.028 |
| Riêng vòng chính | 92,9% | 93,6% (21.448.596) |
| Đầu vào vòng chính trên tổng | 88,3% | 89,4% (20.488.578) |

**Chậm đi từ đâu?** Trung bình mỗi đề V3 chậm hơn 28 giây, khoảng tin cậy 95% từ −0,2 đến 55,5.

- 75 đề đầu: chênh −8,8 giây (−39 đến 21), tức không khác biệt.
- 25 đề cuối: V3 chậm hơn 138 giây (93 đến 184). Độ dài câu trả lời gần như bằng nhau, nhưng tốc độ sinh chữ là 84 token/giây, V2 trên cùng đề là 169.
- Bằng chứng ngược: V3 cũng gọi model nhiều hơn 2,1 lần mỗi đề (0,7 đến 3,6), nên gateway không giải thích hết.

**Cấu trúc chi phí.** Áp hệ số Private lên nhật ký Public, W = 22.926.028 × 4 = **91.704.112**. Đây là phép tính minh họa. Chuyển mọi vai phụ sang Flash với cùng số token chỉ giảm **4,83%**. Trong đầu vào vòng chính, 43% là phần đầu lặp lại ở mọi bước (lời nhắc, đề, khảo sát), 57% là lịch sử tích lũy. Mười đề nặng nhất chiếm 28% token.

### 4.1. 429: trước 08:00 khớp với token trong phút, sau đó chưa rõ

Từ 03:35 đến 08:00 ngày 25/12, xét request của V3 theo số token Pro đã dùng trong cùng phút đồng hồ [Log]:

| Token đã dùng trong phút | Bị 429 / tổng |
|---|---:|
| Dưới 80.000 | 1 / 927 |
| 80.000–100.000 | 1 / 46 |
| 100.000–120.000 | 11 / 23 |
| Trên 120.000 | 5 / 6 |

- Lúc đó gateway chặn theo **token**, không phải số request: V3 chưa bao giờ gửi quá 9 request một phút, trong khi trần là 20.
- Tôi thử dịch đồng hồ từ −6 đến +6 giây. Phân loại sai ít nhất ở 0,5–1 giây và tệ dần về hai phía. Điều này ủng hộ việc đặt lại theo phút đồng hồ, đúng như Q16.
- Trần thực tế khi ấy khoảng 100.000–120.000, **không phải 53.300**. Tới 11:06 vẫn có request được nhận khi đã dùng quá 53.300. Không được giải thích 429 cũ bằng hạn mức mới.
- **105 trong 123 lần 429 xảy ra sau 08:00**, trong đó 66 lần khi batch dùng chưa tới 53.300 token trong phút. Có thể có nguồn khác dùng chung key hoặc cụm máy [Giả thuyết]. Sổ token riêng của harness không chặn được loại này.

Ai phân tích lại theo phút phải lấy giờ bắt đầu của agent trong `result.json`. Cột `bat_dau` trong CSV sớm hơn 8 đến 33 giây và làm sai kết quả.

---

## 5. Bốn lượt hết giờ

Không lượt nào gọi `finish`. Harness tự đặt mốc dừng 574 giây: vòng lặp thoát khi qua giây 566, hoặc sớm hơn khi lượt gửi kế tiếp rơi quá giây 569. "Hết giờ" không đồng nghĩa 0 điểm hay chưa ghi gì.

| | `d5.chon-nha-cung-cap.s0103` | `d5.tra-cuu-bao-hanh.s0101` | `d6.han-muc-cong-no.s0100` | `d6.han-muc-cong-no.s0113` |
|---|---|---|---|---|
| Kết thúc (giây) | 535 | 567 | 573 | 556 |
| Trả lời / treo / chờ / công cụ (giây) | 172 / 44 / 186 / 133 | 358 / 75 / 120 / 14 | 289 / 63 / 25 / 197 | 217 / 152 / 64 / 123 |
| 429 / treo / lỗi công cụ | 8 / 2 / 1 | 6 / 1 / 7 | 1 / 2 / 3 | 5 / 6 / 0 |
| Bước vòng chính, V3 / V2 | 24 / 34 | 21 / 28 | 37 / 31 | 33 / 34 |
| Giây trả lời mỗi bước, V3 / V2 | 7,2 / 4,8 | 12,9 / 7,2 | 7,6 / 3,9 | 6,6 / 5,6 |
| V2 cùng đề | xong, 419 giây | xong, 460 giây | xong, 338 giây | hết giờ, 569 giây |
| **Đề cùng nhóm đã xong ở V3** | 38 bước, 482 giây, không 429 | 6 và 7 bước; 86 và 196 giây | không có | không có |
| **Khởi phát** | Năm bước đầu dùng dòng lệnh, rồi 429 dồn dập | `KeyError` trong script từ giây 371 | Khoảng 100 giây đầu có nhiều bước dòng lệnh | Gần như mỗi lượt gọi một thao tác |
| **Khuếch đại** | 230 giây chờ và treo | Câu trả lời bị cắt ở 5.000 token, treo 75 giây, model chậm gấp đôi | Mỗi bước chậm gấp đôi V2 | 216 giây chờ và treo |
| **Sự kiện cuối** | 429 ở giây 21 của phút | `FileNotFoundError` hai lần, rồi `AttributeError` | Hết giờ khi vẫn đang thao tác | 429 ở giây 43 của phút |
| **Loại** | Gateway và chính sách thời gian | Công cụ và mã | Đề dài, cộng tốc độ | Đề dài, cộng gateway |
| **Tin cậy** | Khá | Khá | Trung bình | Trung bình |
| **Bằng chứng ngược** | V2 cũng mất 106 giây chờ và treo mà vẫn xong | V2 gặp cùng kiểu lỗi (6 lần) mà vẫn xong | V2 xong với 31 bước | V2 chạy trên gateway nhanh hơn mà vẫn hết giờ |
| **Chưa biết** | Còn bao nhiêu bước (đề cùng nhóm cần 38) | `web.submit` chạy hai lần trong script lỗi, đã ghi tới đâu | Thao tác cuối có tiến triển hay không | Số bước tối thiểu |
| **Phép thử bác bỏ** | Chạy lại không có 429 mà vẫn hết giờ | Đưa đúng cấu trúc dữ liệu mà vẫn lỗi | Ép tốc độ V2 mà vẫn hết giờ | Gộp thao tác mà số bước không giảm |

**Chuỗi hỏng ca bảo hành** [Log]: ghi output lần đầu ở giây 345, `KeyError` ở 371 và 477, không tìm thấy tệp ở 505 và 555. Thứ tự này *khớp* với việc script chết trước khi tạo một tệp trung gian. Không biết tệp nào thiếu, nên chưa loại trừ gõ nhầm đường dẫn. V2 mắc cùng kiểu lỗi, tức là vấn đề nằm ở cách agent viết script chứ không riêng V3.

**Bộ điều tiết mới có cứu được không?** Không chắc. Ở hai lượt kết thúc bằng 429, chính đề đó mới dùng 0–66.000 token trong phút khi bị từ chối.

**Giả thuyết hiểu sai rồi vòng vo.** Cả batch V3 có 4 đề gặp ba lỗi liên tiếp, 2 trong đó hết giờ. 4 đề lặp nguyên một lệnh từ ba lần, đều đã xong. Đây là dấu hiệu yếu ủng hộ "đi sai hướng", chưa đủ kết luận. Không có dữ liệu nào ở đây cho biết agent có hiểu đúng quy tắc nghiệp vụ không. [Chưa rõ]

---

## 6. 96 lượt đã xong vẫn có thể sai ở đâu

**Phép chặn dưới.** Mất 100 − 93,8 = 6,2 điểm, bốn lượt hết giờ lấy tối đa 4, nên ít nhất khoảng 2,2 điểm nằm ngoài chúng. Điều kiện: mỗi đề nặng như nhau, điểm 0 đến 1, cộng tuyến tính, và 93,8 chỉ đo độ đúng. Nếu điểm Public đã gồm hiệu quả token thì phép này không dùng được. Làm tròn chỉ đổi khoảng 0,05 điểm.

| Dấu hiệu ở các lượt đã xong [Log] | V2 (97) | V3 (96) |
|---|---:|---:|
| Có ít nhất một lỗi công cụ | 35 | 51 |
| Có lỗi trong ba công cụ cuối | 7 | 14 |
| Gọi `finish` từ hai lần | 27 | 26 |
| Còn sửa sau `finish` đầu | 8 | 7 |
| Công cụ cuối có thể là lệnh ghi, không thấy đọc lại riêng | 76 | 74 |
| Không được soát sạch | 27 | 28 |
| Người soát nêu nghi ngờ hoặc chưa rõ | 7 | 3 |

Các dấu hiệu này không đồng nghĩa bài sai. Chúng chỉ ra nơi cần nhãn đúng/sai để kiểm.

**Người soát mang lại ít hơn vẻ ngoài.** Nó dùng 880.000 token, nêu nghi ngờ ở 3 đề và dẫn tới sửa ở 2 đề. 68 chữ "OK" không chứng minh 68 bài đúng. Trong mã có ba điểm yếu:

1. Cùng model với vòng chính.
2. [`audit()`](../v3-frozen/harness/bengbeng/agent.py#L770) gửi kèm 5.000 ký tự ghi chú cuối của agent. Lời nhắc có ghi "có thể sai", nhưng cách hiểu của agent vẫn đi trước. Ảnh hưởng thật chưa đo [Giả thuyết]. Báo cáo V3 đã nộp viết rằng người soát không thấy hội thoại của model chính; câu đó chưa chính xác.
3. Không bắt đầu soát sau giây 430. Cả 17 lượt chưa soát đều kết thúc sau giây 457.

**Đối soát 11 và 10.** Nhãn `failed:cut` có 11 lần, gateway báo `length` 10 lần. Lần chênh là một câu trả lời kết thúc bình thường (5.050 token) nhưng không đọc được kết luận, và mã gộp chung vào nhãn "bị cắt". Lần `failed` thứ 12 là lỗi kết nối. Mỗi lần ở một đề khác nhau.

**Chín ca hư cấu minh họa** [Mô phỏng]. Ngưỡng ngày, bỏ quên ngoại lệ, sai trạng thái, sai vai, sai dấu âm, thiếu trang, nguồn mâu thuẫn, sửa ngoài phạm vi, và trường hợp đúng là không làm gì. Với mỗi ca tôi viết đáp án đúng và một cách hiểu sai hợp lý. Cả chín bản sai đều đúng kiểu dữ liệu, nên kiểm định dạng không thấy gì. Kiểm số lượng thấy một ca (thiếu trang).

Giới hạn: tôi không chạy chín ca này qua bộ kiểm thật của V3. Bộ đó còn liệt kê tệp bị sửa, bị xóa, và tệp có tên trong đề mà thiếu, nên có thể thấy thêm ca sửa ngoài phạm vi. Các ca này dùng làm khung cho đề hư cấu ở mục 10, không phải số đo tỷ lệ bắt lỗi.

---

## 7. Thiết kế V4

### 7.1. So các phương án

[Mô phỏng] trên nhật ký V3 dưới hạn mức Private, giữ nguyên số bước, 12 lần lặp. "Lỏng": gateway nhận khi phần đã dùng còn dưới trần. "Chặt": cộng cả đầu vào của request mới. q là xác suất một bước của model nhỏ bị hỏng và Pro phải làm thêm một bước.

| Phương án | Trung bình, lỏng / chặt (giây) | Quá 574 giây, lỏng / chặt | W (triệu) |
|---|---:|---:|---:|
| **A** V3, giả định sổ token hoàn hảo | 246 / 268 | 1,8 / 8,5 | 91,7 |
| **A+** Pro lái, Flash đọc trang, cắt treo 15 giây, đầu vào −10% | 217 / 235 | 0,0 / 3,8 | 82,2 |
| A+, bắt được 75% ca treo, cắt nhầm 1% | 223 / 240 | 0,4 / 3,6 | 82,2 |
| A+, đầu vào −20% | 212 / 223 | 0,0 / 2,0 | 74,0 |
| A+, đầu vào −30% | 209 / 216 | 0,0 / 0,1 | 65,8 |
| **C** mượn Swift khi Pro cạn, đúng luật chặn ghi | 216 / 233 | 0,5 / 2,8 | 83,6–84,7 |
| C, nếu mã chứng minh được mọi lệnh đảo ngược được | 210 / 214 | 0,0 / 0,2 | 78,0–80,2 |
| **G** đoạn GUI giao Swift, q = 0,15 | 220 / 236 | 0,1 / 3,6 | 76,5 |
| **D** Swift lái, tốt: q = 0,05, nhanh hơn 25% | 190 / 199 | 0,0 / 0,0 | 50,0 |
| **D** Swift lái, cơ sở: q = 0,15 | 224 / 229 | 0,7 / 1,8 | **57,5** |
| **D** Swift lái, xấu: q = 0,30 | 241 / 245 | 2,8 / 4,3 | 68,7 |
| D, rất xấu: q = 0,50 | 262 / 266 | 5,7 / 7,8 | 83,3 |
| Flash lái, q = 0,30 | 239 / 241 | 2,7 / 3,0 | 50,9 |

**Đọc bảng này cho đúng:**

- Chỉ so chênh lệch giữa các dòng. Bốn lượt hết giờ thật bị cắt cụt trong nhật ký, nên mô phỏng **báo thiếu** số lượt quá hạn.
- Trừ dòng ghi "nhanh hơn", Swift và Flash được gán độ trễ bằng Pro. Phép đo duy nhất (đọc 60 trang: Pro 31 giây, Swift 22, Flash 14) cho thấy giả định này có thể bi quan với D.
- Mức cắt treo 15 giây chưa đo, vì V3 chưa từng nhận theo luồng. Đầu vào −10% tính từ prompt dựng lại; −20% và −30% chỉ là câu hỏi "nếu làm được thì sao".
- Không có số nào trong bảng nói về độ đúng.

### 7.2. Ba ý tưởng bị loại

**"Flash đọc, Pro quyết định" theo từng bước.** Bước chỉ đọc chiếm 17% token vòng chính, nên giao hết cho Flash cũng chỉ giảm W tối đa 12%. Lại phải chọn model trước khi gọi, trong khi sau một bước đọc chỉ 28% bước kế cũng là đọc.

**C, "mượn Swift khi Pro cạn".** Đây là phương án tôi chọn ở bản nháp đầu, sau đó bác bỏ. Để an toàn, bước mượn nào đề xuất ghi thì phải bỏ và hỏi lại Pro. Nhưng chỉ 17% bước của V3 chắc chắn là đọc, nên 80–90% bước mượn bị bỏ. Kết quả ngang A+ về thời gian mà tốn thêm 2–3% W. Chỉ đáng mở lại nếu có bộ phân loại lệnh tốt hơn hẳn.

**"Swift làm, Pro duyệt mọi lệnh ghi".** Mỗi token qua Swift tốn 2, mỗi bước Pro làm lại tốn thêm 4. Khi hơn nửa số bước cần duyệt, tổng đã vượt mức 4 của Pro làm một mình. Vì vậy ở D, Swift phải được tự ghi. Đó cũng chính là rủi ro lớn nhất của D.

**G** đoán trước được (sau một bước GUI, 88% bước kế vẫn là GUI) và giảm thêm 7% W so với A+, nhưng lại đặt model chưa đo vào đúng loại đề hay hết giờ. Để sau D.

### 7.3. Phương án chọn: một bộ mã, hai chế độ lái

```mermaid
flowchart TD
  A[Khảo sát bằng mã] --> B{Có trang scan?}
  B -- có --> R[Flash đọc trang, thiếu trang thì đọc lại]
  B -- không --> P0
  R --> P0[Pro, 2 bước đầu: ghi quy tắc, ngoại lệ, danh sách việc]
  P0 --> L{Chế độ lái}
  L -- A+ --> P[Pro làm bước kế]
  L -- D --> S[Swift làm bước kế]
  S --> E{Lỗi, ảnh không đổi, hoặc ghi chưa rõ kết quả?}
  E -- có --> P1[Pro xử lý bước này]
  E -- không --> F
  P1 --> F
  P --> F{Gọi finish?}
  F -- chưa --> L
  F -- rồi --> M[Mã: lỗi chắc chắn và sự kiện cần xem]
  M --> U[Pro soát, không thấy ghi chú của agent]
  U -- nghi ngờ --> P1
  U -- sạch hoặc hết giờ --> Z[Kết thúc bình thường, giữ trạng thái]
```

| Tín hiệu có trước khi gọi | Model, mức suy luận | Dữ kiện chuyển | Kiểm tra | Điều kiện chuyển tiếp |
|---|---|---|---|---|
| Trang scan | Flash, tắt thinking | Ảnh trang | Đủ số trang | Trang trống hoặc không chắc: Pro xem |
| Hai bước đầu | Pro, `medium` | Đề, khảo sát | Có danh sách việc bằng chữ | A+: Pro tiếp. D: sang Swift |
| Bước thường, D | Swift, bật thinking | Gói bàn giao, 4 bước gần nhất, ảnh cuối | Cú pháp lệnh, mã thoát, ảnh | Giữ Swift khi sạch |
| Bước trước lỗi, bị cắt, hoặc ảnh không đổi | Pro, `medium` | Thêm lỗi nguyên văn | Lỗi hết chưa | Sạch thì về Swift. Hai lần leo thang trong 5 bước: Pro lái tới cuối |
| Có lệnh ghi chưa rõ kết quả | Pro, `medium` | Lệnh đó và lần đọc cuối | Phải đọc lại trước khi ghi | Rõ kết quả thì đi tiếp |
| Bình của model lái cạn, phải chờ trên 12 giây | A+: chờ. D: Pro nếu còn chỗ | Như trên | — | Không lùi xuống model yếu hơn |
| Gọi `finish` | Pro, `low` | Đề, nguồn, trạng thái cuối, **không có ghi chú** | Đọc kết luận | Nghi ngờ: Pro sửa một lần |
| Hết giờ hoặc gateway chết | Không gọi | — | — | Kết thúc bình thường |

### 7.4. Trả lời bảy câu hỏi

**1. Tín hiệu chọn model.** Chỉ dùng thứ mã biết chắc: số thứ tự bước, lỗi ở bước trước, ảnh có đổi không, lệnh ghi đang treo, thời gian phải chờ, độ dài đầu vào, giây còn lại. Không gọi model để phân tuyến, không dùng tên hay loại đề.

**2. Khi nào giữ, chuyển, chờ.** Theo bảng trên. Chỉ có một vòng lặp nên không bao giờ có hai model cùng ghi. Luật "hai lần leo thang thì Pro lái tới cuối" chặn đổi qua lại. SDK giữ `max_retries=0`, chỉ harness được gửi lại. Còn dưới 90 giây thì không đổi model nữa.

**3. Gói bàn giao.** Giữ nguyên cặp `tool_calls` và phản hồi `tool` của các bước gần nhất, bỏ `reasoning_content` của model khác. Ví dụ hư cấu:

```json
{
  "muc_tieu": "Ghi trạng thái cho 3 phiếu của kho Bình Minh",
  "rang_buoc": ["chỉ phiếu lập trước 15/03", "không sửa phiếu đã khóa"],
  "du_kien": [{"noi_dung": "PX-07 lập 14/03, chưa khóa", "nguon": "phieu.xlsx, dòng 9"}],
  "da_xac_nhan": ["PX-07: đã lưu, ảnh bước 11 cho thấy trạng thái mới"],
  "chua_ro_ket_qua": ["PX-08: bấm Lưu nhưng mất phản hồi; phải đọc lại trước khi bấm lần nữa"],
  "con_thieu": ["PX-12"],
  "dinh_dang": "/app/output/ket_qua.json, khóa ma, trang_thai",
  "con_lai_giay": 212
}
```

Mã ghép gói này từ phần chữ agent đã viết và nhật ký công cụ, không cần thêm lời gọi. Ca bắt buộc thử: rút gọn làm mất dòng "chưa rõ kết quả" thì model sau có bấm Lưu hai lần không.

**4. Khác biệt giữa các model** [BTC, API v1.2]. Pro nhận `reasoning_effort` (bỏ trống là tắt). Flash và Swift nhận `chat_template_kwargs.enable_thinking`. V3 đã ánh xạ đúng và chọn model theo tên, nên thứ tự mới của BTC không làm nó gọi nhầm Flash. Flash có thể viết lệnh ở dạng chữ, khi bắt buộc gọi công cụ thì đặt `tool_choice: required`. Ngữ cảnh Flash 128.000, Swift và Pro 64.000, nên mọi bàn giao phải vừa 64.000.

**5. Bộ điều tiết `Gate`.** Một lớp, hai bảng số. Mặc định trong mã là Private; khi chạy Public, đội tự đặt biến môi trường. Không đoán môi trường từ đề.

| Tình huống | Cách xử lý |
|---|---|
| Token | Sổ riêng mỗi model theo phút đồng hồ. Trừ trước đầu vào ước lượng cộng phần trả lời dự kiến, đối soát sau phản hồi |
| Số request và đồng thời | Đếm chung: 28 trên 30 mỗi phút, 5 chỗ. Áp cho cả Scout và reader đang dùng `asyncio.gather` |
| Lịch công bằng | Vòng chính được ưu tiên. Reader và Scout dùng tối đa 4 chỗ |
| 429 | Chỉ khóa model đó tới phút kế. V3 đang dừng cả tiến trình ([`rejected()`](../v3-frozen/harness/bengbeng/llm.py#L118)) |
| Treo | Nhận theo luồng kèm `include_usage`, không có mẩu đầu sau 15 giây thì gửi lại. Nếu không có luồng mà cắt ở 20 giây thì giết nhầm 13,5% request còn sống |
| 5xx, mất kết nối | Gửi lại sau 2, 4, 8 giây, tối đa 3 lần, không quá hạn đề |
| 400 | Đọc `error.message`. Quá dài thì rút gọn, còn lại không gửi lại nguyên văn |
| Khởi động | Request đầu của mỗi model dùng ngưỡng treo 25 giây cho tới khi đo được tốc độ |
| Hết quota ngày | Chỉ có ở Public: dừng batch giữa hai đề, không đổi model âm thầm |

Lợi ích đo được của riêng `Gate` khá nhỏ. Nó cần để giữ 5 chỗ và để D dùng hai bình đúng cách, không phải để cứu các đề hết giờ. Nhận theo luồng đáng làm trước. Token của request bị ngắt giữa chừng có bị tính hay không thì chưa rõ.

**6. GUI.** V3 dùng `xdotool` qua dòng lệnh 94 lần ở 7 đề, V2 23 lần ở 3 đề. Đó là mô phỏng chuột và phím, khác với đọc dữ liệu ứng dụng, nhưng ranh giới cần BTC xác nhận. V3 đã báo "màn hình không đổi" và phóng to vùng vừa bấm. Đề xuất thêm:

- Ở đề có màn hình, công cụ `bash` chạy **không có mạng** tới ứng dụng phía sau, chỉ dịch vụ màn hình đi qua công cụ `gui`. Chỉ xét chữ trong lệnh thì không đủ, vì script có thể tự ghép địa chỉ. Nếu không tách mạng được thì chặn theo chữ và ghi nhật ký mọi lần chạm.
- Đề có cả màn hình lẫn địa chỉ web trong đề: chỉ cho phép đúng địa chỉ mà đề nêu, chờ BTC trả lời câu 4.
- Sau hai lần ảnh không đổi, gợi ý thao tác thay thế trong `gui` (phím Tab, cuộn, chọn theo thứ tự) để agent không phải chuyển sang dòng lệnh.
- Gộp thao tác khi các ô đều đã thấy: 54% lượt gọi GUI của V3 chỉ có một thao tác. Lời nhắc suông đã không đủ, cần ví dụ ngay trong mô tả công cụ.
- Lỗi mở nhầm mục tự gửi thông báo (đề web mù B) vẫn còn, cả ở Scout lẫn vòng chính. Mục có động từ hành động hoặc không rõ thì chỉ nêu tên, không tự mở khi khảo sát.

**7. Mã cần sửa**

| Tệp, hàm | Thay đổi |
|---|---|
| [`agent.py`](../v3-frozen/harness/bengbeng/agent.py#L436) `out_of_time` và các nhánh `raise` ở [dòng 496–516](../v3-frozen/harness/bengbeng/agent.py#L496) | Kết thúc bình thường, giữ trạng thái |
| `agent.py` `dispatch`, [`guard.py`](../v3-frozen/harness/bengbeng/guard.py#L42) | Chặn đường vòng ở đề GUI |
| `llm.py` [`LLM.chat`](../v3-frozen/harness/bengbeng/llm.py#L278) | Nhận theo luồng, phát hiện treo |
| [`llm.py`](../v3-frozen/harness/bengbeng/llm.py#L50) `Limiter` | Thành `Gate` |
| `agent.py` `audit`, `finish` | Bỏ ghi chú khỏi đầu vào, thêm sự kiện cần xem, nới mốc soát theo tốc độ đo được |
| `agent.py` [`outgoing`](../v3-frozen/harness/bengbeng/agent.py#L400) | Giữ 4 bước, suy luận 2 bước, bỏ suy luận khi đổi model |
| `agent.py` [`main`](../v3-frozen/harness/bengbeng/agent.py#L445) | Chọn model lái theo bảng 7.3 |

```python
def driver(self) -> str:
    if self.mode == "A+" or self.step <= 2 or self.pro_to_end:
        return "pro"
    trouble = self.last.failed or self.last.cut or self.last.screen_same or self.unknown_write
    if trouble:
        self.raises.append(self.step)
        self.pro_to_end = sum(s > self.step - 5 for s in self.raises) >= 2
        return "pro"
    if self.left() > 90 and self.gate.wait_for("swift", self.est) > 12 and self.gate.wait_for("pro", self.est) < 2:
        return "pro"
    return "swift"
```

---

## 8. Điểm số theo Q08

**Kiểm ví dụ Q08.** W/N là 2,5 và 3,0 triệu thì E của đội sau là 2,5 / 3,0 = 0,833, tức 8,33 điểm. Khớp. Nếu N = 0 thì công thức không xác định, BTC chưa nêu cách xử lý.

**Bảng minh họa, không phải dự báo điểm.** Giả định 88% đề dễ (đúng 98,5% mỗi lượt), 12% đề khó (đúng 60%), ba lượt độc lập, chỉ tính lượt đúng hoàn toàn, c tốt nhất cuộc thi là 400.000. W lấy từ bảng 7.1.

| Kịch bản | Độ đúng | Ổn định | Hiệu quả | Tổng |
|---|---:|---:|---:|---:|
| A, V3 | 65,7 | 17,3 | 4,1 | 87,1 |
| **A+** | 65,7 | 17,3 | 4,6 | **87,6** |
| A+, đầu vào −20% | 65,7 | 17,3 | 5,1 | 88,1 |
| C đúng luật | 65,7 | 17,3 | 4,5 | 87,5 |
| **D tốt**, giữ độ đúng | 65,7 | 17,3 | 7,5 | **90,5** |
| **D cơ sở**, giữ độ đúng | 65,7 | 17,3 | 6,5 | **89,5** |
| D cơ sở, độ đúng −1 điểm % | 65,0 | 16,8 | 6,5 | 88,3 |
| D cơ sở, độ đúng −2 điểm % | 64,3 | 16,3 | 6,4 | 87,0 |
| D xấu, độ đúng −4 điểm % | 62,9 | 15,3 | 5,2 | 83,4 |
| Flash lái, độ đúng −3 điểm % | 63,6 | 15,8 | 7,1 | 86,5 |
| **Phản ví dụ:** Flash lái, −8 điểm %, sửa nhiều | 60,1 | 13,4 | 5,2 | **78,7** |

Phản ví dụ cho thấy dùng Flash nhiều hơn làm W giảm 29% mà tổng điểm lại mất hơn 8.

**D được phép kém A+ bao nhiêu điểm phần trăm về độ đúng?**

| c tốt nhất cuộc thi | D tốt | D cơ sở | D xấu |
|---:|---:|---:|---:|
| 200.000 | 1,2 | 0,8 | 0,5 |
| 400.000 | 2,2 | 1,5 | 0,8 |
| 700.000 | 1,8 | 1,8 | 1,2 |

- Mỗi điểm phần trăm độ đúng đáng khoảng 1,24 điểm, vì mất ở cả độ đúng lẫn ổn định.
- Token của một bước, nếu bàn giao tốn thêm 10%: Flash có lợi khi xác suất hỏng dưới 0,66, Swift dưới 0,41. Bàn giao tốn thêm 50% thì còn 0,42 và 0,17.
- Thời gian: nếu Swift nhanh bằng Pro thì mọi bước hỏng đều lỗ. Nhanh hơn 25% thì hòa ở q = 0,25.
- R chỉ tính đề đúng cả ba lượt. V3 chưa có lượt lặp nào nên **chưa biết R thật**.

**Bằng chứng cũ về model nhỏ.** Flash đúng 16/20 ca xét quy chế, sai ở ca ghép nhiều điều kiện; Pro chưa thử cùng bộ. Đọc trang thì Flash ngang Pro: 44/45 so với 45/45 ở một phép thử, 42/45 so với 38/45 ở phép khác. Vì vậy giao Flash đọc trang là hợp lý, còn cho Flash lái thì không.

## 9. OCR: chưa đưa vào V4

- Đọc trang chỉ chiếm 435.000 token, 1,9% tổng. Dù miễn phí hoàn toàn cũng ít thay đổi.
- 60 trang tự tạo tốn khoảng 19.000 token, tức khoảng 320 token mỗi trang. Chữ OCR của một trang tiếng Việt dày có thể tốn hơn chính ảnh đó. [Giả thuyết]
- OCR không cho biết ô nào được tick hay dòng nào bị gạch, trong khi đây là chỗ hay sai.
- Máy này chưa có thư viện nào trong danh sách BTC, nên tôi không thử và không cài.

**Phép thử nếu mở lại.** 40 trang tự tạo: có dấu, số âm, mã gần giống, bảng nhỏ, dòng gạch, checkbox. So ba đường: ảnh vào model, OCR rồi model, OCR phần rõ và ảnh phần mờ. Đo tỷ lệ đúng trường quan trọng, lỗi dấu, mất dòng, số trang đọc lại, W gồm cả chữ OCR, thời gian khởi động, RAM đỉnh trong 2 vCPU và 4 GB, dung lượng image. **Mở lại khi** Flash sai trên 3% trường quan trọng.

---

## 10. Mô phỏng và kế hoạch thử

### 10.1. Cách mô phỏng và độ nhạy

Mỗi request giữ thời điểm hỏi, độ trễ, token và quan hệ phụ thuộc với request trước. Đồng hồ giả đặt lại sổ theo phút, pha đầu phút lấy ngẫu nhiên. 429 cũ được bỏ đi để không cộng trùng. Thời gian công cụ giữ nguyên.

| Kiểm tra | Kết quả |
|---|---|
| Đề có phút vượt 53.300 / 80.000, theo phút đồng hồ thật | 71 / 46 (đề bài nêu 70 / 46) |
| Như trên, pha ngẫu nhiên | trung bình 69 / 44, dao động 67–72 / 42–48 |
| Request đồng thời cao nhất mỗi đề | 68 đề: 1; 26 đề: 2; 5 đề: 3; 1 đề: 4 |
| Cửa sổ trượt 60 giây thay cho phút đồng hồ, lỏng / chặt | A 264 / 298 giây; A+ 232 / 259; D 229 / 239 |
| Nhật ký V2 (gateway nhanh hơn), lỏng / chặt | A 204 / 224 giây; A+ 180 / 195; D 184 / 190 |
| Public hiện tại, lỏng / chặt | A 283 / 355 giây, quá hạn 11 / 21; A+ 247 / 305, quá hạn 4 / 16; D 237 / 262, quá hạn 3 / 10 |
| Public khi đồng đội dùng một nửa key, lỏng | A 414 giây; A+ khoảng 360 |

Điểm hòa vốn thời gian: tính cả chờ và công cụ, trung vị mỗi bước vòng chính của V3 là 12 giây (X11), 16 giây (màn hình HTTP) và 20–22 giây (tệp, web). Phát hiện treo sớm bớt khoảng 24 giây mỗi đề nếu bắt hết, tức đủ chỗ cho một đến hai bước sửa.

### 10.2. Kế hoạch có phí cho phiên sau, chưa chạy

| Bước | Nội dung | Token thô theo model | Đi tiếp khi | Dừng khi |
|---|---|---|---|---|
| 0 | Test ngoại tuyến: đồng hồ giả, gateway giả, 429, treo, mất phản hồi sau ghi, chặn GUI, RAM trong 4 GB | 0 | Đạt hết | Còn lỗi |
| 1 | 12 đề hư cấu, A+ và D, mỗi đề một lượt, ghép cặp | Pro 2,5 + 0,7 triệu; Swift 2,1 triệu | D hỏng thêm tối đa 1 đề | D hỏng thêm từ 2 đề: bỏ D, chỉ làm A+ |
| 2 | 12 đề khóa trước, 3 lượt độc lập, A+ và D xen kẽ | Pro 7,3 + 2 triệu; Swift 6,4 triệu | D không thua A+ ở số đề đúng cả ba lượt, 0 lần ghi sai ngoài phạm vi | D thua từ 1 đề hoặc có ghi sai: nộp A+ |
| 3 | Batch Public bằng A+ | Pro 20,4 triệu; Flash 0,4 triệu | Không ngoại lệ, 0 lần chạm ứng dụng ngoài màn hình | Có lỗi hạ tầng mới |
| 4 | Nếu D qua bước 2: batch Public bằng D, ngày khác hoặc sau batch A+ | Pro 5,5; Swift 17,8; Flash 0,4 triệu | Điểm D không thấp hơn A+ quá 3 điểm | Thấp hơn quá 3 điểm |

Chi phí tối thiểu để ra quyết định đầu tiên là bước 1, khoảng 5,3 triệu token. Mỗi batch nằm trong quota ngày của từng model. Batch A+ và D cùng ngày cần khoảng 26 triệu Pro và 18 triệu Swift, vẫn vừa quota nhưng chung trần 20 request/phút.

**Đề hư cấu phải gồm:** nhiều điều kiện, GUI ảnh không đổi, ảnh kết hợp web, mất phản hồi sau ghi, và đúng là không làm gì. Người viết đề không phải người sửa harness, đáp án tính độc lập, đề bước 2 không dùng để chỉnh.

**Đo riêng:** tỷ lệ đúng mỗi lượt, đúng cả ba lượt, hết giờ, sai ngoài phạm vi, token từng model, W/N, số request, trễ p50 và p95, số lần đổi model.

**Giới hạn thống kê, cần đọc trước khi chọn D.**

- Dù D không hỏng thêm lần nào trong 48 lượt, cận trên 95% của mức kém hơn vẫn là 6%, lớn hơn ngưỡng cho phép 1–2%. Cần khoảng 86 lượt sạch để xuống 3,4%.
- Một batch Public chỉ phát hiện được chênh lệch lớn: sai số của hiệu hai batch khoảng 3,4 điểm.
- Vì vậy các bước trên **loại được một D tồi, nhưng không chứng minh được một D tốt**. Chọn D cho vòng 2 là một quyết định cược: được khoảng 2–3 điểm nếu Swift ngang Pro, mất nhiều hơn nếu không. Mặc định là A+.

---

## 11. Gói vòng 2

### 11.1. Hai tệp đã tạo

Thư mục `runs/private-ready/v3-734d4b2/`, nằm trong vùng Git bỏ qua.

| Tệp | Dung lượng | SHA-256 |
|---|---:|---|
| [`code.zip`](../private-ready/v3-734d4b2/code.zip) | 0,58 MB | `de76235982458bdbb735e75db6ffdac8b5bc178d4deb942af27d683111ef840a` |
| [`image.tar.gz`](../private-ready/v3-734d4b2/image.tar.gz) | 198 MB | `4c8b26caf1e0a446a4ddec320d63c8e172285ef52b02e4b6d55fc117cbc67d0d` |

**Trạng thái: đúng định dạng, chưa sẵn sàng nộp.**

| Điều kiện | Kết quả |
|---|---|
| Python 3.12, Harbor 0.27.0, linux/amd64 | Đạt: `OK 3.12.16 harbor 0.27.0`, `amd64 /harness` |
| Lệnh tự kiểm §7, chạy qua WSL Ubuntu | Đạt, cả khi bỏ `PYTHONPATH` |
| Nạp lại từ tệp đã xuất rồi kiểm lần nữa | Đạt |
| Đúng một image, không VOLUME, không ENTRYPOINT | Đạt |
| uid 65534 đọc được mã, chỉ ghi được `/tmp` và `/work` | Đạt |
| 14 tệp mã trong ZIP trùng từng byte với image và commit `734d4b2` | Đạt |
| Quét khóa, tệp `.env`, đường dẫn cá nhân | Không thấy |
| 142 phép thử ngoại tuyến của V3 trên Python 3.12, không mạng | Đạt cả 142 |
| Báo cáo PDF tối đa 5 trang | 3 trang, đã xem hiển thị từng trang |
| Email đăng ký, thành viên, xác nhận cam kết | **Thiếu**, ghi `[CHỜ ĐỘI XÁC NHẬN]` |
| Điểm vòng 1 trong báo cáo | 93,8 do chủ dự án báo, cần đối chiếu portal |
| Chạy trọn một đề trong giới hạn 2 vCPU, 4 GB, gateway kiểu Private | **Chưa kiểm** |

**Khác với V3 gốc:** Python 3.13 thành 3.12, mã từ `/opt/harness` sang `/harness`, bỏ Docker CLI và ENTRYPOINT, thêm `submission.json`, README và báo cáo mới. Không sửa dòng nào trong `bengbeng/`. Báo cáo mới ghi thẳng hạn chế GUI ở mục 7; đội nên đọc trước khi quyết định. Gói cũ `runs/nop_v3/` còn nguyên.

Distro Ubuntu chưa bật tích hợp Docker, nên tôi gọi `docker.exe` từ trong WSL thay vì đổi cài đặt. Tôi có bật Docker Desktop, và việc này làm ba container `vcraft-*` của chủ dự án tự chạy theo. Tôi không đụng tới chúng.

**Khi đội nộp (31/12):** tải từng tệp lên Google Drive, đặt "Bất kỳ ai có đường liên kết" quyền xem, dán liên kết *từng tệp* và mã SHA-256 vào portal. Không xóa hay thay tệp sau khi nộp. Sửa PDF thì phải đóng lại `code.zip` và tính lại mã băm.

### 11.2. Rủi ro ở Private

| Mức | Vấn đề | Bằng chứng | Xử lý |
|---|---|---|---|
| **Có thể bị gỡ cả đội** | Đề GUI có lệnh gọi ứng dụng ngoài màn hình | 9/11 đề HTTP ở cả V2 và V3. V3 có 2 đề nhận về JSON, V2 có 4. Không thấy lệnh ghi [Log]. Lời nhắc đã cấm mà vẫn xảy ra | Chặn bằng mã |
| **Cùng loại, chưa rõ** | 12 đề màn hình X11 | V3 có 136 bước dòng lệnh so với 88 bước `gui`, gồm `xdotool`, chụp màn hình, xem cửa sổ. Không thấy mở tệp dữ liệu ứng dụng, nhưng chưa loại trừ | Như trên; hỏi BTC |
| **Mất trắng bài đúng, hiếm** | `raise` khi gateway lỗi | [`agent.py` 436–443 và 496–516](../v3-frozen/harness/bengbeng/agent.py#L436) [Mã]. Chỉ xảy ra khi chưa soát lần nào. 200 lượt V2 và V3 cuối cùng không có ngoại lệ | Kết thúc bình thường |
| Chờ nhiều hơn | Không đếm token theo model | 44% đề có phút vượt 80.000 | `Gate` |
| Hiếm | Quá 5 lời gọi song song | `gather` trong Scout và reader; public tối đa 4 | Khóa đếm |
| Chưa biết | RAM khi nhiều ảnh | Chưa đo | Đo ở bước 0 |

Phân loại câu trả lời "JSON" dựa trên hình dạng văn bản, nên con số có thể lệch một hai trường hợp.

**Gói V2 dự phòng không dùng được ngay.** `docker/Dockerfile` ở `47b0362` cũng dùng Python 3.13, mã ở `/opt/harness`, WORKDIR `/work` (bị tmpfs che), và mắc cùng vấn đề GUI.

---

## 12. Dọn thư mục

Ba tài liệu BTC ở thư mục gốc chưa được Git bỏ qua, trong khi repo là công khai. Tôi chuyển chúng vào chỗ sẵn có cho tài liệu BTC, đã được `.gitignore` bỏ qua. Mã băm trước và sau trùng nhau.

| Từ thư mục gốc | Tới | SHA-256 |
|---|---|---|
| `[FAQ Track 2] VNPT_AI_Hackathon_2026.html` | `contest/snapshots/2026-12-25/`, giữ tên | `3e0af8034f0460c9566b9a04b09e6a32b0fe6c9cfaa1ea99180ee806f3600925` |
| `Tài_liệu_mô_tả_phương_thức_nộp_bài_Track_2_The_Builder_Vòng_2.pdf` | như trên | `3c259730d7887994f26b4e7d69d8396fe65732b8692d4fbba0a8343aa7aeafd5` |
| `VNPT-AI-Hackathon-2026_LLM-API-Integration_v1.2.pdf` | như trên | `5f3610684e7bfb23fa31e32180505d0fa4f64c2b00da9a1d0be7d4dddb232c74` |

Hoàn tác: chuyển ba tệp ngược lại thư mục gốc.

| Giữ nguyên | Lý do |
|---|---|
| `VNPT_V2_MASTER_PLAN.md` | README và `docs/archive/README.md` liên kết tới |
| `VNPT_V3_FINAL_RESEARCH.md`, `VNPT_POST_V2_PRIVATE_RESEARCH.md` | `work.log` nhắc tới |
| `VNPT_V4_RESEARCH_PROMPT.md` | Đang được gọi từ CMD |
| `api-keys.json`, `runs/`, `data/`, worktree, kit | Ngoài phạm vi được phép |

```text
VNPT AI Hackathon 2026/
├── contest/snapshots/   2026-12-22, 2026-12-25 (mới)
├── docs/                archive/
├── experiments/  harness/  results/  data/
├── runs/                private-ready/ (mới)  research/ (mới)  v3-frozen/  nop_v3/  nop_v2/  kit/ …
├── README.md  PROJECT.md  work.log
└── VNPT_V2_MASTER_PLAN.md  VNPT_V3_FINAL_RESEARCH.md  VNPT_POST_V2_PRIVATE_RESEARCH.md  VNPT_V4_RESEARCH_PROMPT.md
```

---

## 13. Tự phản biện và quyết định

**Nếu gateway nhanh lại như V2, thay đổi nào còn đáng làm?** Phát lại nhật ký V2 dưới hạn mức Private: A+ vẫn nhanh hơn A 24–29 giây mỗi đề, vì V2 cũng có 62 lần treo. Chặn GUI, bỏ `raise` và tách ghi chú khỏi người soát không phụ thuộc tốc độ.

**Nếu Swift cần thêm một lượt sửa?** Ở q = 0,15, D ngang A+ về thời gian và rẻ hơn 30%. Ở q = 0,30, D chậm hơn 11–24 giây và chỉ còn rẻ hơn 16%. Ở q = 0,50, D thua cả hai mặt.

**Nếu người soát cùng hiểu sai với agent?** Hiện chưa có lớp nào được chứng minh là phát hiện được. V4 đề xuất ba thứ, cả ba **chưa thử**: người soát không thấy ghi chú, mã nêu sự kiện cần xem (dòng đúng ngưỡng, dòng có cờ ngoại lệ, nguồn mâu thuẫn), và ở chế độ D thì model lái khác model soát.

**Bản nháp đầu đã sai ở đâu?** Tôi từng chọn C. Người phản biện chỉ ra mô phỏng của tôi không áp đúng luật chặn ghi mà chính tôi thiết kế. Khi chạy lại đúng luật, lợi thế của C biến mất. Tôi giữ lại chi tiết này để phiên sau không quay lại C vì thấy nó hợp lý.

**Điều có thể khiến kết luận hiện tại sai:**

- Swift có thể kém hơn nhiều ở vòng chính. Chưa ai đo.
- Bỏ ghi chú khỏi người soát có thể làm tăng báo động giả.
- Rút lịch sử có thể làm mất bằng chứng. V3 hiện có 17 lần phải mở lại output đã rút, dùng làm mốc so.

### Chốt

- **Ưu tiên:** A+. Pro lái, Flash đọc trang, có đủ bốn sửa đổi an toàn.
- **Cược đa mô hình:** D, cùng bộ mã, bật bằng một cờ. Chỉ nộp nếu qua bước 1, 2 và 4, và đội chấp nhận rủi ro.
- **Lùi:** gói V3 đã dựng, cộng đúng hai bản vá là chặn GUI và bỏ `raise`.
- **Đủ cơ sở để thử V4:** có. **Đủ cơ sở để thay V3:** chưa, cần qua bước 0, 1 và 3.

**Năm việc tiếp theo, theo tác động:**

1. Chặn đường vòng ở đề GUI và bỏ các nhánh `raise`.
2. Nhận theo luồng để phát hiện treo sớm, rồi tới `Gate` với khóa 5 chỗ.
3. Tách ghi chú khỏi người soát, thêm sự kiện cần xem, rút lịch sử còn 4 bước.
4. Chạy bước 1 để có số đo đầu tiên của Swift ở vòng chính.
5. Đội điền email, thành viên, cam kết, đối chiếu điểm trên portal và gửi câu hỏi cho BTC.

**Nên bỏ:** định tuyến từng bước theo đọc/ghi, mượn model khi cạn hạn mức, cho Flash lái, ép dùng đủ ba model, OCR trong bản V4 đầu, nộp lại V3 lên Public, và dùng "auditor OK" làm thước đo đúng.
