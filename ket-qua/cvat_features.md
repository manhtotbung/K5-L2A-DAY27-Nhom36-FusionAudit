# Xưởng tính năng CVAT · Nhóm 36

Chép file này thành `ket-qua/cvat_features.md`. Hướng dẫn đầy đủ: [ngay-27/nang-cao-cvat.md](../ngay-27/nang-cao-cvat.md).
Chỉ ghi số tổng hợp. Không dán ảnh, ảnh chụp màn hình hay nhãn gốc.

## Nhật ký chỗ đau khi dùng CVAT

| # | Đang làm gì | Tốn bao nhiêu (click / giây / frame phải lướt) | Mong CVAT làm gì | Bản trả phí có chưa? |
| --- | --- | --- | --- | --- |
| 1 | Kiểm chứng cờ calib/sync trên `sequence_01` và `sequence_03` | Phải mở 20 frame × 3 camera = 60 lượt ảnh/sequence; riêng `seq01/cam03` phải lướt frame 8–19 mới thấy điểm gãy | Tự gợi ý frame/camera nghi ngờ và tách sẵn xe đỗ vs xe chạy | không rõ |
| 2 | Xác nhận `size_drift` (`seq01/track3`, `size_cv = 0,111`) và `yaw_flip` (`seq03/track2`, nhảy 180°) | ~14 click để nhảy tới đúng frame bị cờ rồi chỉnh tay từng cuboid | Khóa kích thước theo first-frames và cảnh báo lật hướng ngay trên timeline | không |
| 3 | Rà `no_support` (`seq04/track90`, 0 điểm LiDAR) và `implied_speed` 84 m/s (`seq03/track4&6`) | Mỗi nghi vấn phải mở ảnh + đếm điểm LiDAR thủ công, ~2–3 phút/track | Đếm sẵn điểm LiDAR trong box và ước lượng vận tốc ngay trên object | không rõ |

## Thẻ 1 · Đèn tín hiệu camera + Bác sĩ xe đỗ / xe chạy

| Mục | Nội dung |
| --- | --- |
| Nguồn | lỗi nhãn / chỗ đau số 1 trong nhật ký |
| Lỗi thật hoặc chỗ đau hôm nay | `seq01 · cam03 · frame 8–19` lệch chiếu ~17–28 px (≈1,1°) trên cả xe đỗ lẫn xe chạy → `calib_step`; `seq03 · cam05 · frame 0–13` xe đỗ ~2 px còn xe chạy nhảy 5,2–15,5 px → `moving_only` (đồng bộ) |
| Họ lỗi | calibration / đồng bộ |
| Người gán nhãn đang khổ ở đâu | Phải tự so từng frame để đoán lệch đến từ camera hay từ đồng bộ thời gian | 
| Hành vi mong muốn trong CVAT | Khi độ lệch hình chiếu vượt 0,5° (~9 px), CVAT tô đèn vàng/đỏ theo (frame × camera) và tách sẵn bảng xe đỗ vs xe chạy để chẩn đoán Calibration vs Đồng bộ kèm ước lượng góc xoay/độ trễ |
| CVAT hiện có | Từ v2.84 đã chiếu cuboid 3D lên ảnh ngữ cảnh; chưa có ma trận độ lệch theo camera/frame |
| Còn thiếu | Cảnh báo theo lô camera+frame; tham chiếu cvat#11396 (overlay calibration), cvat#5227 |
| Tier | ⭐⭐ |

## Thẻ 2 · Bộ định tuyến lượt mở ảnh & Task chỉ chứa frame nghi ngờ

| Mục | Nội dung |
| --- | --- |
| Nguồn | lỗi nhãn / chỗ đau số 1 trong nhật ký |
| Lỗi thật hoặc chỗ đau hôm nay | Duyệt thủ công 20 frame × 3 cam = 60 lượt ảnh/sequence; quỹ kiểm chứng cả nhóm chỉ 30 lượt cho 4 sequence + hold-out |
| Họ lỗi | thao tác CVAT |
| Người gán nhãn đang khổ ở đâu | Mở ảnh tuần tự từng frame để tìm chỗ lệch, tốn phần lớn thời gian kiểm chứng |
| Hành vi mong muốn trong CVAT | Khi tạo task kiểm chứng, CVAT xếp hạng ứng viên (seq, frame, cam, track) theo độ ưu tiên và chỉ xuất task gồm các frame nghi ngờ, để mỗi lượt mở ảnh bắt được nhiều lỗi nhất |
| CVAT hiện có | Job/frame filtering cơ bản; chưa có ưu tiên theo điểm chất lượng fusion |
| Còn thiếu | Router theo residual/IoU/track health; tham chiếu cvat#6417 (smart frame selection) |
| Tier | ⭐⭐⭐ |

## Thẻ 3 · Khóa kích thước & Chống lật hướng (kèm Máy dò bóng ma)

| Mục | Nội dung |
| --- | --- |
| Nguồn | lỗi nhãn / chỗ đau số 2 và 3 trong nhật ký |
| Lỗi thật hoặc chỗ đau hôm nay | `seq01 · track 3 · cam03 · frame 10–19`: `size_cv = 0,111` (cạnh dài trôi 25%); `seq03 · track 2 · frame 6–9`: `yaw_flip` nhảy 180°; `seq04 · track 90 · frame 4–11`: 0 điểm LiDAR (ghost) |
| Họ lỗi | size drift / yaw lật / ghost |
| Người gán nhãn đang khổ ở đâu | Kích thước cuboid tự trôi theo frame và hướng xe bị lật ngược mà không có cảnh báo |
| Hành vi mong muốn trong CVAT | Khi `size_cv` vượt ngưỡng hoặc yaw nhảy > ngưỡng, CVAT đề xuất khóa kích thước về trung vị first-frames / lật yaw ±180°, và đánh dấu track có 0 điểm LiDAR là "bóng ma" để mở ảnh xác nhận |
| CVAT hiện có | Chỉnh sửa cuboid thủ công theo 3 hình chiếu; chưa có ràng buộc kích thước hay phát hiện lật hướng tự động |
| Còn thiếu | Shape constraint + ghost detection theo số điểm; tham chiếu cvat#5227 |
| Tier | ⭐⭐ |

---

## Tính năng đã làm thật: Fusion Audit Radar (`ket-qua/tinh-nang/fusion_audit_radar.py`)

**Chạy lại (1 dòng lệnh, từ gốc repo):**

```bash
python ket-qua/tinh-nang/fusion_audit_radar.py --data data --out ket-qua/tinh-nang/radar_report.html
```

**Đầu ra:** `ket-qua/tinh-nang/radar_report.html` (báo cáo HTML tĩnh: ma trận đèn camera, chẩn đoán bác sĩ xe đỗ/chạy, sparkline điểm LiDAR cho bóng ma, bảng định tuyến lượt mở ảnh) + `ket-qua/tinh-nang/metrics_before_after.json` + `ket-qua/tinh-nang/router_candidates.csv`. Mở HTML bằng trình duyệt, chỉ gồm bảng và SVG/CSS, không nhúng ảnh dữ liệu.

**Số đo trước / sau:**

| Sequence | Trước (duyệt thủ công) | Sau (có radar) | Ghi chú |
| --- | --- | --- | --- |
| 01 | 20 frame / 60 lượt ảnh | 3 frame / 4 lượt | phủ `calib_step`, `size_drift` (100% cờ) |
| 02 | 20 frame / 60 lượt ảnh | 1 frame / 1 lượt | chuỗi sạch, chỉ giữ 1 lượt kiểm mẫu |
| 03 | 20 frame / 60 lượt ảnh | 3 frame / 5 lượt | phủ `moving_only`, `yaw_flip`, `implied_speed` |
| 04 | 20 frame / 60 lượt ảnh | 2 frame / 2 lượt | phủ `size_plausible`, `no_support` |
| **Tổng** | **80 frame / 240 lượt** | **9 frame / 12 lượt** | giảm 88,8% frame, 95,0% lượt mở ảnh; chừa 18/30 lượt cho hold-out |

**Giới hạn đã biết:** không mô hình hóa méo ống kính ở mép ảnh; chẩn đoán calibration/đồng bộ phụ thuộc chất lượng box 2D và nhãn 3D; chưa thử trên `sequence_05` (hold-out) theo đúng quy định.

**Dùng AI?** Có: script do AI hỗ trợ viết; nhóm kiểm chứng bằng cách chạy lại lệnh trên, đối chiếu `router_candidates.csv` với `flags_0N.csv` và mở ảnh CVAT cho các ứng viên top.

**Tốn lượt mở ảnh?** Không: bản thân việc chạy script `fusion_audit_radar.py` chỉ tính toán trên số liệu nên tốn `0` lượt. Số `12` lượt là mức tối thiểu radar định tuyến cho `sequence_01..04`; trên thực tế nhóm mở `18` lượt cho `sequence_01..04` (thêm các lượt đối chứng camera sạch & kiểm mẫu `sequence_02`) cộng `7` lượt cho `sequence_05` = tổng `25/30` lượt đã ghi đủ trong `ket-qua/audit_log.csv`.
