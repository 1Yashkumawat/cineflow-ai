"""Command-line interface for cineflow-ai."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import List, Optional

from . import __version__
from .core import (
    analyze_beat_sheet,
    build_cinematic_prompt,
    init_shoot_workspace,
    inventory_media,
    write_inventory_csv,
)
from .safe_zone import PLATFORM_PRESETS, compute_safe_zone, render_safe_zone_svg


def _cmd_init_shoot(args: argparse.Namespace) -> int:
    result = init_shoot_workspace(Path(args.root), args.name, dry_run=args.dry_run)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_inventory(args: argparse.Namespace) -> int:
    records = inventory_media(Path(args.src), use_ffprobe=not args.no_ffprobe)
    if args.csv_out:
        write_inventory_csv(records, Path(args.csv_out))
    print(json.dumps({"count": len(records), "records": records}, indent=2))
    return 0


def _cmd_safe_zone(args: argparse.Namespace) -> int:
    zone = compute_safe_zone(args.platform, args.width, args.height)
    if args.svg_out:
        out_path = Path(args.svg_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_safe_zone_svg(zone), encoding="utf-8")
        zone["svg_out"] = str(out_path)
    print(json.dumps(zone, indent=2))
    return 0


def _cmd_beat_sheet(args: argparse.Namespace) -> int:
    with Path(args.csv).open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    report = analyze_beat_sheet(rows, max_static_s=args.max_static_s)
    print(json.dumps(report, indent=2))
    return 0


def _cmd_prompt_pack(args: argparse.Namespace) -> int:
    pack = build_cinematic_prompt(
        subject=args.subject,
        framing=args.framing,
        lens=args.lens,
        movement=args.movement,
        lighting=args.lighting,
        palette=args.palette,
        aspect_ratio=args.aspect_ratio,
        style=args.style,
    )
    print(json.dumps(pack, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cineflow",
        description="Open-source cinematic AI & video-workflow CLI for filmmakers and creators.",
    )
    parser.add_argument("--version", action="version", version=f"cineflow-ai {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-shoot", help="Create a non-destructive production folder structure")
    p_init.add_argument("--root", default=".", help="Parent directory")
    p_init.add_argument("--name", required=True, help="Project name")
    p_init.add_argument("--dry-run", action="store_true", help="Preview folders without creating them")
    p_init.set_defaults(func=_cmd_init_shoot)

    p_inv = sub.add_parser("inventory", help="Read-only media scan flagging duplicates, HDR, and VFR")
    p_inv.add_argument("--src", required=True, help="Source media folder")
    p_inv.add_argument("--csv-out", default="", help="Optional CSV output path")
    p_inv.add_argument("--no-ffprobe", action="store_true", help="Skip ffprobe calls")
    p_inv.set_defaults(func=_cmd_inventory)

    p_sz = sub.add_parser("safe-zone", help="Calculate platform UI safe-zone pixels and optional SVG overlay")
    p_sz.add_argument("--platform", choices=tuple(sorted(PLATFORM_PRESETS)), default="reels")
    p_sz.add_argument("--width", type=int, default=1080)
    p_sz.add_argument("--height", type=int, default=1920)
    p_sz.add_argument("--svg-out", default="", help="Optional SVG overlay file path")
    p_sz.set_defaults(func=_cmd_safe_zone)

    p_bs = sub.add_parser("beat-sheet", help="Audit edit pacing, hook duration, and shot reuse from CSV")
    p_bs.add_argument("--csv", required=True, help="CSV with start_s,end_s,shot_id,label columns")
    p_bs.add_argument("--max-static-s", type=float, default=3.5)
    p_bs.set_defaults(func=_cmd_beat_sheet)

    p_pp = sub.add_parser("prompt-pack", help="Generate structured cinematic AI shot prompt JSON")
    p_pp.add_argument("--subject", required=True)
    p_pp.add_argument("--framing", default="medium close-up")
    p_pp.add_argument("--lens", default="35mm anamorphic f/2.0")
    p_pp.add_argument("--movement", default="slow stabilized push-in")
    p_pp.add_argument("--lighting", default="warm golden-hour rim light with soft ambient fill")
    p_pp.add_argument("--palette", default="rich teal shadows and warm amber highlights")
    p_pp.add_argument("--aspect-ratio", default="9:16")
    p_pp.add_argument("--style", default="natural 35mm film grain, realistic skin texture")
    p_pp.set_defaults(func=_cmd_prompt_pack)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
