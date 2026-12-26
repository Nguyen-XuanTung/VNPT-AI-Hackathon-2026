Kho vật tư số 2 cần ghi sổ tháng 10/2026 từ các phiếu nhập kho đã quét trong `/app/files/phieu_quet/` (mỗi file một trang). Quy định áp dụng: `/app/files/quy_dinh_nhap_kho.docx` và `/app/files/thong_bao_27.txt`.

Xem từng phiếu, xác định cách xử lý rồi cộng số lượng nhập kho của các phiếu được ghi sổ. Ghi `/app/output/nhap_kho.json`:

```json
{"phieu": {"<số phiếu>": "GHI_SO" | "TRA_LAI" | "HUY" | "NGOAI_KY"},
 "nhap_kho": {"<mã hàng>": <tổng số lượng nhập, số nguyên, theo đơn vị tính trên sổ>}}
```

`phieu` có đủ mọi số phiếu xuất hiện trong các bản quét. `nhap_kho` chỉ liệt kê mã hàng có số lượng nhập lớn hơn 0. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`.
