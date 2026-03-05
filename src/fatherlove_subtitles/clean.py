from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .models import SubtitleLine
from .srt import write_srt


def parse_rows(json_path: Path) -> list[SubtitleLine]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    rows: list[SubtitleLine] = []
    for item in data:
        rows.append(
            SubtitleLine(
                start=float(item.get("start", 0.0)),
                end=float(item.get("end", 0.0)),
                en=str(item.get("en", "")).strip(),
                zh=str(item.get("zh", "")).strip(),
            )
        )
    return rows


def is_hallucination(text: str) -> bool:
    t = re.sub(r"\s+", " ", text.strip())
    if not t:
        return True

    digit_ratio = sum(ch.isdigit() for ch in t) / max(1, len(t))
    if len(t) > 60 and digit_ratio > 0.12:
        return True

    words = re.findall(r"[A-Za-z']+", t.lower())
    if not words:
        return False

    unique_ratio = len(set(words)) / len(words)

    phrase_repeat = re.search(r"(.{4,30}?)(?:,\s*\1){2,}", t, flags=re.IGNORECASE)
    if phrase_repeat:
        return True

    if len(words) >= 12:
        chunks = [" ".join(words[idx : idx + 4]) for idx in range(0, max(1, len(words) - 3))]
        if chunks:
            joined = " ".join(words)
            top = max(joined.count(chunk) for chunk in set(chunks))
            if top >= 3:
                return True

    if len(words) >= 35 and unique_ratio < 0.45:
        return True

    if re.fullmatch(r"(ooh|oh|ah|uh|la|na|hey|yeah|woo|woah|hmm)[\s,!.?]+.*", t.lower()) and unique_ratio < 0.5:
        return True

    return False


def dedupe_runs(rows: list[SubtitleLine]) -> list[SubtitleLine]:
    output: list[SubtitleLine] = []
    prev = None
    run_count = 0

    for row in rows:
        key = re.sub(r"\s+", " ", row.en.lower()).strip()
        if key == prev:
            run_count += 1
        else:
            prev = key
            run_count = 1
        if run_count > 3:
            continue
        output.append(row)
    return output


def clean_one(seg_json: Path) -> tuple[int, int]:
    rows = parse_rows(seg_json)
    before = len(rows)
    rows = [row for row in rows if not is_hallucination(row.en)]
    rows = dedupe_runs(rows)
    after = len(rows)

    base = seg_json.name.replace(".segments.json", "")
    en_srt = seg_json.with_name(f"{base}.en.srt")
    zh_srt = seg_json.with_name(f"{base}.zh.srt")
    bi_srt = seg_json.with_name(f"{base}.bilingual.srt")
    write_srt(rows, en_srt, mode="en")
    write_srt(rows, zh_srt, mode="zh")
    write_srt(rows, bi_srt, mode="bilingual")
    return before, after


def run(args: argparse.Namespace) -> int:
    video_dir: Path = args.video_dir
    segments = sorted(video_dir.glob("*.segments.json"))
    if not segments:
        raise FileNotFoundError(f"No segment files found in: {video_dir}")

    total_before = 0
    total_after = 0
    for seg_json in segments:
        before, after = clean_one(seg_json)
        total_before += before
        total_after += after
        print(f"[CLEAN] {seg_json.name}: {before} -> {after}")
    print(f"[DONE ] total: {total_before} -> {total_after}")
    return 0
