# Thí nghiệm của V4

Kết luận nằm ở [README gốc](../../README.md), mục 3 tới 5. Thư mục này là nguyên liệu để kiểm lại hoặc thử hướng khác.

## Đề tự viết, có bộ chấm

`de-tu-viet/<bộ>/tasks/<đề>/`, cùng định dạng với đề của BTC (`instruction.md`, `task.toml`, `environment/`, `tests/`). Mọi tên người, công ty và số liệu trong đề đều bịa.

| Bộ | Đề | Loại việc |
|---|---|---|
| `a` | `f-1` `f-2` `f-3`, `s-1`, `w-1` `w-2` | Tệp Excel/Word/PDF; phiếu quét; trang web |
| `b` | `g-1` `g-2` `g-3`, `x-1` | Màn hình desktop; màn hình X11 |
| `c` | `h-1` tới `h-8` | Bộ giữ kín, trộn các loại. **Đã mở ngày 26/12**, không còn mù với ai đọc nhánh này |
| `r` | `r-1` | 16 trang quét để đo riêng việc đọc, không phải đề trọn vẹn |

`a/check`, `b/check` chứa bài đúng và các bài sai cố ý để kiểm bộ chấm. `gen.py`, `c/gen/` là mã sinh đề.

## Công cụ, `cong-cu/`

Viết để chạy trong `runs/` của máy đã có kit ở `runs/kit`; đường dẫn máy đã được thay bằng `<repo>`.

| Tệp | Việc |
|---|---|
| `vpro_theo_vai.py`, `vpro_theo_cau_hinh.py`, `vpro_kich_ban.py` | Ba bảng V Pro ở README gốc. Chỉ đọc nhật ký, không gọi model |
| `quota.py` | Token còn lại trong ngày theo từng model, chỉ tính máy đang chạy |
| `ma4.py`, `go4.sh` | Chạy một danh sách lượt thử lần lượt |
| `bang4.py` | Bảng so cấu hình từ mọi lượt thử |
| `sup4.py` | Sổ token; dừng batch giữa hai đề khi V Pro gần hết |
| `batch4.sh` | Mở hoặc chạy tiếp batch chính thức từ mã đóng băng |
| `kiem4.py`, `check4.sh`, `pack4.sh`, `nop4.py` | Kiểm kết quả batch, đóng gói và kiểm gói vòng 2, chạy trọn vòng với model giả |

## Đợt thử, `dot-thu/`

`m1` tới `m21`: tệp `.txt` là kế hoạch, `.log` là kết quả. Mỗi dòng log gồm điểm, cách kết thúc, kết quả soát, giây, token quy đổi (W), token từng model, số lần 429 và lỗi. Lý do của từng đợt nằm trong `work.log`.

`m1`–`m5` thử model lái một mình và bốn cấu hình; `m6`–`m9` so A+ với D, B, E; `m10`–`m20` sửa đề màn hình; `m21` kiểm ô ký.

## Phép đo riêng, `do-rieng/`

`lab.py` là khung đo từng câu hỏi nhỏ với model thật; tệp `l4-*.out` là kết quả: `bam`, `toado` (tọa độ trên ảnh), `man` (chép ảnh màn hình), `ky` (ô ký, kèm 36 ảnh ở `ky/`), `nho` (model có đọc suy luận cũ không), `noi`, `luong` (thời gian chờ của gateway).

Đã bỏ ra: `l4-prog1`, `l4-prog2`, `l4-rep1`, `l4-s3-1` và `ma_case`, vì có trích nội dung đề ví dụ của BTC.
