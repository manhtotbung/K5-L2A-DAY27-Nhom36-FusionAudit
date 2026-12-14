# Báo cáo cá nhân — DoPhuongManh-2A202603148

## 1. Thông tin thành viên

- Họ tên: Đỗ Phương Mạnh
- MSSV: 2A202603148
- Email: dophuongmanh.khlmr@gmail.com
- Bí danh & vai trò trong nhóm: P2 — Người chạy lệnh, quản trị repo fork (`manhtotbung/K5-L2A-DAY27-Nhom36-FusionAudit`), khóa tag `lock-d27`, chạy hold-out `sequence_05` và phát triển công cụ điểm cộng `ket-qua/tinh-nang/fusion_audit_radar.py`

## 2. Phần việc phụ trách và đóng góp cụ thể

- Ngưỡng đã đề xuất và con số làm căn cứ: Đề xuất giữ nguyên tiêu chí lô `calib_deg: 0.5` (≈ 8,73 px với tiêu cự `fx = 1000 px`), phối hợp với P1 chốt `size_cv: 0.05` (trên 41 track của 4 sequence thực hành có 38/41 track đạt `size_cv = 0.000`, 2 track swap ID ở `sequence_03` là `0.0208–0.0210` và track 3 ở `sequence_01` vọt lên `0.1111`), và `moving_px: 6.0` (chênh lệch xe chạy − xe đỗ trên chuỗi sạch `sequence_02` tối đa chỉ ~1,5 px, còn `sequence_03/cam05` vọt lên `9,7 px`).
- Một cờ đã xem / kiểm chứng (`seq / frame / track / camera`, đúng hay sai, vì sao): `sequence_01 / frame 8 / track 5 & track 7 / cam03` (cờ `calib_step`): **Đúng**. Tại frame 7 trước bước nhảy, độ lệch trung vị chỉ ~`0,8 px`; từ frame 8–19 cả xe đỗ (`18,71 px`) lẫn xe chạy (`20,53 px`) cùng lệch bậc thang. Khi chạy phép quét bù góc xoay trong `fusion_audit_radar.py`, góc bù `-0,90°` kéo độ lệch trung vị xe đỗ từ `18,71 px` rơi về `2,24 px`, xác nhận `cam03` bị xoay lệch `+0,90°` (`SNS`).
- Một lần đổi ý khi thấy số liệu mới: Ban đầu thấy `sequence_03 / track 4` và `track 6` chỉ có `size_cv = 0.0208` và `0.0210` nên định bỏ qua nhóm kích thước, nhưng khi chạy bộ kiểm tra thấy cả hai cùng nhảy `implied_speed = 84 m/s` đúng tại frame `11–12` mới nhận ra hai xe đổi ID cho nhau làm kích thước trung bình của track dịch nhẹ theo xe mới.
- Dấu hiệu tin nhất để phân biệt calibration và đồng bộ: So sánh song song **xe đỗ và xe chạy** trên cùng camera và cùng đoạn frame, kết hợp hệ số dốc hồi quy `residual = a * speed + b`. Nếu xe đỗ và xe chạy lệch gần bằng nhau (`a ≈ 0`, `b` nhảy bậc — như `sequence_01/cam03`: đỗ `18,71 px`, chạy `20,53 px`, `a = -0,10`) thì là lỗi **calibration (`SNS`)**; nếu xe đỗ khớp còn xe chạy lệch mạnh tỉ lệ thuận với tốc độ (`a > 0`, `b ≈ 0` — như `sequence_03/cam05`: đỗ `1,93 px`, chạy `12,48 px`, `a = +2,166 px/(m/s)`) thì là lỗi **đồng bộ thời gian (`SNS`/`PRC`)**.

## 3. Bằng chứng

- Các tệp phụ trách chính trong `ket-qua/`:
  - `ket-qua/track_health_01.csv` đến `ket-qua/track_health_04.csv` (chạy bằng `python -m labkit --health` sau khi xác minh môi trường bằng `check_setup.py --data data`).
  - Bản gốc `ket-qua/flags_01.csv` đến `ket-qua/flags_04.csv` và `ket-qua/flags_holdout.csv` (chạy 1 lần sau tag `lock-d27`).
  - Bộ công cụ điểm cộng Xưởng tính năng CVAT: `ket-qua/tinh-nang/fusion_audit_radar.py`, `ket-qua/tinh-nang/radar_report.html`, `ket-qua/tinh-nang/metrics_before_after.json`, `ket-qua/tinh-nang/router_candidates.csv` — giảm số frame phải duyệt từ `80` xuống `9/80` frame (giảm `88,8%`) và định tuyến còn `12/240` lượt ảnh (phủ `8/8` cờ trên 4 sequence thực hành, chừa `18/30` lượt quỹ cho hold-out).
  - Kiểm định mốc tự động qua `python -m labkit --checkpoint` (team, thresholds, flags, holdout, submit) và quản trị tag `lock-d27`.

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời: Lỗi nhiều khả năng là **lệch đồng bộ thời gian (time-sync)** giữa thời điểm chụp ảnh camera và thời điểm quét LiDAR/gán nhãn cuboid, vì vật đứng yên không thay đổi vị trí theo thời gian nên vẫn khớp ảnh, còn vật di chuyển bị trượt theo chiều chuyển động tỉ lệ với vận tốc. Mã nguyên nhân gốc: **`SNS`** (lỗi đồng bộ từ phần cứng/cảm biến) hoặc **`PRC`** (lỗi ghép timestamp trong pipeline xử lý dữ liệu).
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời: Phải khóa ngưỡng tại tag `lock-d27` trước khi mở `sequence_05` để bảo đảm **tính khách quan của tập kiểm tra độc lập (hold-out)**, tránh rò dữ liệu (data leakage) và overfitting ngưỡng theo lỗi của chính tập kiểm tra. Chỉ khi chạy đúng một lần bằng bộ ngưỡng đã chốt trước, kết quả trên `sequence_05` mới phản ánh đúng năng lực tổng quát hóa của bộ auto-QC trên lô dữ liệu mới ngoài thực tế.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời: Hai nguyên nhân có thể là: (1) **Đổi ID (ID swap)** giữa hai xe khác nhau ở hai frame liên tiếp khiến tâm track "nhảy cóc" sang vị trí xe bên cạnh, hoặc (2) **Gán sai vị trí cuboid / nhảy box lỗi** (hoặc nối nhầm track qua khoảng mất dữ liệu) làm một cuboid bị đặt sai chỗ ở một frame đơn lẻ. Để phân biệt chỉ bằng **1 lượt mở ảnh**, mở đúng frame xảy ra cú nhảy (frame `t` trên camera thấy rõ vị trí mới của track đó) và đối chiếu hình chiếu cuboid với thân xe trên ảnh cùng điểm LiDAR: nếu cuboid mới đang ôm khít một **chiếc xe khác** có sẵn trên đường thì là **ID swap (`LBL`)**; nếu cuboid mới nằm lệch hẳn khỏi thân xe ban đầu hoặc rơi vào khoảng trống không đúng vật thể thì là **lỗi đặt box / nối track sai (`LBL`/`PRC`)**.
