# Team · Day 27

## Thông tin nhóm

- Tên nhóm (mã nhóm): Nhom36
- Lớp / Level: L2A
- Nhánh thực hiện: C
- Repo nhóm: `K5-L2A-DAY27-Nhom36-FusionAudit`

## Thành viên

Điền đầy đủ thành viên (4–5 người). Dùng cột `Bí danh` (`P1` … `P5`) khi ghi cột `reviewer` trong `ket-qua/audit_log.csv`.

| STT | Họ tên | MSSV | Email | Bí danh | Vai trò |
| --: | ------ | ---- | ----- | ------- | ------- |
|   1 | Lương Đức Mạnh | 2A202603155 | 369ldmanh@gmail.com | P1 | Trưởng guideline (chốt ngưỡng `thresholds.yaml`, ghi lý do từ phân bố) |
|   2 | Đỗ Phương Mạnh | 2A202603148 | dophuongmanh.khlmr@gmail.com | P2 | Người chạy lệnh (`labkit`, `fusion_checks_l2.py`, giữ tên tệp) |
|   3 | Phạm Hữu Hưng | 2A202603087 | hwngt1412@gmail.com | P3 | Trưởng nhật ký (`audit_log.csv`, giữ quỹ 30 lượt; kiêm Điều phối nếu nhóm 4) |
|   4 | Nguyễn Thành Tài | 2A202603038 | thanhtai5223@gmail.com | P4 | Trưởng QC (`qc6.csv`, kiểm mỗi nhận định có một con số) |
|   5 | Nguyễn Thị Minh Trang | 2A202603107 | nguyenmtrang7203@gmail.com | P5 | Điều phối (giữ giờ, 5 slide) |

Chia sequence 01–04 cho các máy: một sequence chỉ nằm trên một máy CVAT; ai mở ảnh của sequence nào thì sang máy đó. Trưởng nhật ký là người duy nhất ghi `audit_log.csv` để quỹ 30 lượt không bị đếm trùng.

## Ghi nhận T1 · Ba nhân chứng (frame 0, sequence 01)

- Xe đỗ track: track 5 (`0,46 m/s`, `379` điểm LiDAR trong box) — khớp cả 3 camera: `cam01` lệch `0,62 px`, `cam03` lệch `2,58 px`, `cam05` lệch `0,72 px`.
- Xe chạy track: track 7 (`13,05 m/s`, `380` điểm LiDAR trong box) — khớp cả 3 camera: `cam01` lệch `0,78 px`, `cam03` lệch `2,95 px`, `cam05` lệch `2,27 px`.
- Nhân chứng đang bất đồng (nếu có): không có tại frame 0 — `sequence_01` toàn bộ 10 track có `364–383` điểm LiDAR và độ lệch chiếu `0,34–3,43 px` trên cả 3 camera `cam01/cam03/cam05`; bước nhảy calibration `cam03` chỉ bắt đầu từ frame 8.

## Cá nhân

Mỗi thành viên tạo một báo cáo riêng trong `report/team/` theo dạng:

```text
report/team/MSSV_HoTen.md
```

Ví dụ: `report/team/2A20260001_NguyenVanAn.md`.
