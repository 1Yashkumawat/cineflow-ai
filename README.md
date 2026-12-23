# cineflow-ai

Open-source cinematic AI & video-workflow CLI toolkit for filmmakers, video editors, and content creators.

Zero external Python dependencies (Python 3.9+ standard library; optional `ffprobe` for HDR/VFR/codec telemetry).

## Features

- **`init-shoot`** — Creates a clean, non-destructive production folder structure (`01_RAW_CAM` through `07_DOCS`) with a JSON manifest and `--dry-run` preview.
- **`inventory`** — Read-only media scanner that flags duplicate files (SHA-256 head/tail+size digest) and, when `ffprobe` is installed, flags HDR transfer curves and variable frame rate (VFR) clips. Exports CSV + JSON.
- **`safe-zone`** — Computes pixel-accurate UI-safe bounding boxes for **Instagram Reels**, **TikTok**, **YouTube Shorts** (`9:16`), **Square** (`1:1`), and **YouTube** (`16:9`), and exports a transparent **SVG overlay guide** ready to drop into any NLE timeline.
- **`beat-sheet`** — Audits CSV edit timelines (`start_s,end_s,shot_id,label`) for slow opening hooks, long static holds, timeline overlaps, and accidental shot reuse.
- **`prompt-pack`** — Builds deterministic, structured cinematic shot prompts (framing, lens, movement, lighting, palette, texture, aspect ratio, negative constraints) as JSON.

## Install

```bash
git clone https://github.com/1Yashkumawat/cineflow-ai.git
cd cineflow-ai
pip install -e .
```

Or run directly with zero install:

```bash
PYTHONPATH=src python3 -m cineflow_ai --help
```

## Quick Start

```bash
# 1. Preview a non-destructive shoot workspace
cineflow init-shoot --root ~/Movies --name "Jaipur Short" --dry-run

# 2. Scan raw footage read-only and save CSV inventory
cineflow inventory --src /path/to/raw_clips --csv-out inventory.csv

# 3. Generate a Reels 9:16 safe-zone SVG overlay for 1080x1920
cineflow safe-zone --platform reels --width 1080 --height 1920 --svg-out reels_safe.svg

# 4. Validate pacing and duplicate shots in a CSV beat sheet
cineflow beat-sheet --csv beats.csv --max-static-s 3.5

# 5. Build a structured cinematic AI shot prompt
cineflow prompt-pack --subject "neon-lit rain alley in Jaipur" --lens "35mm anamorphic f/1.8"
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- [ ] `v0.1.0` — Core zero-dependency CLI (`init-shoot`, `inventory`, `safe-zone`, `beat-sheet`, `prompt-pack`), CI, and unit tests
- [ ] `v0.2.0` — EDL / FCPXML marker export from `beat-sheet` and proxy preset command generator
- [ ] `v0.3.0` — Color-science LUT/transfer preset validator and PyPI package release

## Contributing & Security

- See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Report security issues privately per [SECURITY.md](SECURITY.md).

## License

MIT License — see [LICENSE](LICENSE).
