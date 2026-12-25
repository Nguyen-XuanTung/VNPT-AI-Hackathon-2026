# bengbeng 4.0.0: gói vòng 2, Track 2 (The Builder)

Harness cho Harbor 0.27.0. Lớp agent: `bengbeng.agent:HarnessAgent` (xem `submission.json`).

| Tệp | Nội dung |
|---|---|
| `submission.json` | Đường dẫn import của lớp agent |
| `bengbeng/` | Mã harness, trùng từng byte với `/harness/bengbeng` trong image |
| `Dockerfile`, `requirements.txt` | Cách dựng image; mọi thư viện được ghim phiên bản |
| `bao_cao_ky_thuat.pdf` | Báo cáo kỹ thuật |

## Dựng và tự kiểm

Trên Windows, chạy trong terminal WSL (Ubuntu), tại thư mục chứa tệp này:

```bash
docker build --platform linux/amd64 -t bengbeng-harness:4.0.0 .
docker run --rm --network none --read-only --user 65534:65534 \
  --tmpfs /tmp:size=1g --tmpfs /work:size=1g -e HOME=/work \
  --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2 \
  -e LITELLM_LOCAL_MODEL_COST_MAP=True --entrypoint python bengbeng-harness:4.0.0 -c "
import importlib, importlib.metadata, platform
from harbor.agents.base import BaseAgent
m, c = 'bengbeng.agent:HarnessAgent'.split(':')
cls = getattr(importlib.import_module(m), c)
assert issubclass(cls, BaseAgent)
print('OK', platform.python_version(), 'harbor', importlib.metadata.version('harbor'))
"
```

Kết quả đúng: `OK 3.12.x harbor 0.27.0`.

## Cách hoạt động

- WORKDIR là `/harness`, mã nằm ở `/harness/bengbeng`. Lúc chạy harness không cài thêm gì và không cần Docker socket.
- Kết nối model lấy từ `model_connection` và `VNPTAI_MODELS` do BTC truyền vào. Vai của từng model được chọn theo tên, không theo thứ tự trong `VNPTAI_MODELS`.
- Harness tác động lên môi trường task chỉ qua `exec` và `upload_file`; chỉ ghi vào thư mục log và thư mục tạm.
- Ở nhiệm vụ màn hình, lệnh của model chạy trong một lồng chặn mạng và chặn thư mục riêng của chương trình trên màn hình: chỉ còn đường ảnh chụp, chuột và bàn phím.
- Không cần đặt biến môi trường nào. Mặc định là giới hạn của vòng Private: mỗi phút 120.000, 100.000 và 80.000 token cho V Flash, V Swift và V Pro, 30 request và 5 request đồng thời dùng chung.
- Trong image không có khóa, đề bài, log chạy hay công cụ của BTC.

`bengbeng/box/openpyxl.pyz` gói openpyxl 3.1.5 và et_xmlfile 2.0.0 (giấy phép MIT, kèm tệp giấy phép bên trong) để đọc Excel trong container của task.
