Kế toán cần đối soát cước vận chuyển tháng 10/2026. Tài liệu trong `/app/files/`:

- `van_don_10_2026.xlsx`: vận đơn của công ty và các lần điều chỉnh;
- `khu_vuc.xlsx`: khu vực của nơi nhận;
- `bang_ke_cuoc.csv`, `ghi_chu_bang_ke.txt`: bảng kê nhà vận chuyển gửi và ghi chú kèm theo;
- `hop_dong_cuoc.pdf`, `phu_luc_03.docx`: thỏa thuận về cước.

Tính lại cước đúng của từng vận đơn rồi so với bảng kê. Ghi `/app/output/doi_soat.xlsx` gồm hai sheet:

- `Đối soát`: dòng 1 là tiêu đề `Mã vận đơn`, `KL tính cước (kg)`, `Cước đúng`, `Cước bảng kê`, `Chênh lệch`, `Kết luận`; mỗi vận đơn một dòng, xếp tăng dần theo mã. Mọi số tiền là số nguyên, đơn vị đồng, chưa VAT. `Kết luận` là `KHOP`, `THU_THUA`, `THU_THIEU` hoặc `KHONG_TINH`; vận đơn `KHONG_TINH` ghi khối lượng tính cước và cước đúng bằng 0.
- `Tổng hợp`: không có tiêu đề, cột A là tên, cột B là số. Dòng 1: `Tổng cước đúng`. Dòng 2: `Số tiền đề nghị hoàn`, bằng tổng chênh lệch của các vận đơn `THU_THUA` và `KHONG_TINH`.

Ghi giá trị số, không ghi công thức. Không tạo file khác trong `/app/output`, không sửa file trong `/app/files`.
