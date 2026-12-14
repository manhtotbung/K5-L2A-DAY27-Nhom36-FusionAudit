# Báo cáo nhóm · Day 27 (Nhóm 36 · Level L2A · Nhánh C)

## 1. Thông tin nhóm

- Tên nhóm: `Nhom36` · Lớp / Level: `L2A` · Nhánh thực hiện: `C`
- Repo nhóm: `https://github.com/manhtotbung/K5-L2A-DAY27-Nhom36-FusionAudit` (tag khóa ngưỡng `lock-d27` tại commit `7ddf5a1`)
- Danh sách 5 thành viên (`P1–P5`), MSSV, email, phân công vai và ghi nhận T1: xem [TEAM.md](../../TEAM.md)
- Công cụ thực thi trong repo: `scripts/fusion_checks_l2.py` (8 luật bật trong `rules_on`: 6 luật gốc + 2 luật mới `iou_2d_3d_low`, `physics_check`), `python -m labkit`, `tests/test_labkit.py`, phân tích Nhánh C `ket-qua/branch_c_analysis.json`, và công cụ điểm cộng `ket-qua/tinh-nang/fusion_audit_radar.py`.

## 2. Tóm tắt ngưỡng và kết quả kiểm định

- **Bộ ngưỡng khóa tại `lock-d27`** (`ket-qua/thresholds.yaml`, giữ cứng `calib_deg: 0.5`): `calib_min_frames: 3`, `moving_px: 6.0`, `moving_speed_ms: 2.0`, `size_cv: 0.05`, `yaw_jump_deg: 90`, `v_max_car_ms: 45`, `no_support_frames: 3`, `iou_min: 0.60`, `iou_min_frames: 3`, `ground_z_m: -1.8`, `ground_z_tol_m: 0.35`, `heading_vel_deg: 60` — mỗi ngưỡng đều có `# lý do:` dẫn từ phân bố `ket-qua/track_health_01..04.csv` và kiểm chứng 0 cờ giả trên chuỗi sạch `sequence_02`.
- **Precision toàn đợt (`ket-qua/check_report.md`):** **`15/15`** (`11/11` tập thực hành `sequence_01..04` + `4/4` hold-out `sequence_05`, `0` cờ sai). Riêng luật mới `iou_2d_3d_low` đạt **`4/4`** (`3/3` thực hành + `1/1` hold-out), `implied_speed` đạt **`4/4`**, `calib_step` đạt **`2/2`**, các luật `moving_only`, `size_plausible`, `size_drift`, `yaw_flip`, `no_support` đạt **`1/1`**, và `physics_check` đạt `0/0` (0 cờ giả).
- **Recall ước lượng (Nhánh C):** **`9/9`** (`7/7` lỗi độc lập trên `sequence_01..04` + `2/2` lỗi độc lập trên `sequence_05`; gồm **3 lỗi cảm biến/đồng bộ** và **6 lỗi nhãn 3D**). Lưu ý đây là **ước lượng** vì không có nhãn chuẩn độc lập từ bên ngoài.
- **Quỹ lượt mở ảnh đã dùng:** **`25/30` lượt** (`18` lượt cho `sequence_01..04` + `7` lượt cho `sequence_05`; `P3`: `15` lượt, `P4`: `10` lượt; dư `5` lượt; mọi sequence `<= 7 <= 10`, mọi track `<= 3`; chi tiết tại `ket-qua/audit_log.csv`).
- **Tách Calibration vs Đồng bộ (Nhánh C — cặp xe đỗ/chạy + CUSUM + hồi quy `residual = a·v + b`):**
  - `sequence_01 / cam03` (f8–19): **Calibration (`SNS`)** — xe đỗ `18.71 px` vs xe chạy `20.53 px` cùng lệch trái, `a = -0.1002 ≈ 0`, `b = 20.70 px`, `CUSUM` báo chính xác tại `f8` (`167.14`), góc bù quét được `-0.90°` kéo độ lệch xe đỗ từ `18.71 px` về `2.24 px`.
  - `sequence_03 / cam05` (f0–13): **Đồng bộ thời gian (`SNS`/`PRC`)** — xe đỗ sạch `2.01 px` vs xe chạy `11.11 px` (`f3`: `T1 = 3.05 px` vs `T10 = 92.26 px`), `a = +2.1514 px/(m/s) > 0`, `b = 0.91 px`, ước lượng độ trễ `Δt ≈ 251.7 ms` (`R² = 0.8661`), `cam01` đối chứng sạch (`6.25 px`).
  - `sequence_05 / cam01` (f12–19, hold-out): **Calibration (`SNS`)** — xe đỗ `13.40 px` vs xe chạy `12.41 px` cùng lệch trái (`f11` sạch `0.84 px`), `a = -0.2677`, `b = 14.76 px`, `CUSUM` vượt ngưỡng tại `f13` (`62.63`, bắt đầu tăng từ `f12`), `cam03`/`cam05` sạch (`0.96–1.61 px`).

## 3. Kết quả sequence kiểm tra (`sequence_05` — Hold-out)

Chạy **đúng 1 lần** sau khi push tag `lock-d27` (không chỉnh ngưỡng, lưu tại `ket-qua/flags_holdout.csv`), thu được **4 cờ** và xác nhận **`4/4` đúng** bằng `7` lượt kiểm chứng (`P3`):

1. `calib_step` (`cam01`, f12–19, `0.75 deg`) + `iou_2d_3d_low` (`cam01`, `track 9`, f16–19, `med IoU 0.58`): xác nhận lệch calibration cô lập ở `cam01` (`SNS`), trong khi `cam03` (`1.61 px`, `IoU 0.935`) và `cam05` (`0.96–1.06 px`) đều sạch.
2. `implied_speed` (`track 3` `94.6 m/s` và `track 8` `90.9 m/s`, f14–15): xác nhận hoán đổi ID 2 chiều `T3 <-> T8` (`LBL`) — đổi tọa độ `(18.91, -6.07) <-> (13.63, 1.77)` và kích thước `4.40 m <-> 4.31 m` trên `cam05` sạch.

## 4. Quyết định bàn giao và điều kiện

Tổng hợp nhất quán từ `ket-qua/qc6.csv` (**`15` cặp camera × sequence: `5` Rework · `10` Release · `0` Hold**) và `ket-qua/decision.md` (**đơn vị nhỏ nhất: `9` đơn vị Rework [3 cảm biến/đồng bộ + 6 nhãn 3D] · `5` nhóm đơn vị Release · `0` Hold**):

| Sequence | Phạm vi (đơn vị nhỏ nhất) | Cờ xác nhận (đúng/xem) | Lỗi độc lập & bằng chứng | Mã gốc | Quyết định |
| --- | --- | :---: | --- | :---: | :---: |
| `sequence_01` | `cam03` f8–19 | `2/2` (`calib_step`, `iou_2d_3d_low`) | Calibration lệch `1.10°`, xe đỗ `18.71 px` / chạy `20.53 px`, `CUSUM f8` | `SNS` | **Rework** |
| `sequence_01` | `track 3` f10–19 | `1/1` (`size_drift`) | Chiều dài phình `+25.1%` (`4.35 → 5.44 m`, `size_cv = 0.1111`) | `LBL` | **Rework** |
| `sequence_01` | `cam01` & `cam05` f0–19 | `0` | Sạch (`<= 0.214°`, `CUSUM = 0`) | — | **Release** |
| `sequence_02` | Toàn bộ 3 cam & 10 track | `0` | Chuỗi sạch (`0/8` luật, `1.60–3.06 px`, kiểm mẫu f10 `IoU >= 0.951`) | — | **Release** |
| `sequence_03` | `cam05` f0–13 | `1/1` (`moving_only`) | Đồng bộ: `a = +2.1514`, `Δt ≈ 251.7 ms`, xe đỗ `2.01 px` vs chạy `11.11 px` | `SNS`/`PRC` | **Rework** |
| `sequence_03` | `track 2` f6–9 | `1/1` (`yaw_flip`) | Lật hướng `180°` (`-180° → 0° → -180°`, `388 pts`) | `LBL` | **Rework** |
| `sequence_03` | `track 4` & `track 6` f11–19 | `2/2` (`implied_speed`) | ID swap 2 chiều `84.5 / 84.4 m/s`, hoán đổi kích thước | `LBL` | **Rework** |
| `sequence_03` | `cam01` & `cam03` f0–19 | `0` | Cảm biến sạch (`<= 0.153°`, `CUSUM = 0`) | — | **Release** |
| `sequence_04` | `track 5` f0–19 | `1/1` (`size_plausible`) | Chiều dài `l = 9.50 m` vượt ngưỡng `Car [3.0, 6.0] m` (`357 pts`) | `LBL` | **Rework** |
| `sequence_04` | `track 90` f4–11 (`cam01`/`cam05`) | `3/3` (`no_support` + `2× iou_2d_3d_low`) | Ghost box `0` điểm LiDAR, `med IoU = 0.04`, lệch `148–157 px` | `LBL`/`MDL` | **Rework** |
| `sequence_04` | `cam03` & cảm biến `cam01`/`cam05` | `0` *(cảm biến)* | Cảm biến sạch cả 3 cam (`<= 0.254°`, `CUSUM = 0`) | — | **Release** |
| `sequence_05` | `cam01` f12–19 | `2/2` (`calib_step`, `iou_2d_3d_low`) | Calibration lệch `0.75°`, xe đỗ `13.40 px` / chạy `12.41 px`, `CUSUM f13` | `SNS` | **Rework** |
| `sequence_05` | `track 3` & `track 8` f14–19 | `2/2` (`implied_speed`) | ID swap 2 chiều `94.6 / 90.9 m/s` trên `cam05` sạch | `LBL` | **Rework** |
| `sequence_05` | `cam03` & `cam05` f0–19 | `0` | Cảm biến sạch (`<= 0.242°`, `CUSUM = 0`) | — | **Release** |
| **Tổng cộng** | **5 sequence (15 cam × seq)** | **`15/15` (`100%`)** | **`9` lỗi độc lập (`3` cảm biến/đồng bộ + `6` nhãn 3D)** | `SNS/PRC/LBL/MDL` | **QC6: 5 Rework · 10 Release · 0 Hold** |

Mọi hạng mục `Rework` đều kèm điều kiện mở lại định lượng cụ thể (`<= 0.5°`, `IoU >= 0.60`, `moving - static <= 6.0 px`, `size_cv <= 0.05`, `v <= 45 m/s`, `0` cờ sau chạy lại) trong `ket-qua/decision.md` và `ket-qua/qc6.csv`.

## 5. Tổng hợp đóng góp và phần nâng cao (điểm cộng +10)

- **Đóng góp cá nhân & Exit ticket (đủ 5/5 thành viên):**
  - `report/team/2A202603155_LuongDucManh.md` (`P1` — ngưỡng, 2 luật Nhánh B, phân tích CUSUM/hồi quy Nhánh C)
  - `report/team/2A202603148_DoPhuongManh.md` (`P2` — vận hành pipeline, tag `lock-d27`, hold-out `sequence_05`, công cụ `fusion_audit_radar.py`)
  - `report/team/2A202603087_PhamHuuHung.md` (`P3` — duy nhất quản trị `audit_log.csv` `25/30`, kiểm chứng `seq01/02/05`, `check_report.md`)
  - `report/team/2A202603038_NguyenThanhTai.md` (`P4` — kiểm chứng `seq03/04`, `qc6.csv` 15 dòng, `decision.md` đơn vị nhỏ nhất)
  - `report/team/2A202603107_NguyenThiMinhTrang.md` (`P5` — điều phối, `TEAM.md`, `cvat_features.md`, `group_report.md`, `present.pdf`)
- **Xưởng tính năng CVAT (`ket-qua/cvat_features.md` & `ket-qua/tinh-nang/`):** Đề xuất 3 thẻ gắn lỗi thật/chỗ đau và xây dựng **Fusion Audit Radar** (`python ket-qua/tinh-nang/fusion_audit_radar.py --data data --out ket-qua/tinh-nang/radar_report.html`), ghép 4 ý tưởng (*Đèn tín hiệu camera + Bác sĩ xe đỗ/chạy & tự hiệu chỉnh góc + Máy dò bóng ma sparkline + Bộ định tuyến lượt mở ảnh*), giảm từ **`80` xuống `9/80` frame (−88,8%)** và từ **`240` xuống `12/240` lượt ảnh (−95,0%)** trên `sequence_01..04`.
- **Slide trình bày:** `ket-qua/present.pdf` (6 slide 16:9 chỉ gồm bảng và biểu đồ vector từ số liệu `ket-qua/`, không nhúng ảnh dữ liệu).
