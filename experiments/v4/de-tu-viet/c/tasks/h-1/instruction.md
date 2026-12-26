Ban quản lý khu căn hộ Lam Viên cần bảng phí dịch vụ kỳ tháng 11/2026. Tài liệu trong `/app/files/`:

- `quy_dinh_thu_phi.docx`: quy định thu phí; `thong_bao_14_2026.pdf`: thông báo điều chỉnh.
- `so_lieu_ky_11_2026.xlsx`: danh sách căn hộ hai tháp, danh sách xe gửi, chỉ số nước.

Lập tệp `/app/output/bang_phi.xlsx` có một sheet tên `Kỳ 11-2026`, dòng đầu là tiêu đề, các cột đúng thứ tự:
`Mã căn`, `Phí quản lý`, `Phí gửi xe`, `Tiền nước`, `Tổng`.

Mỗi căn thuộc diện thu phí một dòng (mã căn dạng `A-0301`), tiền ghi bằng số nguyên đồng, khoản không phát sinh ghi `0`. Không thêm dòng cộng. Không sửa tệp trong `/app/files/`.
