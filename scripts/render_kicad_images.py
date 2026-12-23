#!/usr/bin/env python3
"""Generic KiCad board image renderer for Fortney Manufacturing repos.

Renders 3D top/bottom hero images with kicad-cli, optionally renders 2D
copper/silkscreen/edge images via SVG + PyMuPDF, and optionally runs a
repository-specific post-render command (for example, carrier-board demos).

Environment overrides:
  KICAD_CLI       path to kicad-cli (default: find on PATH)
  IMAGES_DIR      output directory (default: --images-dir)
  BOARD_PATH      board path (default: --board)
  EXTRA_COMMAND   post-render shell command (default: --extra-command)
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd, env=None, shell=False):
    print("+", cmd if isinstance(cmd, str) else " ".join(str(c) for c in cmd), flush=True)
    subprocess.run(cmd, check=True, env=env, shell=shell)


def main():
    ap = argparse.ArgumentParser(description="Render KiCad board images")
    ap.add_argument("--board", default=os.environ.get("BOARD_PATH", ""), help="path to .kicad_pcb")
    ap.add_argument("--images-dir", default=os.environ.get("IMAGES_DIR", "images"))
    ap.add_argument("--prefix", default="3d", help="output prefix for 3D images: <prefix>_top.png / _bottom.png")
    ap.add_argument("--width", type=int, default=2200)
    ap.add_argument("--height", type=int, default=1400)
    ap.add_argument("--rotate", default="-24,-14,18", help="kicad-cli pcb render --rotate X,Y,Z")
    ap.add_argument("--zoom", default="0.86")
    ap.add_argument("--render-2d", action="store_true", help="also render 2D copper/silk/edge PNGs")
    ap.add_argument("--pcb-prefix", default="pcb", help="output prefix for 2D images: <prefix>_top.png / _bottom.png")
    ap.add_argument("--2d-scale", dest="scale_2d", type=float, default=14.0, help="SVG rasterization scale")
    ap.add_argument("--kicad-cli", default=os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or "kicad-cli")
    ap.add_argument("--extra-command", default=os.environ.get("EXTRA_COMMAND", ""))
    ap.add_argument("--extra-shell", action="store_true", help="run extra command with shell=True")
    args = ap.parse_args()

    board = Path(args.board).resolve()
    if not args.board or not board.is_file():
        sys.exit("Board not found: %r (pass --board <file.kicad_pcb>)" % args.board)
    out_dir = Path(args.images_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cli = args.kicad_cli

    env = os.environ.copy()
    env.update({
        "BOARD_PATH": str(board),
        "IMAGES_DIR": str(out_dir),
        "KICAD_CLI": cli,
    })

    # 3D top/bottom hero renders
    for side in ("top", "bottom"):
        run([
            cli, "pcb", "render",
            "--width", str(args.width), "--height", str(args.height),
            "--side", side, "--quality", "high", "--background", "opaque",
            "--floor", "--perspective", "--rotate", args.rotate, "--zoom", args.zoom,
            "-o", str(out_dir / f"{args.prefix}_{side}.png"), str(board),
        ], env=env)

    # Optional 2D renders (copper + silkscreen + board outline)
    if args.render_2d:
        try:
            import pymupdf
        except Exception as exc:
            sys.exit("PyMuPDF is required for --render-2d (pip install pymupdf): %s" % exc)
        layers = {
            "top": "F.Cu,F.Silkscreen,Edge.Cuts",
            "bottom": "B.Cu,B.Silkscreen,Edge.Cuts",
        }
        with tempfile.TemporaryDirectory(prefix="kicad-2d-") as td:
            for side in ("top", "bottom"):
                svg = Path(td) / f"pcb_{side}.svg"
                cmd = [
                    cli, "pcb", "export", "svg",
                    "--layers", layers[side], "--exclude-drawing-sheet", "--page-size-mode", "2",
                ]
                if side == "bottom":
                    cmd.append("--mirror")
                cmd += ["-o", str(svg), str(board)]
                run(cmd, env=env)
                doc = pymupdf.open(str(svg))
                pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(args.scale_2d, args.scale_2d))
                pix.save(str(out_dir / f"{args.pcb_prefix}_{side}.png"))

    # Optional repo-specific post-render step (e.g. carrier/demo images)
    extra = args.extra_command.strip()
    if extra:
        run(extra, env=env, shell=True)

    print("Rendered images into", out_dir)


if __name__ == "__main__":
    main()
