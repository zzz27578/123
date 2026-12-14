#!/usr/bin/env python3
"""
Generic L1 Deterministic QA Gate for Live2D AI-split assets.
Dependencies: Pillow, numpy, scipy (zero heavy CV/ML dependencies).

Checks:
  1. Resolution & sharpness (Laplacian variance) vs optional master.
  2. Native RGBA alpha check & fake painted checkerboard detection.
  3. Dynamic corner green-screen uniformity & VFX despill green-spill check.
  4. Optional phase-correlation alignment shift (px) & SSIM vs master.
  5. Optional isolated floating speck count & opaque-center check (e.g. back hair).

Usage:
    python qa_l1_check.py --candidate path/to/img.png
    python qa_l1_check.py --candidate path/to/img.png --master path/to/master.png --expect transparent
    python qa_l1_check.py --dir 02_generation_batches/02_独立前刘海与果冻眼核心 --expect transparent
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from scipy.ndimage import label, laplace, uniform_filter


IMAGE_EXTS = {".png", ".webp", ".jpg", ".jpeg"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def to_luma(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]


def estimate_corner_bg(rgb: np.ndarray, border: int = 24) -> dict[str, Any]:
    """Dynamically sample top/bottom corners to detect actual chroma green color & uniformity."""
    h, w, _ = rgb.shape
    b = max(4, min(border, h // 10, w // 10))
    top_corners = np.concatenate(
        [rgb[:b, :b].reshape(-1, 3), rgb[:b, -b:].reshape(-1, 3)], axis=0
    )
    g_dom = top_corners[:, 1] - np.maximum(top_corners[:, 0], top_corners[:, 2])
    is_green = g_dom > 35.0
    if float(is_green.mean()) < 0.5:
        return {
            "is_green_screen": False,
            "corner_rgb_mean": [round(float(x), 2) for x in top_corners.mean(axis=0)],
            "corner_rgb_std": [round(float(x), 2) for x in top_corners.std(axis=0)],
            "green_dominance_mean": round(float(g_dom.mean()), 2),
        }
    g_pix = top_corners[is_green]
    return {
        "is_green_screen": True,
        "bg_rgb": [round(float(x), 2) for x in g_pix.mean(axis=0)],
        "bg_std": [round(float(x), 2) for x in g_pix.std(axis=0)],
        "green_dominance_mean": round(float(g_dom[is_green].mean()), 2),
    }


def detect_fake_checkerboard(rgb: np.ndarray, alpha: np.ndarray) -> dict[str, Any]:
    """
    Detect opaque painted gray/white transparency checkerboards in corners.
    A genuine transparent PNG has alpha ~ 0 in corners; a fake checkerboard has
    alpha == 255 with bimodal near-neutral gray/white pixels and alternating grid edges.
    """
    h, w, _ = rgb.shape
    b = max(24, min(96, h // 8, w // 8))
    patches = [
        (rgb[:b, :b], alpha[:b, :b]),
        (rgb[:b, -b:], alpha[:b, -b:]),
        (rgb[-b:, :b], alpha[-b:, :b]),
        (rgb[-b:, -b:], alpha[-b:, -b:]),
    ]
    suspect_corners = 0
    for p_rgb, p_a in patches:
        if float((p_a > 240).mean()) < 0.85:
            continue
        sat = np.max(p_rgb, axis=2) - np.min(p_rgb, axis=2)
        neutral_ratio = float((sat < 14.0).mean())
        luma = to_luma(p_rgb)
        # Checkerboards have high mid-to-bright luma with significant bimodal variance & sharp 1D transitions
        dx = np.abs(np.diff(luma, axis=1))
        dy = np.abs(np.diff(luma, axis=0))
        sharp_steps = float(((dx > 18.0) & (dx < 110.0)).mean() + ((dy > 18.0) & (dy < 110.0)).mean())
        luma_std = float(luma.std())
        if neutral_ratio > 0.90 and 12.0 < luma_std < 65.0 and sharp_steps > 0.04:
            suspect_corners += 1
    return {
        "suspected_fake_checkerboard": suspect_corners >= 2,
        "suspect_corner_count": suspect_corners,
    }


def compute_sharpness(rgb: np.ndarray, mask: np.ndarray | None = None) -> float:
    luma = to_luma(rgb)
    lap = laplace(luma)
    if mask is not None and int(mask.sum()) > 100:
        return float(np.var(lap[mask]))
    return float(np.var(lap))


def estimate_shift_phase_corr(img_a: np.ndarray, img_b: np.ndarray) -> tuple[float, float]:
    """Estimate sub-pixel (dx, dy) translation via FFT phase correlation on luminance."""
    la = to_luma(img_a)
    lb = to_luma(img_b)
    la = la - la.mean()
    lb = lb - lb.mean()
    fa = np.fft.rfft2(la)
    fb = np.fft.rfft2(lb)
    cross = fa * np.conj(fb)
    denom = np.abs(cross) + 1e-8
    corr = np.fft.irfft2(cross / denom, s=la.shape)
    h, w = corr.shape
    max_idx = np.unravel_index(int(np.argmax(corr)), corr.shape)
    dy = float(max_idx[0] if max_idx[0] <= h // 2 else max_idx[0] - h)
    dx = float(max_idx[1] if max_idx[1] <= w // 2 else max_idx[1] - w)
    return dx, dy


def compute_ssim(img_a: np.ndarray, img_b: np.ndarray, mask: np.ndarray | None = None) -> float:
    la = to_luma(img_a)
    lb = to_luma(img_b)
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    mu_a = uniform_filter(la, size=7)
    mu_b = uniform_filter(lb, size=7)
    sig_a = uniform_filter(la * la, size=7) - mu_a * mu_a
    sig_b = uniform_filter(lb * lb, size=7) - mu_b * mu_b
    sig_ab = uniform_filter(la * lb, size=7) - mu_a * mu_b
    ssim_map = ((2 * mu_a * mu_b + c1) * (2 * sig_ab + c2)) / (
        (mu_a * mu_a + mu_b * mu_b + c1) * (sig_a + sig_b + c2) + 1e-8
    )
    if mask is not None and int(mask.sum()) > 100:
        return float(np.mean(ssim_map[mask]))
    return float(np.mean(ssim_map))


def analyze_candidate(
    candidate_path: Path,
    master_path: Path | None = None,
    expect: str = "auto",
    min_size: int = 1800,
    check_solid_center: bool = False,
) -> dict[str, Any]:
    im = Image.open(candidate_path)
    raw_mode = im.mode
    w, h = im.size
    rgba = np.array(im.convert("RGBA"), dtype=np.float32)
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3]

    transparent_ratio = float((alpha < 10).mean())
    semi_ratio = float(((alpha >= 10) & (alpha <= 245)).mean())
    opaque_ratio = float((alpha > 245).mean())
    has_native_alpha = raw_mode in {"RGBA", "LA", "PA"} and transparent_ratio > 0.02

    checker_info = detect_fake_checkerboard(rgb, alpha)
    corner_bg = estimate_corner_bg(rgb)

    # Edge green spill & isolated specks on transparent candidates
    fg_mask = alpha > 20
    lbl, num_comp = label(fg_mask)
    isolated_specks = 0
    if num_comp > 1:
        counts = np.bincount(lbl.ravel())[1:]
        isolated_specks = int(np.sum((counts > 0) & (counts <= 12)))

    # Detect edge green spill (VFX average threshold)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    g_lim = np.minimum(np.maximum(r, b), 0.55 * r + 0.45 * b + 1.0)
    edge_band = (alpha > 15) & (alpha < 240)
    green_spill_px = int(np.sum(edge_band & ((g - g_lim) > 12.0)))

    sharpness = compute_sharpness(rgb, fg_mask if fg_mask.any() else None)

    issues: list[str] = []
    if max(w, h) < min_size:
        issues.append(f"LOW_RES: {w}x{h} < min_size {min_size} (check for batch >=4 collapse)")
    if checker_info["suspected_fake_checkerboard"]:
        issues.append("FAKE_CHECKERBOARD: corners look like opaque painted checkerboard")
    if expect == "transparent" and not has_native_alpha:
        issues.append("NO_NATIVE_ALPHA: expected transparent RGBA but image is opaque")
    if expect == "greenscreen" and not corner_bg["is_green_screen"]:
        issues.append("NO_GREENSCREEN: expected chroma green corners but did not detect green screen")
    if expect == "transparent" and green_spill_px > 50:
        issues.append(f"GREEN_SPILL: {green_spill_px} semi-transparent edge pixels show green spill")

    result: dict[str, Any] = {
        "file": str(candidate_path.name),
        "sha256_short": sha256_file(candidate_path)[:12],
        "size": [w, h],
        "raw_mode": raw_mode,
        "has_native_alpha": has_native_alpha,
        "alpha_ratios": {
            "transparent": round(transparent_ratio, 4),
            "semi": round(semi_ratio, 4),
            "opaque": round(opaque_ratio, 4),
        },
        "fake_checkerboard": checker_info,
        "corner_bg": corner_bg,
        "sharpness_lap_var": round(sharpness, 2),
        "isolated_specks_le_12px": isolated_specks,
        "edge_green_spill_px": green_spill_px,
    }

    if check_solid_center:
        cy0, cy1 = int(h * 0.35), int(h * 0.65)
        cx0, cx1 = int(w * 0.38), int(w * 0.62)
        center_hole_ratio = float((alpha[cy0:cy1, cx0:cx1] < 200).mean())
        result["center_hole_ratio"] = round(center_hole_ratio, 4)
        if center_hole_ratio > 0.05:
            issues.append(
                f"HOLLOW_CENTER: {center_hole_ratio:.1%} transparent in center box (back hair must be solid)"
            )

    if master_path is not None:
        m_im = Image.open(master_path).convert("RGBA")
        if m_im.size != (w, h):
            m_im = m_im.resize((w, h), Image.Resampling.LANCZOS)
        m_rgba = np.array(m_im, dtype=np.float32)
        m_rgb = m_rgba[:, :, :3]
        dx, dy = estimate_shift_phase_corr(m_rgb, rgb)
        shift_px = float(np.hypot(dx, dy))
        common_mask = (alpha > 200) & (m_rgba[:, :, 3] > 200)
        ssim_val = compute_ssim(m_rgb, rgb, common_mask if common_mask.any() else None)
        m_sharp = compute_sharpness(m_rgb, common_mask if common_mask.any() else None)
        sharp_ratio = sharpness / max(m_sharp, 1e-6)
        result["vs_master"] = {
            "master": str(master_path.name),
            "shift_dx": round(dx, 2),
            "shift_dy": round(dy, 2),
            "shift_px": round(shift_px, 2),
            "overlap_ssim": round(ssim_val, 4),
            "sharpness_ratio": round(sharp_ratio, 3),
        }
        if shift_px > 1.5:
            issues.append(f"MISALIGNED: estimated shift {shift_px:.2f}px > 1.5px")
        if sharp_ratio < 0.70:
            issues.append(f"BLURRY_VS_MASTER: sharpness ratio {sharp_ratio:.2f} < 0.70")

    result["status"] = "PASS" if not issues else "FAIL"
    result["issues"] = issues
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deterministic L1 QA check for AI-generated Live2D part layers."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path, help="Single candidate image path.")
    group.add_argument("--dir", type=Path, help="Directory of candidate images to inspect.")
    parser.add_argument("--master", type=Path, default=None, help="Optional frozen master image.")
    parser.add_argument(
        "--expect",
        choices=["auto", "transparent", "greenscreen"],
        default="auto",
        help="Expected background mode (default: auto).",
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=1800,
        help="Minimum long-edge resolution in pixels (default: 1800 for 2K checks; use 800 for 1K).",
    )
    parser.add_argument(
        "--check-solid-center",
        action="store_true",
        help="Flag if center box has transparent holes (useful for solid back hair).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional path to save JSON report.",
    )
    args = parser.parse_args()

    targets: list[Path] = []
    if args.candidate is not None:
        targets = [args.candidate]
    else:
        targets = sorted(
            p
            for p in args.dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in IMAGE_EXTS
            and not p.name.startswith("参考图")
            and not p.name.startswith("master_")
        )

    if not targets:
        print("No candidate images found.", file=sys.stderr)
        sys.exit(2)

    reports = [
        analyze_candidate(
            p,
            master_path=args.master,
            expect=args.expect,
            min_size=args.min_size,
            check_solid_center=args.check_solid_center,
        )
        for p in targets
    ]

    output = {
        "checked_count": len(reports),
        "pass_count": sum(1 for r in reports if r["status"] == "PASS"),
        "fail_count": sum(1 for r in reports if r["status"] == "FAIL"),
        "results": reports,
    }
    text = json.dumps(output, ensure_ascii=False, indent=2)
    print(text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")

    sys.exit(0 if output["fail_count"] == 0 else 1)


if __name__ == "__main__":
    main()
