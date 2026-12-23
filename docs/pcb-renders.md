# Reusable PCB render workflow

`FortneyManufacturingLLC/.github/.github/workflows/pcb-renders.yml` renders KiCad board images on GitHub-hosted Ubuntu runners and can commit them back to the calling repo or upload them as an artifact.

## What it does

1. Installs KiCad 9 (`kicad-cli`) and `xvfb` on `ubuntu-24.04`.
2. Runs `kicad-cli pcb render` from top and bottom (`images/<prefix>_top.png` and `images/<prefix>_bottom.png`).
3. Optionally exports 2D copper + silkscreen + edge views (`images/<pcb-prefix>_top.png` / `_bottom.png`).
4. Optionally runs a repo-specific `extra-command` (for example, demo carrier-board renders).
5. Uploads the image directory as an artifact and, when `commit: true`, commits changed images back to the caller repo.

## Caller example

```yaml
name: Render board images

on:
  workflow_dispatch:
  push:
    branches: [main]
    paths:
      - 'kicad/**'
      - 'reports/*.step'
      - '.github/scripts/**'
      - '.github/workflows/render-images.yml'

permissions:
  contents: write   # needed when commit: true

jobs:
  images:
    uses: FortneyManufacturingLLC/.github/.github/workflows/pcb-renders.yml@main
    with:
      board: kicad/board.kicad_pcb
      images-dir: images
      prefix: 3d
      width: 2200
      height: 1400
      rotate: "-24,-14,18"
      zoom: "0.86"
      render-2d: true
      pcb-prefix: pcb
      extra-command: "python3 .github/scripts/render_extra.py"
      commit: true
      commit-message: "Update generated board images"
```

## Inputs

| Input | Default | Description |
|---|---|---|
| `board` | (required) | Path to `.kicad_pcb` in the caller repo |
| `images-dir` | `images` | Output directory |
| `prefix` | `3d` | 3D image prefix: `<prefix>_top.png`, `<prefix>_bottom.png` |
| `width` / `height` | `2200` / `1400` | 3D output size in px |
| `rotate` | `-24,-14,18` | `kicad-cli pcb render --rotate X,Y,Z` |
| `zoom` | `0.86` | `kicad-cli pcb render --zoom` |
| `render-2d` | `false` | Also render 2D SVG-derived PNGs (needs PyMuPDF, installed automatically) |
| `pcb-prefix` | `pcb` | 2D image prefix |
| `extra-command` | empty | Shell command run from the caller repo root after base renders; receives `IMAGES_DIR`, `BOARD_PATH`, `KICAD_CLI` env vars |
| `commit` | `false` | Commit changed files in `images-dir` back to the caller repo |
| `commit-message` | `Update generated board images` | Commit message |
| `artifact-name` | `pcb-rendered-images` | Uploaded artifact name |

The runner's system Python has KiCad's `pcbnew` module, so repo-specific `extra-command` scripts can build temporary demo PCBs too. Use `python3` in `extra-command` (GitHub's Ubuntu image does not provide a `python` alias).

## Notes

- `pcb render` is run under `xvfb-run` with Mesa software rendering (`LIBGL_ALWAYS_SOFTWARE=1`) on headless runners.
- The reusable workflow's helper script lives at `scripts/render_kicad_images.py` in this repository.
- Callers can also run the helper locally: `python3 scripts/render_kicad_images.py --board path/to/board.kicad_pcb --images-dir images`.
