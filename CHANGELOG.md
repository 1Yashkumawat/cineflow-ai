# Changelog

## [0.1.0] - 2026-12-23

### Added
- Zero-dependency Python 3.9+ CLI (`cineflow`) with five subcommands:
  - `init-shoot`: non-destructive production folder tree generator with `--dry-run` and JSON manifest
  - `inventory`: read-only media scanner with duplicate detection, optional `ffprobe` HDR/VFR flags, and CSV export
  - `safe-zone`: platform safe-area calculator (`reels`, `tiktok`, `shorts`, `square`, `youtube`) with SVG overlay export
  - `beat-sheet`: CSV pacing, hook speed, overlap, and duplicate shot auditor
  - `prompt-pack`: deterministic cinematic AI shot prompt JSON generator
- Unit test suite (`tests/test_cineflow.py`) and GitHub Actions CI workflow (Python 3.9–3.12).
- Full open-source governance docs (`LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue/PR templates).
