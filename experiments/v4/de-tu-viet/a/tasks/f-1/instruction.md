Trung tâm bảo hành cần kết luận các yêu cầu tiếp nhận từ 01/07/2026 đến 31/10/2026. Tài liệu trong `/app/files/`:

- `yeu_cau_bao_hanh.xlsx`: yêu cầu, danh mục mã lỗi, các lần điều chỉnh;
- `thiet_bi_da_ban.csv`: thiết bị đã bán;
- `chinh_sach_bao_hanh.pdf`, `phu_luc_02.docx`, `cong_van_143.txt`: quy định áp dụng.

Với từng yêu cầu ở sheet `Yêu cầu`, xác định kết luận và số tiền khách phải trả theo các quy định trên. Ghi `/app/output/bao_hanh.json`:

```json
{"yeu_cau": {"<Mã YC>": {"ket_luan": "LOAI" | "MIEN_PHI" | "HO_TRO" | "THU_PHI", "khach_tra": <số nguyên, đồng>}},
 "tong_khach_tra": <tổng khach_tra của mọi yêu cầu>, "so_mien_phi": <số yêu cầu MIEN_PHI>}
```

Phải có đủ mọi yêu cầu, không trả tiền thì ghi `0`. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`.
