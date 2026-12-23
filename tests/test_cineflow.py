"""Unit tests for cineflow-ai."""

from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cineflow_ai.cli import main as cli_main  # noqa: E402
from cineflow_ai.core import (  # noqa: E402
    analyze_beat_sheet,
    build_cinematic_prompt,
    init_shoot_workspace,
    inventory_media,
    write_inventory_csv,
)
from cineflow_ai.safe_zone import compute_safe_zone, render_safe_zone_svg  # noqa: E402


class TestCineflowAI(unittest.TestCase):
    def test_init_shoot_dry_run_and_apply(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            preview = init_shoot_workspace(root, "Jaipur Reel", dry_run=True)
            self.assertFalse((root / "Jaipur_Reel").exists())
            self.assertTrue(preview["dry_run"])

            applied = init_shoot_workspace(root, "Jaipur Reel", dry_run=False)
            self.assertTrue((root / "Jaipur_Reel" / "01_RAW_CAM").is_dir())
            self.assertTrue(Path(str(applied["manifest_path"])).is_file())

    def test_inventory_flags_duplicates_and_writes_csv(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "media"
            src.mkdir()
            (src / "a.mp4").write_bytes(b"same-clip-bytes-0123456789")
            (src / "b.mp4").write_bytes(b"same-clip-bytes-0123456789")
            (src / "note.txt").write_text("ignore me", encoding="utf-8")

            records = inventory_media(src, use_ffprobe=False)
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0]["flags"], "")
            self.assertIn("DUPLICATE", str(records[1]["flags"]))
            self.assertEqual(records[1]["duplicate_of"], "a.mp4")

            out_csv = Path(td) / "report.csv"
            write_inventory_csv(records, out_csv)
            with out_csv.open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 2)

    def test_safe_zone_and_svg(self) -> None:
        zone = compute_safe_zone("reels", 1080, 1920)
        box = zone["safe_box_px"]
        self.assertEqual(box["x"], 54)  # type: ignore[index]
        self.assertEqual(box["y"], 211)  # type: ignore[index]
        svg = render_safe_zone_svg(zone)
        self.assertIn("<svg", svg)
        self.assertIn("REELS SAFE", svg)

        with self.assertRaises(ValueError):
            compute_safe_zone("unknown", 1080, 1920)

    def test_beat_sheet_warnings(self) -> None:
        rows = [
            {"start_s": "0", "end_s": "3.0", "shot_id": "S01", "label": "hook"},
            {"start_s": "2.5", "end_s": "7.0", "shot_id": "S01", "label": "body"},
        ]
        report = analyze_beat_sheet(rows, max_static_s=3.5)
        self.assertEqual(report["beat_count"], 2)
        warnings_text = " ".join(str(w) for w in report["warnings"])  # type: ignore[union-attr]
        self.assertIn("Slow opening hook", warnings_text)
        self.assertIn("overlap", warnings_text)
        self.assertIn("Reused shot_id", warnings_text)
        self.assertIn("holds 4.50s", warnings_text)

    def test_prompt_pack(self) -> None:
        pack = build_cinematic_prompt("a ceramic coffee cup steaming on walnut wood", aspect_ratio="16:9")
        self.assertEqual(pack["aspect_ratio"], "16:9")
        self.assertIn("walnut wood", str(pack["prompt"]))
        self.assertIn("watermarks", str(pack["negative_prompt"]))

    def test_cli_safe_zone_smoke(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli_main(["safe-zone", "--platform", "shorts", "--width", "1080", "--height", "1920"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["platform"], "shorts")


if __name__ == "__main__":
    unittest.main(verbosity=2)
