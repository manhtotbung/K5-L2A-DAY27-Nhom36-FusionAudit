# Báo cáo cá nhân — Lương Đức Mạnh (`2A202603155`)

## 1. Thông tin thành viên

- Họ tên: Lương Đức Mạnh
- MSSV: `2A202603155`
- Email: `369ldmanh@gmail.com`
- Bí danh & vai trò trong nhóm: `P1` — Trưởng guideline, chốt ngưỡng (`ket-qua/thresholds.yaml`), nâng cấp luật Nhánh B (`scripts/fusion_checks_l2.py`) và phân tích định lượng Nhánh C (CUSUM, hồi quy tốc độ, ước lượng Recall) cho Nhóm 36 (`L2A`).

## 2. Phần việc phụ trách và đóng góp cụ thể

- **Ngưỡng đã đề xuất và con số làm căn cứ:**
  - Giữ nguyên tiêu chí lô `calib_deg: 0.5` (11/12 camera không lỗi calib đạt tối đa `0.254°`, riêng `sequence_01/cam03` f8–19 vọt lên `1.03–1.16°`, trung vị `1.10°`).
  - `calib_min_frames: 3`: nhiễu đơn lẻ trên các chuỗi sạch chỉ kéo dài tối đa `1` frame (`sequence_02/cam03,cam05` f1; `sequence_04/cam01` f16), còn 2 lỗi camera thật kéo dài `10–12` frame liên tiếp.
  - `moving_px: 6.0` và `moving_speed_ms: 2.0`: phân bố tốc độ tách rạch ròi giữa 25 track xe đỗ (`0.00–0.75 m/s`) và 16 track xe chạy (`6.77–13.36 m/s`); độ chênh `moving - static` của 11 camera không lỗi sync đều `≤ 4.48 px` (`sequence_01/cam03` calib chỉ `≤ 3.85 px`), còn `sequence_03/cam05` lỗi đồng bộ đạt `6.3–13.8 px` (trung vị `9.7 px`).
  - `size_cv: 0.05`, `yaw_jump_deg: 90`, `v_max_car_ms: 45`, `no_support_frames: 3`: đặt đúng khoảng trống phân bố (`38/41` track `size_cv = 0.0000`, 2 track swap ID `0.021`, 1 track drift `0.1111`; `40/41` track `yaw = 0°` vs `180°`; bước vận tốc xe thường `≤ 14.07 m/s` vs swap ID `84.4–84.5 m/s`; `40/41` track có `≥ 336` điểm LiDAR/frame vs ghost `0` điểm suốt `8` frame).
  - Thêm 2 luật Nhánh B trong `scripts/fusion_checks_l2.py`: `iou_2d_3d_low` (`iou_min: 0.60`, chỉ xét box chiếu nằm trọn khung ảnh; mọi box sạch trên `sequence_01..04` đạt IoU `≥ 0.816`) và `physics_check` (đáy cuboid so với `z = -1.8 ± 0.35 m` và góc `yaw–vận tốc ≤ 60°` cho xe chạy), đảm bảo **0 cờ giả trên `sequence_02` sạch**.
- **Một cờ đã đối chiếu trực tiếp từ số liệu hình chiếu (sequence / frame / track / camera):**
  - `sequence_01 / frame 8–19 / track 7 / cam03` (`calib_step = 1.10 deg` và `iou_2d_3d_low = med IoU 0.52`): **Đúng**. Trước frame 8 (`f0–7`), độ lệch toàn camera chỉ `1.2–3.0 px` (`≤ 0.17°`); sang đúng frame `8`, cả xe đỗ (`18.71 px`) lẫn xe chạy (`20.53 px`) trên `cam03` đồng loạt nhảy lệch ~19 px (`~1.09°`), trong khi `cam01` và `cam05` cùng thời điểm vẫn giữ `~2.1–2.4 px`.
- **Một lần đổi ý khi thấy số liệu mới:**
  - Ban đầu tôi định thêm luật kiểm tra hai cuboid chồng lấn XY (`dist < 3.0 m`) vào `physics_check` và tính `iou_2d_3d_low` trên mọi box chiếu kể cả sát mép ảnh. Sau khi đo thực tế trên `sequence_01..04`, tôi thấy 2 xe chạy sạch ở `sequence_02` (`track 7` & `track 9`) có lúc chỉ cách nhau `1.28 m` (sẽ gây cờ giả trên chuỗi sạch), và các box bị cắt mép trái (`x0 < 0`, như `sequence_03/cam05 track 8` f12–15) bị tụt IoU giả do detector 2D cắt tại biên ảnh. Vì vậy tôi bỏ điều kiện chồng lấn XY, thay bằng kiểm tra mặt phẳng đất + hướng vận tốc, và chỉ tính `iou_2d_3d_low` khi box chiếu nằm trọn trong `[0, W] × [0, H]`, giúp giảm cờ giả về `0` trên `sequence_02`.
- **Dấu hiệu tin nhất để phân biệt calibration và đồng bộ:**
  - So sánh **xe đỗ và xe chạy trên cùng một camera ở cùng frame**, định lượng bằng hồi quy tuyến tính `residual_px = a * speed_ms + b`: lỗi **Calibration (`SNS`)** làm tăng vọt hệ số chặn `b` còn độ dốc `a ≈ 0` (`sequence_01/cam03` f8–19: `a = -0.10`, `b = 20.70 px`, xe đỗ `18.71 px` vs xe chạy `20.53 px`, CUSUM bắt đúng điểm đổi tại `f8`); ngược lại lỗi **Đồng bộ thời gian (`SNS`/`PRC`)** giữ `b` sát nền còn độ dốc `a > 0` rõ rệt (`sequence_03/cam05` f0–13: `a = +2.15 px/(m/s)`, `b = 0.91 px`, xe đỗ `2.01 px` vs xe chạy `11.11 px`, hồi quy theo `dpix/dt` cho độ trễ `Δt ≈ 251.7 ms`, `R^2 = 0.866`).

## 3. Bằng chứng

- `ket-qua/thresholds.yaml`: toàn bộ 6 ngưỡng bắt buộc kèm `# lý do:` định lượng và tham số cho 2 luật Nhánh B (đã khóa tại tag `lock-d27` commit `7ddf5a1`, vượt `labkit --checkpoint thresholds` với `0` lỗi).
- `scripts/fusion_checks_l2.py`: bổ sung 2 luật `@rule("iou_2d_3d_low")` và `@rule("physics_check")`. Kết quả xác nhận toàn đợt (`ket-qua/check_report.md` & `ket-qua/flags_holdout.csv`): đạt **Precision `15/15` (`100%`)** gồm `11/11` trên tập thực hành `sequence_01..04` (`0` cờ giả trên `sequence_02` sạch) và `4/4` trên tập hold-out `sequence_05` chạy 1 lần sau `lock-d27`; riêng luật mới `iou_2d_3d_low` đạt **`4/4`** (bắt chéo cả `sequence_05/cam01 track 9`, `med IoU 0.58`) và `physics_check` giữ **`0/0`** (0 cờ giả trên cả `sequence_02` và `sequence_05`).
- `ket-qua/branch_c_analysis.json`: bảng độ lệch xe đỗ/chạy 12 cặp `(sequence, camera)`, điểm đổi CUSUM (`f8` trên `sequence_01/cam03`, mở rộng trên `sequence_05/cam01` tại `f13` tăng từ `f12`), kết quả hồi quy tốc độ & ước lượng `Δt ≈ 251.7 ms` trên `sequence_03/cam05`, kế hoạch lượt kiểm chứng tối ưu (toàn đội thực dùng `25/30` lượt), và **Recall ước lượng Nhánh C toàn đợt `9/9`** (`7/7` lỗi độc lập trên `sequence_01..04` + `2/2` trên `sequence_05`; ghi rõ là ước lượng vì không có nhãn chuẩn độc lập ngoài).

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời: Lỗi nhiều khả năng là **lệch đồng bộ thời gian (time-sync)** giữa camera và LiDAR (dấu chuẩn của cảm biến/pipeline ghi nhận timestamp lệch nhau, mã nguyên nhân **`SNS`** nếu do đồng hồ cảm biến/trigger phần cứng hoặc **`PRC`** nếu do quy trình đóng gói/ghép timestamp). Vì xe đỗ không đổi vị trí trong khoảng trễ `Δt` nên vẫn khớp ảnh, còn xe chạy dịch đi một đoạn `v · Δt` khiến hình chiếu 3D lệch tỷ lệ thuận với vận tốc.
2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời: `sequence_05` là tập kiểm chứng ẩn (hold-out) dùng để đo năng lực tổng quát thực sự của bộ ngưỡng và bộ luật trên dữ liệu mới chưa từng nhìn thấy. Nếu chạy `sequence_05` trước rồi quay lại chỉnh ngưỡng/luật cho "đẹp số" sẽ gây rò rỉ dữ liệu (overfitting vào tập kiểm tra), làm sai lệch đánh giá Precision/Recall và không chứng minh được quy trình vận hành tin cậy khi ra dữ liệu sản xuất thật.
3. **Cờ `implied_speed` báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời: Hai nguyên nhân phổ biến nhất là: (1) **Đổi mã track (ID switch / swap)** giữa hai xe nằm cách nhau vài mét ở hai frame liên tiếp (như `track 4` và `track 6` tại `sequence_03` frame 11–12 nhảy `84 m/s`), hoặc (2) **Một frame đặt sai vị trí cuboid / nhảy tâm đột ngột (outlier 1 frame)** rồi frame sau quay lại đúng chỗ (hoặc box nhảy sang xe/vật thể khác không phải hoán đổi cặp). Chỉ cần **1 lượt mở cặp frame liên tiếp `f` và `f+1` trên cùng góc nhìn BEV/camera** (hoặc kiểm tra vị trí của các track lân cận tại đúng frame nhảy `f+1`): nếu thấy tại `f+1` xuất hiện một `track_id` khác chiếm đúng vị trí cũ của track này thì là **ID switch**, còn nếu vị trí cũ trống trơn và cuboid bị văng ra khỏi cụm điểm xe thật thì là **lỗi đặt hộp 1 frame**.
