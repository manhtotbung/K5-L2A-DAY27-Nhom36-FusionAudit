# Báo cáo cá nhân — NguyenThanhTai-2A202603038

## 1. Thông tin thành viên

- Họ tên: Nguyễn Thành Tài
- MSSV: 2A202603038
- Email: thanhtai5223@gmail.com
- Bí danh & vai trò trong nhóm: `P4` — Trưởng QC (kiểm chứng cờ `sequence_03` & `sequence_04`, lập Phiếu QC 6 `ket-qua/qc6.csv`, chốt quyết định đơn vị nhỏ nhất `ket-qua/decision.md`)

## 2. Phần việc phụ trách và đóng góp cụ thể

- Ngưỡng đã đề xuất và con số làm căn cứ: Tham gia rà soát và đồng thuận bộ ngưỡng `ket-qua/thresholds.yaml` cùng P1 dựa trên phân bố `sequence_01..04`, đặc biệt tập trung vào hai nhóm ngưỡng liên quan trực tiếp đến `sequence_03` & `sequence_04`: `moving_px: 6.0` (11 camera không lỗi sync có chênh lệch `moving - static <= 4.48 px`, riêng `seq03/cam05` vọt lên `6.3–13.8 px`, trung vị `9.7 px`), `v_max_car_ms: 45` (xe chạy thật `<= 14.07 m/s`, cặp ID swap `T4/T6` trên `seq03` nhảy `84.4–84.5 m/s`), `no_support_frames: 3` (40/41 track thật có `>= 336` điểm LiDAR/frame, riêng ghost box `seq04 T90` có `0` điểm suốt `8` frame `f4–11`), và `iou_min: 0.60` (mọi box sạch trong khung ảnh có `IoU >= 0.816`, còn ghost box rơi xuống `0.04`).
- Một cờ đã xem trên CVAT (seq / frame / track / camera, đúng hay sai, vì sao): Cờ `moving_only` trên `sequence_03 / cam05` (đoạn `f0–9`, giá trị `moving-static 9.7 px`) — **đúng (`yes`)**. Khi đối chiếu trực tiếp tại `frame 3` trên `cam05`, xe đỗ `track 1` (`0.54 m/s`, `376` điểm LiDAR) khớp sát ảnh (`3.05 px`, `IoU = 0.971`), trong khi xe chạy `track 10` (`12.88 m/s`, `355` điểm LiDAR) lệch tới `92.26 px` (`IoU = 0.347`); kiểm chéo cùng `track 10` tại `frame 3` trên `cam01` lại khớp bình thường (`6.25 px`, `IoU = 0.916`). Nhờ đó xác nhận lỗi đồng bộ thời gian (`SNS`/`PRC`) cô lập riêng ở `cam05`.
- Một lần đổi ý khi thấy số liệu mới: Ban đầu khi thấy `flags_04.csv` báo hai cờ `iou_2d_3d_low` (`med IoU 0.04`) gắn với `cam01` và `cam05`, tôi dự định gán lỗi cảm biến/chiếu cho hai camera này trong `qc6.csv`. Tuy nhiên khi đối chiếu bảng độ lệch toàn camera (`cam01` `2.58/2.09 px`, `cam05` `3.08/2.31 px`, `CUSUM = 0`) cùng số điểm LiDAR của `track 90` (`0` điểm suốt `f4–11`) và ảnh chiếu rơi vào khoảng trống không có xe (`148–157 px`), tôi đổi sang gán mã gốc `LBL` (ghost box, chấp nhận `MDL`) và tách rõ trong `decision.md`: cảm biến `cam01`/`cam05` sạch, chỉ cần xóa `track 90` (`f4–11`) và sửa chiều dài `track 5` (`l = 9.50 m`).
- Dấu hiệu tin nhất để phân biệt calibration và đồng bộ: So sánh trực tiếp độ lệch hình chiếu (px) giữa **xe đỗ và xe chạy trên cùng một camera và cùng một frame**, kết hợp hệ số hồi quy tuyến tính `residual_px = a * speed_ms + b`. Nếu cả xe đỗ lẫn xe chạy cùng lệch một lượng tương đương (`a ≈ 0`, `b` nhảy vọt — như `seq01/cam03` f8–19: `18.71` vs `20.53 px`, `a = -0.10`, `b = 20.70 px`; `seq05/cam01` f12–19: `13.40` vs `12.41 px`, `a = -0.27`, `b = 14.76 px`) thì chắc chắn là **lệch calibration (`SNS`)**. Nếu xe đỗ khớp nền (`~2 px`) còn xe chạy lệch tăng tỷ lệ thuận theo tốc độ (`a > 0`, `b` nhỏ — như `seq03/cam05` f0–13: `2.01` vs `11.11 px`, `a = +2.15 px/(m/s)`, `b = 0.91 px`, trễ `~251.7 ms`) thì là **lệch đồng bộ thời gian (`SNS`/`PRC`)**.

## 3. Bằng chứng

- Các dòng đã ghi / phụ trách trong `ket-qua/`:
  - Kiểm chứng toàn bộ `8/8` cờ và điền `checked=yes, correct=yes` cho `ket-qua/flags_03.csv` (`4` cờ: `moving_only` `cam05`, `yaw_flip` `track 2`, `implied_speed` `track 4` & `track 6`) và `ket-qua/flags_04.csv` (`4` cờ: `size_plausible` `track 5`, `no_support` `track 90`, `iou_2d_3d_low` `cam01`/`cam05` `track 90`).
  - Thực hiện `10` lượt mở ảnh/đối chiếu (`7` lượt `sequence_03`, `3` lượt `sequence_04`, mỗi track `<= 2` lượt) và bàn giao cho P3 ghép vào dòng `10–19` của `ket-qua/audit_log.csv` (`reviewer=P4`).
  - Lập trọn bộ `15` dòng Phiếu QC 6 (`sequence_01..05` × `cam01/03/05`) trong `ket-qua/qc6.csv` và bảng quyết định bàn giao theo đơn vị nhỏ nhất trong `ket-qua/decision.md`, đạt 0 lỗi khi kiểm tra chéo với `check_qc6()` của `labkit`.

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời: Lỗi nằm ở **đồng bộ thời gian (time-sync)** giữa camera và LiDAR (dấu thời gian khung ảnh lệch so với quét LiDAR khiến vật thể đứng yên không dịch chuyển nên vẫn khớp ảnh, còn xe đang chạy đã đi thêm quãng đường `v * Δt` nên hình chiếu 3D bị lệch so với ảnh 2D). Mã nguyên nhân gốc là **`SNS`** (cảm biến/đồng hồ phần cứng) hoặc **`PRC`** (quy trình ghép timestamp dữ liệu).
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời: Khóa ngưỡng (qua tag `lock-d27`) trước khi chạy tập hold-out `sequence_05` nhằm tránh **rò rỉ dữ liệu kiểm tra (data leakage)** và **chỉnh ngưỡng quá khớp (overfitting)** vào lỗi đã biết. Nếu được phép xem `sequence_05` rồi mới sửa ngưỡng hoặc thêm luật, kết quả Precision/Recall không còn phản ánh năng lực tổng quát hóa thật của bộ kiểm tra trên dữ liệu mới.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời: Hai nguyên nhân phổ biến nhất là: (1) **Nhầm/tráo ID giữa hai track (`ID swap`)** khiến cùng một `track_id` nhảy từ xe này sang xe khác giữa hai frame liên tiếp, hoặc (2) **lỗi vị trí tâm/nhảy box đơn lẻ (box jump / nhầm đối tượng)** do người gán nhãn hoặc tracker kéo nhầm cuboid sang vị trí xa (hoặc lỗi bước `timestamp` `dt` bất thường). **Một lượt mở ảnh để phân biệt:** mở đúng **frame sau bước nhảy** trên camera thấy rõ cả vị trí cũ lẫn vị trí mới của track đó — nếu thấy một `track_id` khác vừa nhảy ngược về đúng xe cũ (hoán đổi vị trí & kích thước 2 chiều như `T4 <-> T6` ở `seq03` f12 hay `T3 <-> T8` ở `seq05` f15) thì là **ID swap**; nếu xe cũ mất nhãn hoặc cuboid bị đặt lệch ra ngoài không có xe khác đổi chỗ thì là **lỗi nhảy vị trí/gán nhãn đơn lẻ**.
