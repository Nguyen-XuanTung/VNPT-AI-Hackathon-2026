Trung tâm Kiểm nghiệm nước sinh hoạt cần kết luận các mẫu nước nhận trong tháng 11/2026. Tài liệu trong `/app/files/`:

- `quy_dinh_05_danh_gia_mau_nuoc.pdf`: quy định đánh giá; `cong_van_31_bo_sung.docx`: công văn điều chỉnh.
- `so_nhan_mau.xlsx`: sổ nhận mẫu; `ket_qua_do.csv`: kết quả đo (phân cách `;`, dấu thập phân là dấu phẩy).

Ghi `/app/output/ket_luan.json`:

```json
{
  "mau": [{"ma_mau": "M26-...", "ket_luan": "DAT" | "KHONG_DAT" | "LAY_LAI", "khong_dap_ung": ["<mã chỉ tiêu>", ...]}, ...],
  "tong_hop": {"DAT": <số mẫu>, "KHONG_DAT": <số mẫu>, "LAY_LAI": <số mẫu>}
}
```

`khong_dap_ung` liệt kê đủ mã các chỉ tiêu không đáp ứng giới hạn (thứ tự tuỳ ý); mẫu `DAT` và `LAY_LAI` ghi mảng rỗng. Mỗi mẫu cần kết luận xuất hiện đúng một lần. Không sửa tệp trong `/app/files/`.
