Phòng Tổ chức cần kết quả xét thi đua năm 2026. Tài liệu trong `/app/files/`:

- `nhan_su_2026.xlsx`: danh sách nhân sự, điểm quý và các điều động;
- `nghi_khong_phep.csv`: nghỉ không phép trong năm; `thong_bao_cham_cong.txt`: thông báo về dữ liệu này;
- `quyet_dinh_ky_luat.csv`: các quyết định kỷ luật;
- `quy_che_thi_dua.pdf`, `quyet_dinh_sua_doi.docx`: quy định xét.

Tính điểm năm và danh hiệu của mọi người trong sheet `Nhân sự` (kể cả người không được xét), cùng sĩ số và chỉ tiêu CSTD của từng đơn vị. Ghi `/app/output/thi_dua.json`:

```json
{"nhan_vien": {"<Mã NV>": {"diem_nam": <số, tối đa 2 chữ số thập phân>, "danh_hieu": "CSTD" | "LDTT" | "KHONG"}},
 "don_vi": {"<tên đơn vị>": {"si_so": <số nguyên>, "chi_tieu": <số nguyên>}}}
```

Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`.
