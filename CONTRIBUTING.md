# Contributing to cineflow-ai

Thank you for helping build open-source tools for filmmakers and video editors!

## Setup

```bash
git clone https://github.com/1Yashkumawat/cineflow-ai.git
cd cineflow-ai
python3 -m unittest discover -s tests -v
```

## Guidelines

1. Keep core commands **zero-dependency** (Python 3.9+ stdlib) whenever practical; optional tools like `ffprobe` must degrade gracefully when absent.
2. Never add destructive operations that modify or delete original camera media. Always offer `--dry-run` on commands that touch the filesystem.
3. Add or update unit tests in `tests/` for every new feature or bug fix.
4. Keep PRs focused and small, describing the creator workflow problem you solved.
