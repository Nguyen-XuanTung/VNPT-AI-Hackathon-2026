# Harness bengbeng, Track 2

Chương trình điều khiển model VNPT AI làm một nhiệm vụ trong container. Chạy trong tiến trình của Harbor, chỉ chạm container qua `exec` và `upload_file`, chỉ gọi mạng tới gateway của BTC.

## Luồng của một lượt

1. `setup()` chép các helper trong `bengbeng/box/` vào `/tmp/.hx` của container.
2. `probe.py` khảo sát bằng mã: tệp trong `/app`, nội dung tài liệu, màn hình mà đề nêu. Với trang web, mã chỉ tự mở địa chỉ mà đề cho rồi liệt kê các link; V Pro chọn link nào được mở, vì một link GET cũng có thể là một thao tác. Mục để đóng được nêu tên cho model.
3. Ảnh và trang scan được đọc trước bằng các lời gọi riêng. V Flash đọc; trang nào nó ghi là còn mờ thì V Swift đọc lại, chỉ lấy bản rõ hơn. Lời gọi đọc bị treo thì model khác nhận ngay: V Flash, V Swift, rồi V Pro. Trang có ô ký được V Swift nhìn riêng từng ô, vì khi chép cả trang người đọc hay ghi ô trống thành đã ký: trên 36 trang thử, V Flash thấy khoảng một nửa số ô trống, câu hỏi hẹp cho V Swift thấy 57/60.
4. Vòng lặp: model lái nhận đề cùng khảo sát và danh sách tệp nháp chính nó vừa tạo, gọi tool (`bash`, `edit`, `view`, `read_pages`, `gui`, `finish`), harness chạy và trả kết quả. Lệnh bị cắt thì không chạy. Khi một lệnh hỏng hẳn, các lệnh ghi phía sau trong cùng câu trả lời chờ model đọc kết quả.
5. Khi model gọi `finish`, mã kiểm tra trạng thái cuối và tách lỗi chắc chắn (JSON hỏng, tệp không mở được) khỏi sự kiện đúng hay sai tùy đề.
6. Sau đó một lời gọi riêng (người soát, V Pro) tính lại từ đề và chứng cứ gốc: tệp nguồn, tệp kết quả, các lệnh ghi đã gửi, trang của từng bản ghi trước khi ghi, ảnh màn hình sau mỗi lần ghi. Người soát không nhận lời kể của model lái. `verdict.py` đọc lời soát thành sạch, có lỗi, chưa rõ.
7. Từ giây 390 harness nhắc model làm nốt việc bắt buộc, từ giây 510 nhắc chốt bài, và ngừng gọi model ở giây 574.

`trajectory.json` (ATIF) và `usage.jsonl` được ghi sau mỗi lời gọi.

## Ba model

Chọn bằng tham số `mode` của lớp agent (`--ak mode=a`):

| `mode` | Lái | Đọc trang scan | Soát |
|---|---|---|---|
| `b` | V Pro | V Pro | V Pro |
| `a` (mặc định) | V Pro | V Flash, dự phòng V Swift rồi V Pro; ô ký: V Swift; loạt ảnh màn hình: V Flash, dự phòng V Pro | V Pro |
| `d` | V Pro 2 bước đầu, rồi V Swift; gặp trục trặc, hoặc một thao tác màn hình không làm gì thay đổi, thì V Pro lái lại | V Flash | V Pro |
| `e` | như `a`; riêng việc màn hình thì V Swift lái sau khi V Pro viết xong danh sách việc | V Flash | V Pro |

Vai được gán theo tên model, không theo thứ tự trong `VNPTAI_MODELS`. Thiếu V Flash hay V Swift thì V Pro làm thay.

## Trang web

Mã đăng nhập sẵn, đi hết các trang của một danh sách (đánh số hay theo con trỏ) và lưu từng bản ghi vào `/tmp/w/site.json`. Model ghi hàng loạt bằng `write_each(kế hoạch)`: mỗi mục gồm trang, nút, giá trị, nút xác nhận và chữ phải thấy sau khi ghi. Mã dừng ở mục đầu tiên không cho kết quả như đã nêu; `dry=True` chỉ in kế hoạch. Trang chi tiết hiện trong bản khảo sát được bỏ khỏi các lượt gửi sau, nội dung vẫn ở tệp.

## Màn hình

Ở nhiệm vụ màn hình, lệnh của model chạy trong `box/cage.py`: seccomp chặn mạng, Landlock chặn thư mục riêng của chương trình đang hiện. Chỉ còn đường ảnh chụp, chuột và bàn phím qua tool `gui`. Nhân không hỗ trợ thì lệnh nhắc tới mạng bị từ chối theo chữ. Số lần thử được ghi vào metadata.

- Ảnh màn hình tới cỡ 1280x900 được co về 1000x1000, nên vị trí trong ảnh chính là tọa độ phải gửi. Với ảnh gốc 1280x720, V Pro gửi nhầm điểm ảnh ở 10/22 cú bấm đầu; với ảnh đã co là 0/22.
- Một lời gọi có từ 5 ảnh trở lên thì V Flash chép tất cả thành chữ, lưu thành JSON cho script, và chỉ ảnh cuối được đưa cho V Pro. Bộ đọc hỏng thì V Pro chép, hỏng nữa thì ảnh được đưa như thường.
- `fill` hay `type` mà màn hình không đổi gì thì danh sách thao tác dừng ở đó, trước nút lưu, kèm ảnh chỗ vừa bấm.
- Khi model đọc mỗi lời gọi một bản ghi, kết quả tool nêu một lần rằng một lời gọi đọc được nhiều bản ghi.

| Tệp | Việc |
|---|---|
| `bengbeng/agent.py` | Vòng lặp, chạy tool, rút gọn lịch sử, dừng đúng giờ |
| `bengbeng/llm.py` | Gọi model: giới hạn theo từng model và từng phút đồng hồ, nhận câu trả lời theo luồng, 429, cắt request treo, trần token, phân loại lỗi |
| `bengbeng/verdict.py` | Đọc lời người soát: sạch, có lỗi, chưa rõ |
| `bengbeng/guard.py` | Từ chối sớm lệnh cài OCR và thư viện học máy nặng; nhận ra lệnh chắc chắn chỉ đọc |
| `bengbeng/prompts.py` | Lời nhắc và khai báo tool, chỉ có cách làm việc chung |
| `bengbeng/trajectory.py` | Ghi trajectory |
| `bengbeng/box/` | Helper chạy trong container: khảo sát, web, màn hình, trang scan, sửa tệp |

## Lỗi của gateway và cấu hình

Trước khi đồng hồ của nhiệm vụ chạy, `setup()` chờ tới khi nối được gateway: tối đa 75 giây, ở cấu hình `public` là 200 giây vì mạng của máy đội có lúc mất vài phút.

Vòng Private không chạy lại lượt hỏng vì gateway, nên sau khi đã có ít nhất một lời gọi thành công thì không lỗi gateway nào làm lượt kết thúc bằng ngoại lệ. Harness gửi lại tới hết giờ; gặp 429 thì chờ sang phút đồng hồ kế tiếp. Hết giờ thì lượt dừng bình thường với trạng thái đang có, `outcome` ghi rõ lý do. Lỗi trong chính harness khi đã có việc làm xong cũng vậy: `outcome` là `crashed:<loại lỗi>`, vết lỗi nằm trong trajectory. Khóa hay quyền bị từ chối ngay lời gọi đầu, hoặc không xác định được tên V Pro, thì dừng ngay.

## Chạy lại

Cần kit của BTC (`track2`, `harbor==0.27.0`), Docker và `.env.team`. Trong thư mục kit, Python 3.13:

```bash
pip install . -r <repo>/harness/requirements.lock
export PYTHONPATH=<repo>/harness PYTHONUTF8=1
track2 run -p tasks/examples --agent-import-path bengbeng.agent:HarnessAgent -n 1
track2 batch run --batch-id <mã mới> --agent-import-path bengbeng.agent:HarnessAgent -n 1
```

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `HARNESS_PROFILE` | `private` | Giới hạn của BTC. `private`: 120.000 / 100.000 / 80.000 token mỗi phút cho V Flash / V Swift / V Pro, 30 request mỗi phút. `public`: 80.000 / 66.700 / 53.300 và 20 request. Đặt `public` khi chạy vòng 1 |
| `HARNESS_STREAM` | bật | `0`: nhận câu trả lời một cục |
| `HARNESS_TOKEN_CAP` | 0 (không đặt) | Trần token; chạm trần thì không gửi thêm request |

Tham số khác của lớp agent (`--ak tên=giá_trị`): `think` (mặc định `medium`), `gui_think`, `read_model`, `read_again` (model đọc lại trang mờ, mặc định V Swift), `trim` (mức rút gọn lịch sử, 0 là như V3).

## Kiểm thử, không gọi gateway thật

```bash
cd harness && for t in test_llm test_agent test_verdict test_v3 test_v4; do python -m unittest tests.$t; done
for t in WebTest ToolsTest SiteV3Test ProbeV3Test X11V3Test CageV4Test PrivateV4Test BehindV4Test MadeV4Test DeskV4Test SmallV4Test DialogV4Test; do docker run --rm --network none -v "$PWD:/h:ro" <image env-base trong IMAGES.txt> bash /h/tests/box_test.sh $t; done
```

`tests/synth/make.py` và `tests/synth/scenes.py` sinh 10 đề tổng hợp tự viết kèm bộ chấm. Chạy thử bằng `track2 run -p <thư mục đề>`.

## Thư viện bên thứ ba

`box/openpyxl.pyz` đóng gói nguyên bản openpyxl 3.1.5 (MIT) và et_xmlfile 2.0.0 (MIT, một phần theo giấy phép Python), kèm nguyên văn giấy phép trong tệp.
