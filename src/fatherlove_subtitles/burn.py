from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


def escape_subtitle_path(path: Path) -> str:
    value = str(path)
    value = value.replace("\\", "\\\\")
    value = value.replace(":", "\\:")
    value = value.replace(",", "\\,")
    value = value.replace("'", "\\'")
    return value


def decode_ok(ffmpeg_bin: str, file_path: Path) -> bool:
    cmd = [ffmpeg_bin, "-v", "error", "-i", str(file_path), "-f", "null", "-"]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return proc.returncode == 0 and not proc.stderr.strip()


def duration_seconds(ffmpeg_bin: str, file_path: Path) -> float:
    cmd = [ffmpeg_bin, "-hide_banner", "-i", str(file_path)]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    text = proc.stdout + "\n" + proc.stderr
    match = re.search(r"Duration:\s*(\d{2}):(\d{2}):(\d{2}\.\d+)", text)
    if not match:
        return -1.0
    hh, mm, ss = match.groups()
    return int(hh) * 3600 + int(mm) * 60 + float(ss)


def burn_one(
    ffmpeg_bin: str,
    source: Path,
    subtitle: Path,
    output: Path,
    font: str,
    font_size: int,
    crf: int,
    preset: str,
    duration_tolerance: float,
) -> None:
    escaped_sub = escape_subtitle_path(subtitle)
    style = (
        f"FontName={font},FontSize={font_size},OutlineColour=&H55000000,"
        "BorderStyle=3,Outline=1,Shadow=0,MarginV=28"
    )
    vf = f"subtitles='{escaped_sub}':force_style='{style}'"
    tmp_output = output.with_name(f"{output.stem}.__burntmp__.mp4")

    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        preset,
        "-crf",
        str(crf),
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(tmp_output),
    ]

    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {source.name}:\n{proc.stderr.strip()}")
    if not decode_ok(ffmpeg_bin, tmp_output):
        raise RuntimeError(f"Output decode check failed: {tmp_output.name}")

    src_duration = duration_seconds(ffmpeg_bin, source)
    out_duration = duration_seconds(ffmpeg_bin, tmp_output)
    if src_duration < 0 or out_duration < 0:
        raise RuntimeError(f"Could not read duration for {source.name} or {tmp_output.name}")

    delta = abs(src_duration - out_duration)
    if delta > duration_tolerance:
        raise RuntimeError(
            f"Duration mismatch for {source.name}: source={src_duration:.2f}, output={out_duration:.2f}, delta={delta:.2f}"
        )

    tmp_output.replace(output)


def run(args: argparse.Namespace) -> int:
    video_dir: Path = args.video_dir
    if not video_dir.exists():
        raise FileNotFoundError(f"Video dir does not exist: {video_dir}")

    videos = [
        p
        for p in sorted(video_dir.glob(args.pattern))
        if p.is_file() and ".burned" not in p.stem and p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"}
    ]
    if not videos:
        raise FileNotFoundError(f"No source videos matched: {video_dir / args.pattern}")

    done = 0
    skipped = 0
    for src in videos:
        base = src.with_suffix("")
        subtitle = base.with_suffix(".bilingual.srt")
        output = base.with_suffix(".burned.mp4")

        if not subtitle.exists():
            raise FileNotFoundError(f"Missing subtitle file: {subtitle}")

        if args.skip_existing and output.exists() and decode_ok(args.ffmpeg_bin, output):
            print(f"[SKIP] {output.name}")
            skipped += 1
            continue

        print(f"[RUN ] {src.name}")
        burn_one(
            ffmpeg_bin=args.ffmpeg_bin,
            source=src,
            subtitle=subtitle,
            output=output,
            font=args.font,
            font_size=args.font_size,
            crf=args.crf,
            preset=args.preset,
            duration_tolerance=args.duration_tolerance,
        )
        print(f"[DONE] {output.name}")
        done += 1

    print(f"[INFO] complete: done={done}, skipped={skipped}, total={len(videos)}")
    return 0
