# BengBeng: VNPT AI Hackathon 2026, Track 2 (The Builder)

Harness điều khiển ba model VNPT AI tự làm nhiệm vụ văn phòng và CNTT tiếng Việt, mỗi nhiệm vụ trong một container Docker riêng, tối đa 10 phút. Bộ chấm xét trạng thái thật của môi trường, không xét lời agent nói.

> Repo riêng tư của đội. Không chia sẻ ra ngoài khi cuộc thi chưa kết thúc.

## Kết quả

| Phiên bản | Batch | Commit | Điểm portal | Hoàn thành | Token mỗi bài | Chi tiết |
|---|---|---|---:|---:|---:|---|
| V2.1 (2.1.0) | `v21-20261224` | `c1aabe4` | chưa có | đang chạy | chưa có | [results/v21-20261224.md](results/v21-20261224.md) |
| V2 (2.0.0) | `v2-20261224` | `47b0362` | **94,1** | 100 / 100, 3 bài hết giờ | 200 nghìn | [results/v2-20261224.md](results/v2-20261224.md) |
| V1 (1.1.0) | `v1-20261223` | `b2d8aac` | 86,6 | 100 / 100, 12 bài hết giờ | 191 nghìn | [results/v1-20261223.md](results/v1-20261223.md) |

Mọi bản chỉ gọi V Pro. Lý do và điểm chưa tốt của lựa chọn này: [mục 5 của bản kết quả](results/v1-20261223.md#5-vì-sao-v1-chỉ-dùng-v-pro).

## Harness chạy thế nào

```mermaid
flowchart LR
  A[Đề bài] --> B[Khảo sát bằng mã]
  B --> C[Đọc ảnh, trang scan]
  C --> D[Model chọn bước tiếp theo]
  D <--> E[Tool chạy trong container]
  D -->|xong| F[Mã kiểm tra trạng thái cuối]
  F --> G[Soát độc lập]
  G -->|có nghi ngờ| D
  G -->|sạch| H[Kết thúc]
```

Không có kịch bản riêng cho từng loại đề. Giải thích từng phần: [harness/README.md](harness/README.md).

## Chạy thử

Cần: kit của BTC, Docker, Python 3.13 và tệp `.env.team` tự tạo trong thư mục kit. Repo không chứa kit và không chứa key.

```bash
# chạy trong thư mục kit, thay <repo> bằng đường dẫn repo này
pip install . -r <repo>/harness/requirements.lock
export PYTHONPATH=<repo>/harness PYTHONUTF8=1
track2 doctor
track2 run -p tasks/examples --agent-import-path bengbeng.agent:HarnessAgent -n 1
```

Kiểm thử không tốn token:

```bash
cd harness && python -m unittest tests.test_llm tests.test_agent tests.test_verdict
```

**Trước khi chạy batch 100 đề, báo cả đội.** V1 tốn khoảng 21 triệu token mỗi batch, V2 khoảng 25 triệu, trong khi key có 150 triệu dùng chung cho ba model. Hai người chạy cùng lúc trên một key sẽ dễ gặp lỗi 429.

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `harness/` | Mã harness, kiểm thử, công cụ xem kết quả |
| `docker/` | Image cho vòng 2, xem [docker/README.md](docker/README.md) |
| `results/` | Kết quả từng bản nộp, chỉ gồm số liệu tổng hợp |
| `docs/` | Tài liệu, xem bảng dưới |
| `experiments/phase2/` | Thí nghiệm gọi model ban đầu, đã dừng |
| `PROJECT.md` | Quy tắc làm việc chung |
| `work.log` | Nhật ký, việc mới nhất ở cuối |

## Tài liệu

Người mới nên đọc theo thứ tự: trang này, [V2.1 đổi gì](results/v21-20261224.md), [bản kết quả V2](results/v2-20261224.md), [bản kết quả V1](results/v1-20261223.md), [harness/README.md](harness/README.md), rồi `PROJECT.md`.

| Nhóm | Tệp |
|---|---|
| Đang dùng | [HANDOFF](docs/HANDOFF.md) (trạng thái), [COMPETITION](docs/COMPETITION.md) (thể lệ), [API_ANALYSIS](docs/API_ANALYSIS.md) (gateway, model), [OPEN_QUESTIONS](docs/OPEN_QUESTIONS.md) (câu hỏi cho BTC) |
| Phân tích V1 | [VNPT_V1_86_6_RESEARCH](VNPT_V1_86_6_RESEARCH.md): vì sao mất điểm, thời gian và token đi đâu. Link tới `contest/`, `data/`, `runs/` trong đó chỉ mở được trên máy có kit |
| Học nền tảng | [HOC_VA_HIEU_TRACK2](docs/HOC_VA_HIEU_TRACK2.md) |
| Nghiên cứu trước V1, để tham khảo | [DATASET_ANALYSIS](docs/DATASET_ANALYSIS.md), [task_catalog](docs/task_catalog.csv), [GRADER_ANALYSIS](docs/GRADER_ANALYSIS.md), [ARCHITECTURE](docs/ARCHITECTURE.md), [ARCHITECTURE_CANDIDATES](docs/ARCHITECTURE_CANDIDATES.md), [COMPETITIVE_RESEARCH](docs/COMPETITIVE_RESEARCH.md), [EXPERIMENT_PLAN](docs/EXPERIMENT_PLAN.md), [EXPERIMENT_MATRIX](docs/EXPERIMENT_MATRIX.md), [TOKEN_STRATEGY](docs/TOKEN_STRATEGY.md) |
| Tài liệu cũ | [docs/archive](docs/archive) |

## Dữ liệu và bảo mật

- Không commit API key hay `.env.team`.
- Kit, đề và tài liệu của BTC chỉ lưu cục bộ trong `data/` và `contest/`. Kết quả chạy, trajectory và ZIP nộp bài nằm trong `runs/`. Cả ba thư mục bị `.gitignore` loại trừ.
- `docs/task_catalog.csv` chỉ để phân tích, không được đưa vào harness.
