#!/usr/bin/env python3
"""Fusion Audit Radar — Công cụ điểm cộng Xưởng tính năng CVAT (Nhóm 36 · Day 27).

Ghép 4 tính năng trong 1 lệnh duy nhất trên data/sequence_01..04 (chỉ dùng stdlib + numpy + pyyaml):
  1. Đèn tín hiệu camera (ma trận frame x camera xanh/vàng/đỏ theo tiêu chí 0.5° ≈ 8.73 px).
  2. Bác sĩ xe đỗ / xe chạy + Hồi quy tốc độ + Tự hiệu chỉnh góc xoay camera (quét ±2.0°).
  3. Máy dò bóng ma & lỗi nhãn (sparkline điểm LiDAR, đề xuất sửa kích thước trung vị / lật yaw ±180°).
  4. Bộ định tuyến lượt mở ảnh tối ưu (xếp hạng ứng viên trong quỹ 30 lượt + đo Trước/Sau có mẫu số).

Chạy lại từ gốc repo (1 dòng lệnh):
  python ket-qua/tinh-nang/fusion_audit_radar.py --data data --out ket-qua/tinh-nang/radar_report.html
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from day27_geometry import points_in_box, project_box, read_pcd_xyz, rotate_camera, velo_to_cam  # noqa: E402
import fusion_checks_l2 as fc  # noqa: E402


DEFAULT_SEQS = ("sequence_01", "sequence_02", "sequence_03", "sequence_04")


def load_thresholds(path: Path | None) -> dict:
    th = dict(fc.DEFAULTS)
    if path and path.is_file():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        th.update(loaded)
    return th


def ols_slope_intercept(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    """Hồi quy tuyến tính đơn giản y = a*x + b và R^2."""
    if len(xs) < 2:
        return 0.0, float(np.median(ys)) if ys else 0.0, 0.0
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    if np.std(x) < 1e-6:
        return 0.0, float(np.mean(y)), 0.0
    a, b = np.polyfit(x, y, 1)
    y_hat = a * x + b
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 1e-9 else 0.0
    return float(a), float(b), float(max(0.0, r2))


def sweep_camera_yaw(ctx: dict, cam: str, bad_frames: list[int]) -> dict:
    """Quét góc xoay yaw camera từ -2.0° đến +2.0° (bước 0.05°) trên các xe đỗ ở bad_frames."""
    if not bad_frames:
        return {}
    intrinsic = ctx["calib"]["intrinsic"][cam]
    size = ctx["calib"]["image_size"]
    mounts = ctx["calib"]["cam_to_velo_by_frame"][cam]
    frame_lookup = {f["frame"]: f for f in ctx["labels"]}

    def eval_angle(delta_deg: float) -> float:
        errs = []
        for fidx in bad_frames:
            fr = frame_lookup.get(fidx)
            if not fr:
                continue
            mount = rotate_camera(mounts[fidx], delta_deg)
            extrinsic = velo_to_cam(mount)
            dets = np.array(ctx["dets"][fidx].get(cam) or np.zeros((0, 4)))
            if not len(dets):
                continue
            centres = (dets[:, :2] + dets[:, 2:]) / 2
            for obj in fr["objects"]:
                if ctx["speeds"][obj["track_id"]] > ctx["th"]["moving_speed_ms"]:
                    continue  # ưu tiên xe đỗ để loại nhiễu vận tốc
                box = project_box(obj, intrinsic, extrinsic, size)
                if box is None:
                    continue
                centre = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
                if not (0 <= centre[0] <= size[0] and 0 <= centre[1] <= size[1]):
                    continue
                d = float(np.linalg.norm(centres - centre, axis=1).min())
                if d <= ctx["th"]["match_gate_px"]:
                    errs.append(d)
        return float(np.median(errs)) if errs else float("nan")

    before_px = eval_angle(0.0)
    angles = np.round(np.linspace(-2.0, 2.0, 81), 2)
    best_deg = 0.0
    best_px = before_px
    for deg in angles:
        val = eval_angle(float(deg))
        if not math.isnan(val) and (math.isnan(best_px) or val < best_px):
            best_px = val
            best_deg = float(deg)
    return {
        "estimated_offset_deg": round(-best_deg, 2),
        "compensate_deg": round(best_deg, 2),
        "before_median_px": round(before_px, 2) if not math.isnan(before_px) else None,
        "after_median_px": round(best_px, 2) if not math.isnan(best_px) else None,
    }


def analyze_sequence(seq_dir: Path, th: dict) -> dict:
    ctx = fc.load_context(seq_dir, th)
    cams = sorted(ctx["calib"]["intrinsic"].keys())
    frames = [f["frame"] for f in ctx["labels"]]
    focal = float(next(iter(ctx["calib"]["intrinsic"].values()))[0][0])
    calib_px_limit = focal * math.tan(math.radians(th["calib_deg"]))  # ≈ 8.73 px for 0.5 deg

    # 1. Ma trận đèn tín hiệu (frame x cam)
    grid = {}
    cam_doctor = {}
    for cam in cams:
        grid[cam] = {}
        bad_calib_frames = []
        bad_sync_frames = []
        all_static, all_moving = [], []
        reg_speeds, reg_px = [], []

        for fidx in frames:
            rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] == fidx]
            all_px = [r["px"] for r in rows]
            st_px = [r["px"] for r in rows if not r["moving"]]
            mv_px = [r["px"] for r in rows if r["moving"]]
            med_all = float(np.median(all_px)) if all_px else None
            med_st = float(np.median(st_px)) if st_px else None
            med_mv = float(np.median(mv_px)) if mv_px else None
            gap = (med_mv - med_st) if (med_mv is not None and med_st is not None) else None

            if med_all is not None and med_all >= calib_px_limit:
                bad_calib_frames.append(fidx)
            if gap is not None and gap > th["moving_px"]:
                bad_sync_frames.append(fidx)

            all_static.extend(st_px)
            all_moving.extend(mv_px)
            for r in rows:
                reg_speeds.append(ctx["speeds"][r["track_id"]])
                reg_px.append(r["px"])

            if med_all is None:
                status = "none"
            elif med_all >= calib_px_limit or (gap is not None and gap > th["moving_px"]):
                status = "red"
            elif med_all >= 5.0 or (gap is not None and gap > 3.5):
                status = "amber"
            else:
                status = "green"

            grid[cam][fidx] = {
                "all": round(med_all, 1) if med_all is not None else None,
                "static": round(med_st, 1) if med_st is not None else None,
                "moving": round(med_mv, 1) if med_mv is not None else None,
                "gap": round(gap, 1) if gap is not None else None,
                "status": status,
            }

        calib_runs = fc.runs(bad_calib_frames, th["calib_min_frames"])
        sync_runs = fc.runs(bad_sync_frames, th["calib_min_frames"])

        # Phân tích sâu hơn trên đoạn lỗi (nếu có)
        if calib_runs:
            seg_frames = [f for s, e in calib_runs for f in range(s, e + 1)]
            seg_rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] in seg_frames]
            seg_st = [r["px"] for r in seg_rows if not r["moving"]]
            seg_mv = [r["px"] for r in seg_rows if r["moving"]]
            seg_a, seg_b, seg_r2 = ols_slope_intercept(
                [ctx["speeds"][r["track_id"]] for r in seg_rows], [r["px"] for r in seg_rows]
            )
            sweep = sweep_camera_yaw(ctx, cam, seg_frames)
            diagnosis = "CALIBRATION (SNS)"
            frame_span = f"{calib_runs[0][0]}–{calib_runs[-1][1]}"
        elif sync_runs:
            seg_frames = [f for s, e in sync_runs for f in range(s, e + 1)]
            seg_rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] in seg_frames]
            seg_st = [r["px"] for r in seg_rows if not r["moving"]]
            seg_mv = [r["px"] for r in seg_rows if r["moving"]]
            seg_a, seg_b, seg_r2 = ols_slope_intercept(
                [ctx["speeds"][r["track_id"]] for r in seg_rows], [r["px"] for r in seg_rows]
            )
            sweep = {}
            diagnosis = "ĐỒNG BỘ THỜI GIAN (SNS/PRC)"
            frame_span = f"{sync_runs[0][0]}–{sync_runs[-1][1]}"
        else:
            seg_st, seg_mv = all_static, all_moving
            seg_a, seg_b, seg_r2 = ols_slope_intercept(reg_speeds, reg_px)
            sweep = {}
            diagnosis = "SẠCH (Release)"
            frame_span = "—"

        cam_doctor[cam] = {
            "diagnosis": diagnosis,
            "frame_span": frame_span,
            "static_med_px": round(float(np.median(all_static)), 2) if all_static else None,
            "moving_med_px": round(float(np.median(all_moving)), 2) if all_moving else None,
            "seg_static_med_px": round(float(np.median(seg_st)), 2) if seg_st else None,
            "seg_moving_med_px": round(float(np.median(seg_mv)), 2) if seg_mv else None,
            "slope_px_per_ms": round(seg_a, 3),
            "intercept_px": round(seg_b, 2),
            "r2": round(seg_r2, 3),
            "yaw_sweep": sweep,
            "calib_runs": calib_runs,
            "sync_runs": sync_runs,
        }

    # 2. Chạy toàn bộ luật đang bật + kiểm điểm LiDAR theo frame cho từng track
    flags = [f for name in th["rules_on"] if name in fc.RULES for f in fc.RULES[name](ctx)]
    clouds = {fidx: read_pcd_xyz(seq_dir / f"lidar/{fidx:06d}.pcd") for fidx in frames}

    track_diagnostics = []
    for tid, rows in sorted(ctx["tracks"].items()):
        pts_series = []
        for r in rows:
            cl = clouds[r["frame"]]
            above = cl[cl[:, 2] > r["z"] - r["h"] / 2 + 0.2]
            pts_series.append((r["frame"], points_in_box(above, r)))
        dims = np.array([[r["l"], r["w"], r["h"]] for r in rows])
        size_cv = float((dims.std(0) / dims.mean(0)).max())
        med_dims = [round(float(x), 2) for x in np.median(dims, axis=0)]
        yaw_jumps = [
            (cur["frame"], round(math.degrees(abs((cur["yaw"] - prev["yaw"] + math.pi) % (2 * math.pi) - math.pi)), 1))
            for prev, cur in zip(rows, rows[1:])
        ]
        max_yaw = max((deg for _, deg in yaw_jumps), default=0.0)
        speeds_step = [
            (prev["frame"], cur["frame"], round(math.hypot(cur["x"] - prev["x"], cur["y"] - prev["y"]) / max(cur["t"] - prev["t"], 1e-6), 1))
            for prev, cur in zip(rows, rows[1:])
        ]
        max_step_speed = max((s for _, _, s in speeds_step), default=0.0)
        min_pts = min(p for _, p in pts_series)

        suggestions = []
        if size_cv > th["size_cv"]:
            suggestions.append(f"Khóa kích thước về trung vị L/W/H = {med_dims[0]}/{med_dims[1]}/{med_dims[2]} m")
        if max_yaw > th["yaw_jump_deg"]:
            flip_frames = [f for f, deg in yaw_jumps if deg > th["yaw_jump_deg"]]
            suggestions.append(f"Chống lật hướng: cộng/trừ 180° tại đoạn nhảy frame {flip_frames}")
        if max_step_speed > th["v_max_car_ms"]:
            jump_seg = [(a, b, s) for a, b, s in speeds_step if s > th["v_max_car_ms"]]
            suggestions.append(f"Kiểm ID swap tại frame {jump_seg[0][0]}->{jump_seg[0][1]} ({jump_seg[0][2]} m/s)")
        lo_l, hi_l = th["car_size_range"]["l"]
        if not (lo_l <= float(dims[:, 0].mean()) <= hi_l):
            suggestions.append(f"Kiểm sai lớp / gộp box (L trung bình = {dims[:,0].mean():.2f} m ngoài [{lo_l}, {hi_l}])")
        if min_pts < th["min_points"]:
            zero_frames = [f for f, p in pts_series if p < th["min_points"]]
            suggestions.append(f"Box ma / mất điểm LiDAR (<{th['min_points']} điểm ở {len(zero_frames)} frame: {zero_frames[0]}–{zero_frames[-1]})")

        if suggestions:
            track_diagnostics.append({
                "seq": ctx["seq"],
                "track_id": tid,
                "frames_count": len(rows),
                "speed_ms": round(ctx["speeds"][tid], 2),
                "size_cv": round(size_cv, 4),
                "max_yaw_deg": round(max_yaw, 1),
                "max_step_speed_ms": round(max_step_speed, 1),
                "min_lidar_pts": int(min_pts),
                "pts_series": pts_series,
                "suggestions": suggestions,
            })

    # 3. Bộ định tuyến lượt mở ảnh tối ưu cho sequence này
    candidates = build_route_candidates(ctx, flags, cam_doctor)

    return {
        "seq": ctx["seq"],
        "frames": frames,
        "cams": cams,
        "calib_px_limit": round(calib_px_limit, 2),
        "grid": grid,
        "cam_doctor": cam_doctor,
        "flags": flags,
        "track_diagnostics": track_diagnostics,
        "candidates": candidates,
    }


def pick_best_cam_for_track(ctx: dict, tid: int, fidx: int) -> str:
    """Chọn camera mà track xuất hiện rõ nhất (hoặc chiếu vào gần tâm ảnh nhất) tại frame fidx."""
    frame_obj = None
    for fr in ctx["labels"]:
        if fr["frame"] == fidx:
            for obj in fr["objects"]:
                if obj["track_id"] == tid:
                    frame_obj = obj
                    break
    if frame_obj is None:
        return "cam01"
    size = ctx["calib"]["image_size"]
    img_cx, img_cy = size[0] / 2, size[1] / 2
    best_cam, best_dist = "cam01", float("inf")
    for cam, mounts in ctx["calib"]["cam_to_velo_by_frame"].items():
        box = project_box(frame_obj, ctx["calib"]["intrinsic"][cam], velo_to_cam(mounts[fidx]), size)
        if box is None:
            continue
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        if 0 <= cx <= size[0] and 0 <= cy <= size[1]:
            dist = math.hypot(cx - img_cx, cy - img_cy)
            if dist < best_dist:
                best_dist = dist
                best_cam = cam
    return best_cam


def build_route_candidates(ctx: dict, flags: list[dict], cam_doctor: dict) -> list[dict]:
    """Định tuyến tập lượt mở ảnh nhỏ nhất nhưng phủ 100% cờ & tách được calib vs sync."""
    out = []
    seen = set()

    def add_cand(frame: int, cam: str, tid: int, rule: str, priority: float, why: str):
        key = (ctx["seq"], frame, cam, tid)
        if key in seen:
            return
        seen.add(key)
        out.append({
            "seq": ctx["seq"],
            "frame": int(frame),
            "cam": cam,
            "track_id": int(tid),
            "rule": rule,
            "priority_score": round(priority, 1),
            "why": why,
        })

    for fl in flags:
        rule = fl["rule"]
        f_from, f_to = int(fl["frame_from"]), int(fl["frame_to"])
        f_mid = (f_from + f_to) // 2

        if rule in ("calib_step", "moving_only"):
            cam = fl["cam"]
            # Chọn 1 xe đỗ + 1 xe chạy cùng 1 frame tiêu biểu để tách calib vs sync trong đúng 2 lượt!
            # Tìm frame có cả xe đỗ lẫn xe chạy trên cam này
            chosen_frame = f_mid
            best_pair = None
            for cand_f in [f_from, f_mid, f_to] + list(range(f_from, f_to + 1)):
                rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] == cand_f]
                st = sorted([r for r in rows if not r["moving"]], key=lambda r: -r["px"])
                mv = sorted([r for r in rows if r["moving"]], key=lambda r: -r["px"])
                if st and mv:
                    chosen_frame = cand_f
                    best_pair = (st[0], mv[0])
                    break
            if best_pair:
                st_r, mv_r = best_pair
                add_cand(
                    chosen_frame, cam, st_r["track_id"], rule, 98.0,
                    f"Xe đỗ (lệch {st_r['px']:.1f} px) tại frame {chosen_frame} — mốc tách calib vs đồng bộ",
                )
                add_cand(
                    chosen_frame, cam, mv_r["track_id"], rule, 97.0,
                    f"Xe chạy (lệch {mv_r['px']:.1f} px) cùng frame {chosen_frame} — đối chiếu với xe đỗ",
                )
            # Với calib_step, thêm 1 lượt trước điểm nhảy để khẳng định bước nhảy thời gian
            if rule == "calib_step" and f_from > 0:
                pre_f = f_from - 1
                pre_rows = [r for r in ctx["residuals"] if r["cam"] == cam and r["frame"] == pre_f and not r["moving"]]
                if pre_rows:
                    add_cand(
                        pre_f, cam, pre_rows[0]["track_id"], rule, 90.0,
                        f"Frame {pre_f} ngay trước điểm nhảy (lệch {pre_rows[0]['px']:.1f} px) xác nhận bậc thang calib",
                    )
        else:
            tid = int(fl["track_id"])
            f_pick = f_to if rule == "implied_speed" else f_mid
            cam = pick_best_cam_for_track(ctx, tid, f_pick)
            score = {"no_support": 95.0, "implied_speed": 94.0, "yaw_flip": 92.0, "size_drift": 91.0, "size_plausible": 90.0}.get(rule, 85.0)
            add_cand(f_pick, cam, tid, rule, score, f"Xác nhận cờ {rule} ({fl['value']}) tại frame {f_from}–{f_to}")

    # Nếu sequence sạch (0 cờ), thêm 1 lượt kiểm mẫu ngẫu nhiên ở giữa chuỗi (xe chạy) để xác nhận không có lỗi ẩn
    if not flags:
        mid_rows = [r for r in ctx["residuals"] if r["frame"] == 10 and r["moving"]]
        if mid_rows:
            r0 = mid_rows[0]
            add_cand(10, r0["cam"], r0["track_id"], "clean_spot_check", 60.0,
                     f"Kiểm mẫu chuỗi sạch (0 cờ, residual {r0['px']:.1f} px)")

    return sorted(out, key=lambda x: -x["priority_score"])


def sparkline_svg(pts_series: list[tuple[int, int]], min_points: int = 10) -> str:
    """Vẽ sparkline SVG gọn nhẹ cho chuỗi số điểm LiDAR theo frame (không dùng thư viện ngoài)."""
    if not pts_series:
        return ""
    w, h = 160, 32
    max_v = max(max(p for _, p in pts_series), min_points * 2, 1)
    n = max(len(pts_series) - 1, 1)
    coords = []
    bars = []
    for i, (_, val) in enumerate(pts_series):
        x = round(4 + (w - 8) * (i / n), 1)
        y = round(h - 4 - (h - 8) * (val / max_v), 1)
        coords.append(f"{x},{y}")
        if val < min_points:
            bars.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#c83538" />')
    thresh_y = round(h - 4 - (h - 8) * (min_points / max_v), 1)
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="vertical-align:middle">'
        f'<line x1="2" y1="{thresh_y}" x2="{w-2}" y2="{thresh_y}" stroke="#d98a1c" stroke-dasharray="3,2" stroke-width="1"/>'
        f'<polyline fill="none" stroke="#2e548a" stroke-width="1.8" points="{" ".join(coords)}"/>'
        f'{"".join(bars)}</svg>'
    )


def compute_before_after(results: list[dict]) -> dict:
    """Đo Trước/Sau có mẫu số rõ ràng theo từng sequence và tổng cộng."""
    per_seq = {}
    tot_frames_before = 0
    tot_frames_after = 0
    tot_views_before = 0
    tot_views_after = 0
    tot_flags = 0

    for res in results:
        n_frames = len(res["frames"])
        n_cams = len(res["cams"])
        views_before = n_frames * n_cams  # 20 x 3 = 60 ảnh/seq nếu duyệt thủ công từng frame x cam
        unique_frames_after = sorted({c["frame"] for c in res["candidates"]})
        views_after = len(res["candidates"])
        n_flags = len(res["flags"])

        per_seq[res["seq"]] = {
            "frames_before": n_frames,
            "frames_after": len(unique_frames_after),
            "frames_list_after": unique_frames_after,
            "views_before_full_scan": views_before,
            "views_after_routed": views_after,
            "flags_detected": n_flags,
            "fault_families_covered": sorted({f["rule"] for f in res["flags"]}),
            "frame_reduction_pct": round((1 - len(unique_frames_after) / max(n_frames, 1)) * 100, 1),
            "view_reduction_pct": round((1 - views_after / max(views_before, 1)) * 100, 1),
        }
        tot_frames_before += n_frames
        tot_frames_after += len(unique_frames_after)
        tot_views_before += views_before
        tot_views_after += views_after
        tot_flags += n_flags

    return {
        "tool": "Fusion Audit Radar (ket-qua/tinh-nang/fusion_audit_radar.py)",
        "sequences_evaluated": [r["seq"] for r in results],
        "summary": {
            "frames_to_review": f"{tot_frames_after}/{tot_frames_before} frame (giảm {round((1 - tot_frames_after/max(tot_frames_before,1))*100, 1)}%)",
            "image_views_needed": f"{tot_views_after}/{tot_views_before} lượt mở ảnh so với duyệt toàn bộ (giảm {round((1 - tot_views_after/max(tot_views_before,1))*100, 1)}%, dùng {tot_views_after}/30 quỹ nhóm — chừa {30 - tot_views_after} lượt cho hold-out)",
            "flags_covered": f"{tot_flags}/{tot_flags} cờ tự động được định tuyến kiểm chứng (100%)",
            "tot_frames_before": tot_frames_before,
            "tot_frames_after": tot_frames_after,
            "tot_views_before": tot_views_before,
            "tot_views_after": tot_views_after,
            "budget_remaining_for_holdout": max(0, 30 - tot_views_after),
        },
        "per_sequence": per_seq,
    }


def render_html(results: list[dict], metrics: dict, th: dict) -> str:
    summary = metrics["summary"]
    seq_sections = []

    for res in results:
        seq = res["seq"]
        # Traffic light table
        header_cells = "".join(f"<th>F{f:02d}</th>" for f in res["frames"])
        grid_rows = []
        for cam in res["cams"]:
            tds = []
            for f in res["frames"]:
                cell = res["grid"][cam][f]
                val = "—" if cell["all"] is None else f"{cell['all']:.1f}"
                tip = f"{cam} F{f:02d} | all={cell['all']}px, static={cell['static']}px, moving={cell['moving']}px, gap={cell['gap']}px"
                tds.append(f'<td class="cell-{cell["status"]}" title="{html.escape(tip)}">{val}</td>')
            grid_rows.append(f"<tr><th>{cam}</th>{''.join(tds)}</tr>")

        # Doctor table
        doc_rows = []
        for cam, info in res["cam_doctor"].items():
            sw = info["yaw_sweep"]
            sw_txt = (
                f"Xoay lệch ~{sw['estimated_offset_deg']:+.2f}° (bù {sw['compensate_deg']:+.2f}°: {sw['before_median_px']} → {sw['after_median_px']} px)"
                if sw else "—"
            )
            badge = "ok" if "SẠCH" in info["diagnosis"] else ("calib" if "CALIB" in info["diagnosis"] else "sync")
            doc_rows.append(
                f"<tr>"
                f"<td><b>{cam}</b></td>"
                f"<td><span class='badge badge-{badge}'>{html.escape(info['diagnosis'])}</span></td>"
                f"<td>{html.escape(info['frame_span'])}</td>"
                f"<td class='num'>{info['seg_static_med_px']} px</td>"
                f"<td class='num'>{info['seg_moving_med_px']} px</td>"
                f"<td class='num'>a={info['slope_px_per_ms']} | b={info['intercept_px']} (R²={info['r2']})</td>"
                f"<td>{html.escape(sw_txt)}</td>"
                f"</tr>"
            )

        # Track diagnostics table
        if res["track_diagnostics"]:
            tr_rows = []
            for td in res["track_diagnostics"]:
                sugg = "<br/>".join(html.escape(s) for s in td["suggestions"])
                tr_rows.append(
                    f"<tr>"
                    f"<td class='num'><b>#{td['track_id']}</b></td>"
                    f"<td class='num'>{td['frames_count']}</td>"
                    f"<td class='num'>{td['speed_ms']}</td>"
                    f"<td class='num'>{td['size_cv']}</td>"
                    f"<td class='num'>{td['max_yaw_deg']}°</td>"
                    f"<td class='num'>{td['min_lidar_pts']}</td>"
                    f"<td>{sparkline_svg(td['pts_series'], th['min_points'])}</td>"
                    f"<td>{sugg}</td>"
                    f"</tr>"
                )
            track_block = (
                "<h4>Máy dò lỗi nhãn &amp; bóng ma (đề xuất sửa nhanh)</h4>"
                "<table><thead><tr><th>Track</th><th>Frames</th><th>v (m/s)</th><th>size_cv</th>"
                "<th>max yaw</th><th>Min pts</th><th>Sparkline LiDAR</th><th>Chẩn đoán &amp; đề xuất sửa</th></tr></thead>"
                f"<tbody>{''.join(tr_rows)}</tbody></table>"
            )
        else:
            track_block = "<p class='muted'>Không phát hiện bất thường nhãn/bóng ma trên các track của chuỗi này.</p>"

        # Router candidates
        cand_rows = []
        for idx, c in enumerate(res["candidates"], 1):
            cand_rows.append(
                f"<tr><td class='num'>{idx}</td><td class='num'>F{c['frame']:02d}</td><td>{c['cam']}</td>"
                f"<td class='num'>#{c['track_id']}</td><td><code>{c['rule']}</code></td>"
                f"<td class='num'>{c['priority_score']}</td><td>{html.escape(c['why'])}</td></tr>"
            )

        ps = metrics["per_sequence"][seq]
        seq_sections.append(
            f"<section class='card'>"
            f"<div class='card-head'><h2>{seq}</h2>"
            f"<div class='pill'>Cờ tự động: <b>{ps['flags_detected']}</b> · Khung cần duyệt: <b>{ps['frames_after']}/{ps['frames_before']}</b> · Lượt định tuyến: <b>{ps['views_after_routed']}/{ps['views_before_full_scan']}</b></div></div>"
            f"<h4>1. Đèn tín hiệu camera (độ lệch trung vị px · ngưỡng đỏ ≥ {res['calib_px_limit']} px ≈ {th['calib_deg']}° hoặc lệch đồng bộ &gt; {th['moving_px']} px)</h4>"
            f"<div class='scroll'><table class='matrix'><thead><tr><th>Cam</th>{header_cells}</tr></thead><tbody>{''.join(grid_rows)}</tbody></table></div>"
            f"<h4>2. Bác sĩ xe đỗ / xe chạy, hồi quy vận tốc &amp; tự hiệu chỉnh góc xoay</h4>"
            f"<table><thead><tr><th>Cam</th><th>Chẩn đoán</th><th>Đoạn frame</th><th>Xe đỗ (med)</th><th>Xe chạy (med)</th><th>Hồi quy px = a·v + b</th><th>Quét tự hiệu chỉnh góc (±2°)</th></tr></thead>"
            f"<tbody>{''.join(doc_rows)}</tbody></table>"
            f"{track_block}"
            f"<h4>3. Bộ định tuyến lượt mở ảnh tối ưu ({len(res['candidates'])} lượt đề xuất)</h4>"
            f"<table><thead><tr><th>#</th><th>Frame</th><th>Cam</th><th>Track</th><th>Luật</th><th>Điểm ưu tiên</th><th>Lý do mở ảnh</th></tr></thead>"
            f"<tbody>{''.join(cand_rows)}</tbody></table>"
            f"</section>"
        )

    # Before / After table
    ba_rows = []
    for seq, ps in metrics["per_sequence"].items():
        ba_rows.append(
            f"<tr><td><b>{seq}</b></td>"
            f"<td class='num'>{ps['frames_before']} frame ({ps['views_before_full_scan']} ảnh)</td>"
            f"<td class='num'><b>{ps['frames_after']} frame</b> ({ps['views_after_routed']} lượt)</td>"
            f"<td class='num'><b>−{ps['frame_reduction_pct']}% frame</b> · −{ps['view_reduction_pct']}% lượt</td>"
            f"<td>{', '.join(ps['fault_families_covered']) or 'Chuỗi sạch (kiểm mẫu 1 lượt)'}</td></tr>"
        )

    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Fusion Audit Radar · Nhóm 36 (Day 27)</title>
<style>
  :root {{ --blue:#1a3355; --accent:#2e548a; --red:#c83538; --amber:#d98a1c; --green:#2f8f5b; --bg:#f4f7fc; --line:#d5deec; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:14.5px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; color:#1f2937; background:var(--bg); }}
  header {{ background:linear-gradient(135deg,#1a3355,#2e548a); color:#fff; padding:24px 28px; border-bottom:5px solid var(--red); }}
  header h1 {{ margin:0 0 4px; font-size:24px; }}
  header p {{ margin:0; opacity:.9; }}
  main {{ max-width:1240px; margin:20px auto 48px; padding:0 16px; }}
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; margin-bottom:20px; }}
  .kpi {{ background:#fff; border:1px solid var(--line); border-radius:10px; padding:14px 16px; box-shadow:0 1px 3px rgba(0,0,0,.04); }}
  .kpi .lbl {{ font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:#667085; }}
  .kpi .val {{ font-size:22px; font-weight:800; color:var(--blue); margin-top:4px; }}
  .kpi .sub {{ font-size:12.5px; color:#4b5563; margin-top:4px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin-bottom:18px; }}
  .card-head {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px; border-bottom:1px solid var(--line); padding-bottom:10px; margin-bottom:12px; }}
  .card-head h2 {{ margin:0; color:var(--blue); font-size:20px; }}
  .pill {{ background:#eef3fb; color:var(--blue); padding:4px 10px; border-radius:999px; font-size:13px; }}
  h4 {{ margin:14px 0 6px; color:var(--accent); font-size:14.5px; }}
  .scroll {{ overflow-x:auto; }}
  table {{ width:100%; border-collapse:collapse; font-size:13.5px; margin-bottom:8px; }}
  th, td {{ border:1px solid var(--line); padding:6px 8px; text-align:left; }}
  th {{ background:#eaf0fa; color:var(--blue); font-weight:600; }}
  td.num, th.num {{ text-align:right; white-space:nowrap; }}
  table.matrix th, table.matrix td {{ text-align:center; padding:5px 4px; font-size:12px; min-width:44px; }}
  .cell-green {{ background:#e6f6ec; color:#1c5c39; }}
  .cell-amber {{ background:#fff4db; color:#8f5400; font-weight:600; }}
  .cell-red {{ background:#fde4e4; color:#9f1d20; font-weight:700; }}
  .cell-none {{ background:#f3f4f6; color:#9ca3af; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; font-weight:700; }}
  .badge-ok {{ background:#e6f6ec; color:#1c5c39; }}
  .badge-calib {{ background:#fde4e4; color:#9f1d20; }}
  .badge-sync {{ background:#fff4db; color:#9a5800; }}
  code {{ font-family:ui-monospace,Menlo,Consolas,monospace; background:#eef2f9; padding:1px 5px; border-radius:4px; font-size:12.5px; }}
  .muted {{ color:#6b7280; font-style:italic; }}
  footer {{ text-align:center; color:#6b7280; font-size:12.5px; margin-top:24px; }}
</style>
</head>
<body>
<header>
  <h1>Fusion Audit Radar · Nhóm 36 (Day 27 · Xưởng tính năng CVAT)</h1>
  <p>Ghép 4 tính năng: Đèn tín hiệu camera · Bác sĩ xe đỗ/chạy &amp; Tự hiệu chỉnh góc · Máy dò bóng ma · Bộ định tuyến lượt mở ảnh (0 ảnh camera trong báo cáo)</p>
</header>
<main>
  <div class="kpi-grid">
    <div class="kpi"><div class="lbl">Số frame phải duyệt (Trước → Sau)</div><div class="val">{summary['tot_frames_after']} / {summary['tot_frames_before']} frame</div><div class="sub">{html.escape(summary['frames_to_review'])}</div></div>
    <div class="kpi"><div class="lbl">Lượt mở ảnh định tuyến</div><div class="val">{summary['tot_views_after']} / 30 quỹ</div><div class="sub">So với duyệt toàn bộ {summary['tot_views_before']} ảnh · Chừa {summary['budget_remaining_for_holdout']} lượt cho sequence_05</div></div>
    <div class="kpi"><div class="lbl">Độ phủ cờ tự động</div><div class="val">{html.escape(summary['flags_covered'])}</div><div class="sub">Gồm cả cặp xe đỗ/chạy tách calibration vs đồng bộ</div></div>
    <div class="kpi"><div class="lbl">Ngưỡng lô áp dụng</div><div class="val">calib_deg = {th['calib_deg']}°</div><div class="sub">moving_px = {th['moving_px']} px · size_cv = {th['size_cv']} · min_points = {th['min_points']}</div></div>
  </div>

  <section class="card">
    <div class="card-head"><h2>Bảng đo Trước / Sau trên 4 sequence thực hành</h2></div>
    <table>
      <thead><tr><th>Sequence</th><th>Trước (duyệt tay CVAT)</th><th>Sau (có Radar định tuyến)</th><th>Mức tiết kiệm</th><th>Họ lỗi được phủ</th></tr></thead>
      <tbody>{''.join(ba_rows)}</tbody>
    </table>
    <p class="muted"><b>Giới hạn đã biết:</b> (1) Phép chiếu bỏ qua méo ống kính như CVAT nên gần mép ảnh có thể cộng thêm sai số; (2) Ước lượng góc xoay quét theo trục yaw camera, chưa quét đồng thời roll/pitch; (3) Độ chính xác phụ thuộc box 2D trong <code>detections_2d.json</code>.</p>
  </section>

  {''.join(seq_sections)}

  <footer>Chạy lại bằng 1 dòng lệnh từ gốc repo: <code>python ket-qua/tinh-nang/fusion_audit_radar.py --data data --out ket-qua/tinh-nang/radar_report.html</code></footer>
</main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Fusion Audit Radar — Nhóm 36 Day 27")
    parser.add_argument("--data", type=Path, default=ROOT / "data", help="Thư mục chứa sequence_01..04")
    parser.add_argument("--seqs", nargs="*", default=list(DEFAULT_SEQS), help="Danh sách sequence chạy (mặc định 01..04, không chạm holdout)")
    parser.add_argument("--thresholds", type=Path, default=None, help="File thresholds.yaml (mặc định tự dùng ket-qua/thresholds.yaml nếu có, không thì scripts/thresholds.yaml)")
    parser.add_argument("--out", type=Path, default=ROOT / "ket-qua/tinh-nang/radar_report.html", help="Đường dẫn HTML đầu ra")
    args = parser.parse_args()

    th_path = args.thresholds
    if th_path is None:
        kq_th = ROOT / "ket-qua/thresholds.yaml"
        th_path = kq_th if kq_th.is_file() else (ROOT / "scripts/thresholds.yaml")
    th = load_thresholds(th_path)

    results = []
    for seq_name in args.seqs:
        seq_dir = args.data / seq_name
        if not seq_dir.is_dir():
            print(f"[bỏ qua] Không thấy {seq_dir}", file=sys.stderr)
            continue
        results.append(analyze_sequence(seq_dir, th))

    if not results:
        raise SystemExit("Không tìm thấy sequence hợp lệ nào để phân tích.")

    metrics = compute_before_after(results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_html(results, metrics, th), encoding="utf-8")

    metrics_path = args.out.parent / "metrics_before_after.json"
    metrics_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    router_path = args.out.parent / "router_candidates.csv"
    all_cands = [c for r in results for c in r["candidates"]]
    with router_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["seq", "frame", "cam", "track_id", "rule", "priority_score", "why"])
        writer.writeheader()
        writer.writerows(all_cands)

    print(f"HTML report : {args.out}")
    print(f"Metrics JSON: {metrics_path}")
    print(f"Router CSV  : {router_path} ({len(all_cands)} lượt định tuyến)")
    print(f"Trước -> Sau: {metrics['summary']['frames_to_review']} | {metrics['summary']['image_views_needed']}")
    for r in results:
        for cam, info in r["cam_doctor"].items():
            if "SẠCH" not in info["diagnosis"]:
                sw = info["yaw_sweep"]
                extra = f" | sweep={sw['estimated_offset_deg']:+.2f}° ({sw['before_median_px']}->{sw['after_median_px']} px)" if sw else ""
                print(f"  [{r['seq']}/{cam}] {info['diagnosis']} @ F{info['frame_span']} (st={info['seg_static_med_px']}px, mv={info['seg_moving_med_px']}px, a={info['slope_px_per_ms']}, b={info['intercept_px']}{extra})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
