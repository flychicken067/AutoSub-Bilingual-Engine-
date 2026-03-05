from __future__ import annotations

import argparse
from pathlib import Path

from . import __version__
from .burn import run as run_burn
from .clean import run as run_clean
from .generate import run as run_generate


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fatherlove-subtitles",
        description="Generate, clean, and burn EN/ZH bilingual subtitles for videos.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate", help="Generate EN/ZH and bilingual subtitle files.")
    generate.add_argument("--video-dir", required=True, type=Path)
    generate.add_argument("--pattern", default="*.mp4")
    generate.add_argument("--model", default="openai/whisper-base")
    generate.add_argument("--device", type=int, default=-1, help="-1 for CPU, 0+ for GPU index")
    generate.add_argument("--no-resume", action="store_true")

    clean = sub.add_parser("clean", help="Clean segment JSON files and rewrite SRT outputs.")
    clean.add_argument("--video-dir", required=True, type=Path)

    burn = sub.add_parser("burn", help="Hard-burn bilingual SRT subtitles into video files.")
    burn.add_argument("--video-dir", required=True, type=Path)
    burn.add_argument("--pattern", default="*.mp4")
    burn.add_argument("--ffmpeg-bin", default="ffmpeg")
    burn.add_argument("--font", default="Hiragino Sans GB")
    burn.add_argument("--font-size", type=int, default=22)
    burn.add_argument("--crf", type=int, default=19)
    burn.add_argument("--preset", default="fast")
    burn.add_argument("--duration-tolerance", type=float, default=1.5)
    burn.add_argument("--skip-existing", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "generate":
        return run_generate(args)
    if args.command == "clean":
        return run_clean(args)
    if args.command == "burn":
        return run_burn(args)

    raise ValueError(f"Unknown command: {args.command}")
