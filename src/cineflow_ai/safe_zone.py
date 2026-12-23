"""Platform safe-zone pixel calculator and SVG overlay generator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class SafeMargins:
    top_pct: float
    bottom_pct: float
    left_pct: float
    right_pct: float
    notes: str


# Fractional margins reserved for platform UI chrome (buttons, captions, status bars)
PLATFORM_PRESETS: Dict[str, SafeMargins] = {
    "reels": SafeMargins(0.11, 0.20, 0.05, 0.14, "Instagram Reels 9:16 UI-safe region"),
    "tiktok": SafeMargins(0.10, 0.22, 0.05, 0.16, "TikTok 9:16 caption + side-rail safe region"),
    "shorts": SafeMargins(0.11, 0.21, 0.05, 0.15, "YouTube Shorts 9:16 UI-safe region"),
    "square": SafeMargins(0.06, 0.06, 0.06, 0.06, "1:1 square stage balanced margin"),
    "youtube": SafeMargins(0.05, 0.05, 0.05, 0.05, "16:9 broadcast title-safe region"),
}


def compute_safe_zone(platform: str, width: int, height: int) -> Dict[str, object]:
    """Return exact pixel bounding box for safe text/logo placement."""
    key = platform.strip().lower()
    if key not in PLATFORM_PRESETS:
        raise ValueError(f"Unsupported platform '{platform}'. Choose from: {', '.join(sorted(PLATFORM_PRESETS))}")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive integers")

    m = PLATFORM_PRESETS[key]
    top_px = round(height * m.top_pct)
    bottom_px = round(height * m.bottom_pct)
    left_px = round(width * m.left_pct)
    right_px = round(width * m.right_pct)

    safe_w = max(0, width - left_px - right_px)
    safe_h = max(0, height - top_px - bottom_px)

    return {
        "platform": key,
        "canvas": {"width": width, "height": height},
        "margins_px": {"top": top_px, "bottom": bottom_px, "left": left_px, "right": right_px},
        "safe_box_px": {"x": left_px, "y": top_px, "width": safe_w, "height": safe_h},
        "notes": m.notes,
    }


def render_safe_zone_svg(zone: Dict[str, object]) -> str:
    """Render a transparent SVG safe-zone guide ready to drop into an NLE timeline."""
    canvas = zone["canvas"]  # type: ignore[assignment]
    box = zone["safe_box_px"]  # type: ignore[assignment]
    w, h = int(canvas["width"]), int(canvas["height"])  # type: ignore[index]
    x, y, bw, bh = int(box["x"]), int(box["y"]), int(box["width"]), int(box["height"])  # type: ignore[index]
    label = f"{zone['platform'].upper()} SAFE {bw}x{bh}"  # type: ignore[union-attr]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f'<rect x="0" y="0" width="{w}" height="{y}" fill="rgba(255,60,60,0.22)"/>'
        f'<rect x="0" y="{y + bh}" width="{w}" height="{h - (y + bh)}" fill="rgba(255,60,60,0.22)"/>'
        f'<rect x="0" y="{y}" width="{x}" height="{bh}" fill="rgba(255,165,0,0.18)"/>'
        f'<rect x="{x + bw}" y="{y}" width="{w - (x + bw)}" height="{bh}" fill="rgba(255,165,0,0.18)"/>'
        f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="none" stroke="#00e676" stroke-width="4" stroke-dasharray="14,10"/>'
        f'<text x="{x + 18}" y="{y + 42}" font-family="sans-serif" font-size="28" fill="#00e676">{label}</text>'
        f"</svg>\n"
    )
