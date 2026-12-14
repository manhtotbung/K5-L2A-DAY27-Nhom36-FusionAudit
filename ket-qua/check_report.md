# Bảng đúng/sai của bộ kiểm tra · Day 27 (Nhóm 36 · Level L2A · Nhánh C)

## 1. Bảng Precision theo từng luật trên `sequence_01..04`

| Luật | Sequence | Cờ báo | Đã xem | Đúng | Sai | Precision (đúng/đã xem) | Ghi chú |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| `calib_step` | `sequence_01` | 1 | 1 | 1 | 0 | `1/1` | `cam03` f8–19 (`1.10 deg`); xe đỗ `T2` (`17.74 px`) & xe chạy `T7` (`20.53 px`) cùng lệch sang trái, `cam01` sạch (`1.30 px`) → `SNS` |
| `moving_only` | `sequence_03` | 1 | 1 | 1 | 0 | `1/1` | `cam05` f0–9 (`moving-static 9.7 px`); xe đỗ `T1` khớp (`3.05 px`), xe chạy `T10` lệch `92.26 px`, `cam01` sạch (`6.25 px`) → `SNS`/`PRC` |
| `size_plausible` | `sequence_04` | 1 | 1 | 1 | 0 | `1/1` | `track 5` f0–19 (`l=9.50 m` vượt `[3.0, 6.0] m`, `357 pts`, `IoU 0.643`) → `LBL` |
| `size_drift` | `sequence_01` | 1 | 1 | 1 | 0 | `1/1` | `track 3` f10–19 (`l` phình từ `4.35 m` lên `5.44 m`, `+25.1%`, `IoU` giảm từ `0.959` xuống `0.849`) → `LBL` |
| `yaw_flip` *(trong luật `size_drift`)* | `sequence_03` | 1 | 1 | 1 | 0 | `1/1` | `track 2` f6–9 (lật hướng `180°` từ `-180° -> 0°` rồi trả lại `-180°` ở f10, `388 pts`) → `LBL` |
| `implied_speed` | `sequence_03` | 2 | 2 | 2 | 0 | `2/2` | `track 4` (`84.5 m/s`) & `track 6` (`84.4 m/s`) tại f11–12 hoán đổi vị trí & kích thước cho nhau → ID swap (`LBL`) |
| `no_support` | `sequence_04` | 1 | 1 | 1 | 0 | `1/1` | `track 90` f4–11 (`0` điểm LiDAR, không có xe trên ảnh `cam01`/`cam05`) → ghost box (`LBL`/`MDL`) |
| `iou_2d_3d_low` *(Nhánh B)* | `sequence_01`, `sequence_04` | 3 | 3 | 3 | 0 | `3/3` | Đạt đủ `3/3`: `seq01/cam03 T7` f8–19 (`med IoU 0.52`, lệch calib) và `seq04 T90` `cam01`/`cam05` f4–11 (`med IoU 0.04`, ghost box) |
| `physics_check` *(Nhánh B)* | `sequence_01..04` | 0 | 0 | 0 | 0 | `0/0` (chưa phát sinh) | Đáy `41/41` track nằm trong `[-1.90, -1.71] m` và góc `yaw–vận tốc <= 9.4°`; giữ sẵn để bắt box nổi/chìm hoặc đi ngược chiều trên `sequence_05` |
| **Tổng (`sequence_01..04`)** | **4 sequence** | **11** | **11** | **11** | **0** | **`11/11`** | Quỹ mở ảnh đã dùng **`18/30` lượt** (`P3`: 8 lượt cho `seq01`–`02`; `P4`: 10 lượt cho `seq03`–`04`), dự phòng **`12` lượt** cho hold-out `sequence_05` |

## 2. Sequence sạch (`sequence_02`) và ngưỡng đã chỉnh vì nó

- **`sequence_02` là chuỗi sạch (0 cờ giả trên toàn bộ 8 luật, 0/8 false positive):** Toàn bộ 10 track có `size_cv = 0.0000`, `max_yaw_jump_deg = 0.0°`, độ lệch trung vị theo camera nằm trong `1.60–3.06 px` (`<= 0.237°`), độ chênh `moving - static <= 1.46 px` và `max CUSUM = 0.00`. Nhóm kiểm chứng mẫu 2 lượt trên `sequence_02` f10: xe đỗ `track 5` trên `cam01` khớp `2.56 px` (`IoU = 0.951`, `374 pts`) và xe chạy `track 7` trên `cam05` khớp `1.97 px` (`IoU = 0.956`, `541 pts`), xác nhận sạch hoàn toàn.
- **Các ngưỡng đã chốt/tinh chỉnh nhờ đối chiếu `sequence_02`:**
  1. `calib_min_frames: 3` và `iou_min_frames: 3`: loại bỏ nhiễu đơn lẻ tối đa `1` frame trên chuỗi sạch (`sequence_02/cam03,cam05` f1).
  2. `iou_2d_3d_low` đặt `iou_min: 0.60` và chỉ đánh giá cuboid chiếu nằm trọn trong khung ảnh `[0, W] x [0, H]` (mọi box sạch trên `sequence_02` đạt `IoU >= 0.816`), tránh cờ giả do detector 2D cắt tại biên ảnh.
  3. `physics_check` loại bỏ điều kiện chồng lấn khoảng cách tâm XY `< 3.0 m` (vì 2 xe sạch `track 7` và `track 9` trên `sequence_02` có lúc chỉ cách `1.28 m`), giữ điều kiện mặt đất `z = -1.8 ± 0.35 m` và lệch `yaw–vận tốc > 60°` nên đạt `0` cờ giả trên `sequence_02`.

## 3. Phân biệt đồng bộ và calibration (bảng xe đỗ/chạy, CUSUM & hồi quy Nhánh C)

- **Đối chiếu trực tiếp bằng cặp xe đỗ + xe chạy cùng frame:**
  - **Calibration (`SNS`) trên `sequence_01 / cam03` frame `8–19`:** xe đỗ `track 2` (`0.57 m/s`) lệch sang trái `17.74 px` (`dx = -17.73 px`) và xe chạy `track 7` (`13.05 m/s`) lệch sang trái `20.53 px` (`dx = -20.47 px`) tại cùng frame `10` (toàn đoạn f8–19: xe đỗ trung vị `18.71 px`, xe chạy trung vị `20.53 px`, chênh `+1.82 px`, góc lệch ước lượng `1.089° > 0.5°`), trong khi `cam01` cùng frame `10` khớp `1.30 px` và trước bước nhảy f7 trên `cam03` chỉ `3.03 px`. Hồi quy đoạn lỗi cho độ dốc **`a = -0.1002 ≈ 0`** và hệ số chặn **`b = 20.70 px`** (`R^2 = 0.0124`). **CUSUM** (nền ước lượng từ `sequence_02` sạch: `mu0 = 2.269 px`, `sigma0 = 0.760 px`, `k = 3.0 px`, `h = 10.0 px`) phát hiện chính xác điểm đổi tại **`f8`** (`max CUSUM = 167.14`) với `0` báo giả trên 11 camera còn lại.
  - **Đồng bộ thời gian (`SNS`/`PRC`) trên `sequence_03 / cam05` frame `0–13`:** xe đỗ `track 1` (`0.54 m/s`) khớp ảnh `3.05 px` (`IoU 0.971`), nhưng xe chạy `track 10` (`12.88 m/s`) lệch mạnh `92.26 px` (`IoU 0.347`) tại cùng frame `3` (toàn đoạn f0–13: xe đỗ trung vị `2.01 px`, xe chạy trung vị `11.11 px`, chênh `+9.10 px`), trong khi `cam01` cùng frame `3` khớp `6.25 px` (`IoU 0.916`). Hồi quy đoạn lỗi theo tốc độ 3D cho độ dốc dương rõ rệt **`a = +2.1514 px/(m/s)`** và hệ số chặn sát nền **`b = 0.91 px`** (`R^2 = 0.3121`); hồi quy theo vận tốc chiếu pixel (`dpix/dt`) ước lượng độ trễ **`Δt ≈ 251.7 ms`** (`R^2 = 0.8661`).

| Sequence | Camera | Xe đỗ (med px) | Xe chạy (med px) | Chênh lệch (px) | Max góc (°) | CUSUM báo tại frame | Hệ số dốc `a` (px/(m/s)) | Hệ số chặn `b` (px) | `R^2` |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| `sequence_01` | `cam01` | 2.41 | 2.01 | -0.40 | 0.202 | Không | -0.0049 | 2.82 | 0.000 |
| `sequence_01` | `cam03` | 15.84 | 13.28 | -2.57 | 1.161 | `f8` (`167.14`) | -0.1267 *(f8–19: -0.1002)* | 13.21 *(f8–19: 20.70)* | 0.005 *(f8–19: 0.012)* |
| `sequence_01` | `cam05` | 2.44 | 2.15 | -0.29 | 0.214 | Không | +0.0031 | 2.71 | 0.000 |
| `sequence_02` | `cam01` | 1.70 | 2.31 | +0.61 | 0.181 | Không | +0.0609 | 2.10 | 0.032 |
| `sequence_02` | `cam03` | 1.60 | 3.06 | +1.46 | 0.206 | Không | +0.1109 | 2.06 | 0.063 |
| `sequence_02` | `cam05` | 2.07 | 2.50 | +0.43 | 0.237 | Không | +0.0325 | 2.50 | 0.010 |
| `sequence_03` | `cam01` | 2.19 | 1.71 | -0.48 | 0.152 | Không | -0.0408 | 2.81 | 0.009 |
| `sequence_03` | `cam03` | 2.05 | 2.23 | +0.17 | 0.153 | Không | +0.0425 | 2.16 | 0.019 |
| `sequence_03` | `cam05` | 2.08 | 9.59 | +7.51 | 0.379 | Không | +1.9808 *(f0–13: +2.1514)* | 1.28 *(f0–13: 0.91)* | 0.244 *(f0–13: 0.312)* |
| `sequence_04` | `cam01` | 2.58 | 2.09 | -0.50 | 0.235 | Không | -0.0843 | 4.10 | 0.017 |
| `sequence_04` | `cam03` | 1.79 | 2.92 | +1.12 | 0.182 | Không | +0.0894 | 2.34 | 0.037 |
| `sequence_04` | `cam05` | 3.08 | 2.31 | -0.78 | 0.254 | Không | -0.1151 | 4.03 | 0.071 |

## 4. Nhánh C · Ước lượng Recall có mẫu số

- **Nhánh C (`sequence_01..04`):** `recall = 7 / 7` (`100%`, mẫu số = 7 lỗi độc lập nhóm đã xác nhận gồm: `seq01/cam03` calib, `seq01 T3` size_drift, `seq03/cam05` sync, `seq03 T2` yaw_flip, `seq03 T4–T6` ID swap, `seq04 T5` size_plausible, `seq04 T90` ghost box; **đây là ước lượng** vì không có nhãn chuẩn độc lập, và sẽ được cập nhật bổ sung sau khi chạy hold-out `sequence_05`).
