# Log chạy của V4, V3 và V2

Log vận hành đủ 100 đề của V2 và V3, 73 đề đầu của V4, để xem agent làm gì, lúc nào, tốn bao nhiêu và hỏng ở đâu.

| Tệp | Nội dung |
|---|---|
| `v4-20261226/tung-buoc/<đề>.log`, `requests.jsonl` | Batch V4, dừng ở 73/100 đề. Cùng định dạng với V3 |
| `v4-thu-nghiem/requests.jsonl` | Từng request của 113 lượt thử V4, nối với `../v4-thu-nghiem.csv` qua cột `job` |
| `v3-20261225/batch.log` | Một dòng mỗi đề: giờ chạy, kết quả, người soát, số lời gọi, token |
| `v3-20261225/tung-buoc/<đề>.log` | Từng bước của một đề. **Nên đọc trước** |
| `v3-20261225/requests.jsonl` | Từng request tới gateway: vai, nhịp, giờ chờ, trạng thái, giây, token |
| `v2-20261224/` | Cùng định dạng (không có `batch.log`), để so từng đề |

## Cách đọc log từng bước

```text
   67.1s  model chính: vào 7,045 ra 519 token, suy luận 1,684 ký tự
                → gui(goto, wait, shot) ⇒ 35 ký tự
  352.4s        ! model chính: treo hoặc mất kết nối sau 34 giây, lần thử 1
```

- Số đầu dòng là giây tính từ lúc agent bắt đầu, lúc nhận xong câu trả lời.
- `→` là công cụ được gọi, `⇒` là độ dài kết quả trả về, trong `[ ]` là lỗi nếu có.
- `!` là request hỏng. `=` là ghi chú của harness: báo xong, chấp nhận bài.
- `web.get`, `web.submit`… là hàm trong `harness/bengbeng/box/web.py`.

## Phần đã bỏ ra

Đề và tài liệu thuộc BTC, đội chưa có quyền phân phối. Vì vậy log ở đây **không có** đề bài, nội dung tài liệu, ảnh màn hình, câu lệnh, lời suy luận hay bài làm; chỉ giữ độ dài và loại của chúng. Bản đầy đủ là các tệp `trajectory.json` trong ZIP nộp vòng 1, chỉ trao đổi riêng trong đội.
