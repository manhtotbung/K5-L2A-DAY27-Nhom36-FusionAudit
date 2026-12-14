# Báo cáo nhóm · Day 27 (Nhóm 36 · Level L2A · Nhánh C)

Từ khóa: Nhom36 / L2A / C · `github.com/manhtotbung/K5-L2A-DAY27-Nhom36-FusionAudit` @ `556710c`
Nhóm: 5 người (P1–P5). Repo là biên bản kiểm toán; nhãn thật KHÔNG có trong repo — mọi con số lấy từ `ket-qua/track_health_*.csv`, `flags_*.csv`, `branch_c_analysis.json`, `check_report.md`, `qc6.csv`, `decision.md`, `cvat_features.md`, `audit_log.csv`.
Công cụ: `src/fusion_checks_l2.py` (8 luật nhánh C), `tinh-nang/fusion_audit_radar.py` (lọc + CUSUM + hồi quy + vẽ), `tinh-nang/check_audit_tool.py` (≥3 test), `tools/kiem_du_lieu.py`, `python -m labkit`.

**1. Kết luận chung.** 9/9 lỗi nhóm đã xác nhận đều được bắt: 15/15 cờ đúng, 0 cờ sai, quỹ mở ảnh 25/30 lượt. Thuật toán fusion-audit L2 nhánh C chấp nhận giao; chưa hiệu chuẩn production — cần 4 điều kiện ở mục 3. Precision mỗi luật 100% (15/15); recall 9/9 là ước lượng.

**2. Bảng tóm tắt lỗi (tổng hợp từ `decision.md` + `check_report.md`).**

| Sequence | Phạm vi | Cờ báo | Đã xem | Đúng | Sai | Lỗi xác nhận | Mã | Quyết định |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| seq01 | `cam03` f8–19 | 1 `calib_step` | 1 | 1 | 0 | Calibration lệch `1.089°` (f8–19), xe đỗ/chạy cùng lệch trái, `a≈0`, `b=20.70px`, CUSUM báo f8 | SNS | Rework |
| seq01 | `cam01`+`cam05` | 0 | 0 | — | — | Sạch (`≤0.214°`, CUSUM 0) | — | Release |
| seq01 | `track 3` f10–19 | 1 `size_drift` | 1 | 1 | 0 | Kích thước phình `+25.1%` (`l` 4.35→5.44 m, `size_cv=0.1111`) | LBL | Rework |
| seq02 | toàn bộ | 0 | 0 | — | — | Chuỗi sạch chuẩn `0/8` luật, 0 cờ giả — chuẩn để chỉnh ngưỡng | — | Release |
| seq03 | `cam05` f0–13 | 1 `moving_only` | 1 | 1 | 0 | Đồng bộ thời gian: lệch tăng theo tốc độ `a=+2.1514`, `Δt≈251.7ms` | SNS/PRC | Rework |
| seq03 | `cam01`+`cam03` | 0 | 0 | — | — | Sạch (`≤0.153°`, CUSUM 0) | — | Release |
| seq03 | `track 2` f6–9 | 1 `yaw_flip` | 1 | 1 | 0 | `yaw` lật `180°` (`-180°→0°→-180°`, 388 điểm) | LBL | Rework |
| seq03 | `track 4`+`track 6` f11–19 | 2 `implied_speed` | 2 | 2 | 0 | ID swap 2 chiều (`84.5/84.4 m/s`, hoán đổi kích thước) | LBL | Rework |
| seq04 | `cam01`+`cam05` | 1 `no_support`+`iou_2d_3d_low` | 2 | 2 | 0 | Ghost box `track 90` f4–11 (`0` điểm LiDAR, IoU 0.04, lệch ~150px) | LBL/MDL | Rework |
| seq04 | `cam03` + cảm biến | — | — | — | — | Cảm biến sạch cả 3 camera (`≤0.254°`, CUSUM 0) | — | Release |
| seq04 | `track 5` f0–19 | 1 `size_plausible` | 1 | 1 | 0 | Kích thước phi lý `l=9.50 m` vượt Car `[3.0,6.0]` | LBL | Rework |
| seq05 *(hold-out)* | `cam01` f12–19 | 1 `calib_step`+`iou_2d_3d_low` | 2 | 2 | 0 | Calibration lệch `0.75°`, xe đỗ/chạy cùng lệch trái, `a=-0.2677`, `b=14.76px`, CUSUM f13 | SNS | Rework |
| seq05 | `cam03`+`cam05` | 0 | 0 | — | — | Sạch (`≤0.242°`, CUSUM 0) | — | Release |
| seq05 | `track 3`+`track 8` f14–19 | 2 `implied_speed` | 2 | 2 | 0 | ID swap 2 chiều (`94.6/90.9 m/s`) trên camera sạch | LBL | Rework |
| **Tổng** | 5 sequence | **15** | **15** | **15** | **0** | **9 lỗi độc lập (4 calib/đồng bộ + 5 nhãn 3D)** | SNS/PRC/LBL/MDL | 10 Rework · 5 Release · 0 Hold |

**3. Precision và Recall.**

- **Precision 15/15 = 100%** trên toàn đợt (mỗi cờ có ≥1 lượt mở ảnh thật trong `audit_log.csv`): tập thực hành seq01–04 `11/11`, hold-out seq05 `4/4`.
- **Recall 9/9 = 100% là ước lượng** — mẫu số là 9 lỗi độc lập nhóm tự xác nhận; chưa có nhãn chuẩn độc lập từ bên ngoài. Nếu có lỗi ẩn không luật nào bắt được, recall thật sẽ thấp hơn.
- **Quỹ mở ảnh 25/30 lượt** (P3: 15 lượt, P4: 10 lượt, dư 5 lượt) — không vượt trần, không đốt lượt trên `sequence_05` trước `lock-d27`.

**4. Phân biệt calibration và đồng bộ (Nhánh C).**
- **Calibration `SNS`** (lệch cả xe đỗ lẫn xe chạy, không tăng theo tốc độ): seq01/cam03 f8–19 (`a=-0.1002≈0`, `b=20.70px`, xe đỗ `18.71px` vs xe chạy `20.53px`, CUSUM f8) và seq05/cam01 f12–19 (`a=-0.2677`, `b=14.76px`, CUSUM f13) → hiệu chuẩn lại extrinsic.
- **Đồng bộ `SNS/PRC`** (chỉ xe chạy lệch, tăng theo tốc độ): seq03/cam05 f0–13 (`a=+2.1514`, `Δt≈251.7ms`, xe đỗ sạch `2.01px`, xe chạy `11.11px`, `cam01` đối chứng sạch) → đồng bộ lại timestamp.
- Cặp xe đỗ/chạy cùng frame là phép thử quyết định: calibration làm cả hai lệch cùng hướng; đồng bộ chỉ làm xe chạy lệch.

**5. Hold-out (chạy 1 lần sau tag `lock-d27`, chỉ P2 chạy).** `sequence_05` ra đúng **4 cờ/4 đúng** (`flags_holdout.csv`): `calib_step cam01` f12–19, `implied_speed` T3↔T8 f14–15, `iou_2d_3d_low` cam01 f16–19; thêm `+7` lượt audit của P3 (cam01/03/05) — tổng **+12 lượt**, tổng đợt **25/30**.

**6. Điều kiện nghiệm thu production (4).**
1. 0 cờ trên tập sạch `sequence_02` — ĐÃ ĐẠT (0/8 luật, 0 cờ giả).
2. Precision ≥ ngưỡng nhóm đặt (100%) trên tập thực hành — ĐÃ ĐẠT (11/11).
3. Hold-out `sequence_05` chạy đúng 1 lần sau `lock-d27` với precision ≥ 80% — ĐÃ ĐẠT (4/4).
4. Recall ước lượng trên lỗi đã xác nhận — ĐẠT 9/9 **nhưng là ước lượng** vì không có nhãn chuẩn độc lập; cần thêm dữ liệu có ground-truth bên ngoài trước khi tuyên bố production.
→ Kết luận: thuật toán **chấp nhận giao cho quy trình audit có người mở ảnh**, chưa hiệu chuẩn production.

**7. Giới hạn.** Recall là ước lượng (không ground-truth độc lập); 15 cặp camera×sequence chưa đủ đại diện; ngưỡng hiệu chỉnh trên seq02 (1 sequence sạch) có thể quá hẹp nếu dữ liệu production khác phân bố; không có CVAT label thật trong repo nên không kiểm chứng được nhãn.

**8. Ba bài học lớn.**
- **Xe đỗ vs xe chạy là phép thử rẻ nhất phân biệt calibration/đồng bộ** — một cặp trên cùng frame tách được 2 nguyên nhân gốc mà chỉ nhìn 1 loại xe thì không.
- **`sequence_02` sạch là tài sản quý hơn cả cờ đúng** — nhờ nó mới đặt được 10 ngưỡng không sinh cờ giả.
- **Ngưỡng đặt theo "khoảng trống" giữa phân bố sạch và lỗi** (size_cv 0.05 nằm giữa 0.021 và 0.111; moving_px 6.0 giữa 4.48 và 6.3) — tránh vừa bỏ sót vừa kêu oan.
