"""Core filmmaker & video-editor utilities (zero external Python dependencies)."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mxf", ".mkv", ".avi", ".webm", ".m4v"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".webp", ".tiff", ".dng", ".raw"}

STANDARD_SHOOT_DIRS = (
    "01_RAW_CAM",
    "02_PROXIES",
    "03_AUDIO",
    "04_GFX_OVERLAYS",
    "05_TIMELINES",
    "06_EXPORTS",
    "07_DOCS",
)

HDR_TRANSFER_MARKERS = {"smpte2084", "arib-std-b67", "bt2020-10", "bt2020-12"}


def init_shoot_workspace(root: Path, project_name: str, dry_run: bool = False) -> Dict[str, object]:
    """Create a deterministic, non-destructive video production folder tree."""
    safe_name = "_".join(project_name.strip().split()) or "untitled_shoot"
    target = root / safe_name
    created_dirs: List[str] = []
    for sub in STANDARD_SHOOT_DIRS:
        p = target / sub
        created_dirs.append(str(p))
        if not dry_run:
            p.mkdir(parents=True, exist_ok=True)

    manifest = {
        "project": safe_name,
        "root": str(target),
        "directories": list(STANDARD_SHOOT_DIRS),
        "dry_run": dry_run,
    }
    manifest_path = target / "07_DOCS" / "shoot_manifest.json"
    if not dry_run:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest


def fast_file_digest(path: Path, sample_bytes: int = 1024 * 1024) -> str:
    """Compute SHA-256 prefix digest over head+tail+size for fast duplicate flagging."""
    size = path.stat().st_size
    h = hashlib.sha256()
    h.update(str(size).encode("utf-8"))
    with path.open("rb") as fh:
        h.update(fh.read(sample_bytes))
        if size > sample_bytes:
            fh.seek(max(0, size - sample_bytes))
            h.update(fh.read(sample_bytes))
    return h.hexdigest()[:16]


def classify_media_kind(path: Path) -> Optional[str]:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext in IMAGE_EXTENSIONS:
        return "image"
    return None


def _parse_ratio(value: Optional[str]) -> Optional[float]:
    if not value or value in ("0/0", "N/A"):
        return None
    if "/" in value:
        num_s, den_s = value.split("/", 1)
        try:
            den = float(den_s)
            return round(float(num_s) / den, 3) if den != 0 else None
        except ValueError:
            return None
    try:
        return round(float(value), 3)
    except ValueError:
        return None


def probe_video_ffprobe(path: Path) -> Dict[str, object]:
    """Read-only ffprobe inspection (returns empty dict if ffprobe is unavailable)."""
    if not shutil.which("ffprobe"):
        return {}
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
        if proc.returncode != 0 or not proc.stdout.strip():
            return {}
        data = json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {}

    streams = data.get("streams") or []
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    fmt = data.get("format") or {}
    if not vstream:
        return {"duration_s": _parse_ratio(fmt.get("duration"))}

    r_fps = _parse_ratio(vstream.get("r_frame_rate"))
    avg_fps = _parse_ratio(vstream.get("avg_frame_rate"))
    vfr = bool(r_fps and avg_fps and abs(r_fps - avg_fps) > 0.25)
    color_trc = str(vstream.get("color_transfer") or "").lower()
    is_hdr = color_trc in HDR_TRANSFER_MARKERS

    return {
        "width": vstream.get("width"),
        "height": vstream.get("height"),
        "codec": vstream.get("codec_name"),
        "r_fps": r_fps,
        "avg_fps": avg_fps,
        "is_vfr": vfr,
        "color_transfer": color_trc or None,
        "is_hdr": is_hdr,
        "duration_s": _parse_ratio(fmt.get("duration")),
    }


def inventory_media(source_dir: Path, use_ffprobe: bool = True) -> List[Dict[str, object]]:
    """Scan a directory read-only and flag duplicates, HDR, and VFR clips."""
    records: List[Dict[str, object]] = []
    seen_digests: Dict[str, str] = {}

    for root, dirs, files in os.walk(source_dir):
        dirs.sort()
        for fname in sorted(files):
            if fname.startswith("."):
                continue
            fpath = Path(root) / fname
            kind = classify_media_kind(fpath)
            if kind is None:
                continue
            digest = fast_file_digest(fpath)
            dup_of = seen_digests.get(digest)
            if dup_of is None:
                seen_digests[digest] = str(fpath.relative_to(source_dir))

            flags: List[str] = []
            if dup_of is not None:
                flags.append("DUPLICATE")

            probe: Dict[str, object] = {}
            if use_ffprobe and kind == "video":
                probe = probe_video_ffprobe(fpath)
                if probe.get("is_hdr"):
                    flags.append("HDR_CHECK")
                if probe.get("is_vfr"):
                    flags.append("VFR_CHECK")

            records.append(
                {
                    "relative_path": str(fpath.relative_to(source_dir)),
                    "kind": kind,
                    "size_bytes": fpath.stat().st_size,
                    "digest16": digest,
                    "duplicate_of": dup_of or "",
                    "width": probe.get("width", ""),
                    "height": probe.get("height", ""),
                    "codec": probe.get("codec", ""),
                    "avg_fps": probe.get("avg_fps", ""),
                    "duration_s": probe.get("duration_s", ""),
                    "flags": ",".join(flags),
                }
            )
    return records


def write_inventory_csv(records: List[Dict[str, object]], out_csv: Path) -> None:
    fields = [
        "relative_path",
        "kind",
        "size_bytes",
        "digest16",
        "duplicate_of",
        "width",
        "height",
        "codec",
        "avg_fps",
        "duration_s",
        "flags",
    ]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def analyze_beat_sheet(rows: List[Dict[str, str]], max_static_s: float = 3.5) -> Dict[str, object]:
    """Validate pacing, hook speed, and shot-reuse overlaps on a CSV beat sheet.

    Expected columns: start_s, end_s, shot_id, label (label optional).
    """
    if not rows:
        return {"beat_count": 0, "total_duration_s": 0.0, "warnings": ["Beat sheet is empty."]}

    parsed: List[Tuple[float, float, str, str]] = []
    warnings: List[str] = []
    seen_shots: Dict[str, int] = {}

    for idx, row in enumerate(rows, start=1):
        try:
            start_s = float(row["start_s"])
            end_s = float(row["end_s"])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"Row {idx} missing numeric start_s/end_s") from exc
        if end_s <= start_s:
            raise ValueError(f"Row {idx} has end_s <= start_s ({start_s} -> {end_s})")
        shot_id = str(row.get("shot_id") or "").strip()
        label = str(row.get("label") or "").strip()
        parsed.append((start_s, end_s, shot_id, label))

    parsed.sort(key=lambda item: (item[0], item[1]))
    durations: List[float] = []
    for i, (s, e, shot_id, label) in enumerate(parsed):
        dur = round(e - s, 3)
        durations.append(dur)
        if i == 0 and dur > 2.2:
            warnings.append(f"Slow opening hook ({dur:.2f}s > 2.2s recommended).")
        if dur > max_static_s:
            warnings.append(f"Beat {i + 1} ({label or shot_id or 'unnamed'}) holds {dur:.2f}s (> {max_static_s:.1f}s).")
        if i > 0 and s < parsed[i - 1][1]:
            warnings.append(f"Timeline overlap between beat {i} and beat {i + 1} at {s:.2f}s.")
        if shot_id:
            if shot_id in seen_shots:
                warnings.append(f"Reused shot_id '{shot_id}' (first seen at beat {seen_shots[shot_id]}).")
            else:
                seen_shots[shot_id] = i + 1

    total_s = round(parsed[-1][1] - parsed[0][0], 3)
    return {
        "beat_count": len(parsed),
        "total_duration_s": total_s,
        "avg_beat_s": round(sum(durations) / len(durations), 3),
        "min_beat_s": min(durations),
        "max_beat_s": max(durations),
        "unique_shots": len(seen_shots),
        "warnings": warnings,
    }


def build_cinematic_prompt(
    subject: str,
    framing: str = "medium close-up",
    lens: str = "35mm anamorphic f/2.0",
    movement: str = "slow stabilized push-in",
    lighting: str = "warm golden-hour rim light with soft ambient fill",
    palette: str = "rich teal shadows and warm amber highlights",
    aspect_ratio: str = "9:16",
    style: str = "natural 35mm film grain, realistic skin texture",
    negative: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Generate a deterministic, structured cinematic shot prompt for AI video tools."""
    neg_items = negative or [
        "plastic skin",
        "watermarks",
        "extra fingers",
        "flickering text",
        "over-saturated neon wash",
    ]
    prompt_text = (
        f"{framing.capitalize()} of {subject.strip()}. "
        f"Shot on {lens}, camera movement: {movement}. "
        f"Lighting: {lighting}. Color palette: {palette}. "
        f"Texture & grade: {style}. Aspect ratio {aspect_ratio}."
    )
    return {
        "aspect_ratio": aspect_ratio,
        "framing": framing,
        "lens": lens,
        "movement": movement,
        "lighting": lighting,
        "palette": palette,
        "style": style,
        "prompt": prompt_text,
        "negative_prompt": ", ".join(neg_items),
    }
