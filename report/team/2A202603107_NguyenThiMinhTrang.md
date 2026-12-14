# Báo cáo cá nhân — NguyenThiMinhTrang-2A202603107

## 1. Thông tin thành viên

- Họ tên: Nguyễn Thị Minh Trang
- MSSV: 2A202603107
- Email: nguyenmtrang7203@gmail.com
- Bí danh & vai trò trong nhóm: P5 — Điều phối (giữ giờ 180 phút, `TEAM.md`, `group_report.md`, `present.pdf`, `cvat_features.md`)

## 2. Phần việc phụ trách và đóng góp cụ thể

- Hoàn thiện `TEAM.md`: đủ 5 thành viên kèm MSSV, email, bí danh P1–P5 và vai trò; điền mục Ghi nhận T1 theo dõi P3; `python -m labkit --checkpoint team` đạt 0 lỗi.
- Soạn `ket-qua/cvat_features.md`: nhật ký 3 chỗ đau có số đo (60 lượt ảnh/sequence, ~14 click tới frame cờ, 2–3 phút/track đếm điểm LiDAR), 3 thẻ tính năng gắn lỗi thật của nhóm (`seq01/cam03` calib ~19–28 px, `seq03/cam05` đồng bộ, `seq01/track3` size_cv 0,111, `seq03/track2` yaw 180°, `seq04/track90` ghost), và mục "Tính năng đã làm thật" chép số đo trước/sau của `fusion_audit_radar.py` (80 frame/240 lượt → 9 frame/12 lượt, giảm 88,8%/95,0%).
- Tổng hợp `report/team/group_report.md` và xuất `ket-qua/present.pdf` 6 slide 16:9 từ số liệu thật trong `ket-qua/` (slide ngưỡng lock-d27, precision, calib vs đồng bộ, hold-out, bảng quyết định, điểm cộng +10).
- Soát 5 báo cáo cá nhân trước phút 130, nhắc xóa dấu `...` và đảm bảo đủ `<MSSV>_<HoTen>.md` trước khi P2 chạy `checkpoint submit`.
- Một lần đổi ý khi thấy số liệu mới: ban đầu định chỉ liệt kê cờ theo luật mặc định, sau khi `fusion_audit_radar.py` cho thấy 8/8 cờ được định tuyến trong 12 lượt nên đưa bộ định tuyến thành thẻ tính năng ưu tiên cao nhất (⭐⭐⭐).

## 3. Bằng chứng

- `TEAM.md` (commit `7bee247`)
- `ket-qua/cvat_features.md`
- `report/team/group_report.md`, `ket-qua/present.pdf` (hoàn thiện ở phút 115–128)
- `report/team/2A202603107_NguyenThiMinhTrang.md` (tệp này)

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời: nhiều khả năng ở đồng bộ thời gian camera–LiDAR (mã `SNS`, hoặc `PRC` nếu là lệch pha). Vì vật đứng yên vẫn khớp ảnh chứng tỏ ngoại suy camera đúng, chỉ vật chuyển động bị lệch — đúng chữ ký của `seq03/cam05` trong dữ liệu nhóm (xe đỗ ~2 px, xe chạy nhảy 5,2–15,5 px).
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời: sequence 05 là hold-out chỉ được chạy đúng 1 lần; nếu chỉnh ngưỡng sau khi thấy kết quả hold-out thì ngưỡng bị overfit và kết quả không còn khách quan. Tag `lock-d27` chốt commit chứa `thresholds.yaml` và `flags_01..04.csv` đã kiểm chứng, Coach chấm hold-out tại đúng commit đó.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời: hai nguyên nhân là (a) ID swap — track bị gán nhầm sang vật khác nên vị trí nhảy giữa hai frame, và (b) lỗi nhãn/box sai làm vận tốc suy ra phi lý. Một lượt mở ảnh tại frame bị cờ (ví dụ `seq03/cam01/f11–12`, track 4 và 6) cho thấy nếu hai khung 3D đổi chỗ cho nhau là ID swap, còn nếu cùng một vật nhưng nhảy xa thì lỗi theo dõi/nhãn.
