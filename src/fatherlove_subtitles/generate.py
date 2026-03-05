from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from deep_translator import GoogleTranslator
from transformers import pipeline

from .models import SubtitleLine
from .srt import clean_en_text, clean_zh_text, write_srt


def batch_translate_en_to_zh(texts: list[str], retries: int = 3, batch_char_limit: int = 2800) -> list[str]:
    if not texts:
        return []

    translator = GoogleTranslator(source="en", target="zh-CN")
    separator = "\n<<<SEP>>>\n"
    output: list[str] = [""] * len(texts)
    batch: list[tuple[int, str]] = []
    batch_len = 0

    def translate_with_retry(text: str) -> str:
        for _ in range(retries):
            try:
                return translator.translate(text)
            except Exception:
                time.sleep(1.0)
        return ""

    def flush() -> None:
        nonlocal batch, batch_len
        if not batch:
            return

        joined = separator.join(text for _, text in batch)
        translated = translate_with_retry(joined)
        if translated:
            parts = translated.split("<<<SEP>>>")
            if len(parts) == len(batch):
                for (idx, _), zh in zip(batch, parts):
                    output[idx] = clean_zh_text(zh)
            else:
                for idx, text in batch:
                    output[idx] = clean_zh_text(translate_with_retry(text))
        else:
            for idx, text in batch:
                output[idx] = clean_zh_text(translate_with_retry(text))

        batch = []
        batch_len = 0

    for idx, text in enumerate(texts):
        clean = clean_en_text(text)
        extra = len(clean) + (len(separator) if batch else 0)
        if batch and batch_len + extra > batch_char_limit:
            flush()
        batch.append((idx, clean))
        batch_len += extra
    flush()
    return output


def transcribe_to_english(video_path: Path, asr_pipe) -> list[SubtitleLine]:
    result = asr_pipe(
        str(video_path),
        return_timestamps=True,
        generate_kwargs={"task": "translate"},
    )
    chunks = result.get("chunks", []) or []
    lines: list[SubtitleLine] = []

    for chunk in chunks:
        timestamp = chunk.get("timestamp")
        if not timestamp or timestamp[0] is None or timestamp[1] is None:
            continue
        start = float(timestamp[0])
        end = float(timestamp[1])
        text = clean_en_text(chunk.get("text", ""))
        if not text:
            continue
        lines.append(SubtitleLine(start=start, end=end, en=text))
    return lines


def process_video(video: Path, asr_pipe, resume: bool = True) -> None:
    en_srt = video.with_suffix(".en.srt")
    zh_srt = video.with_suffix(".zh.srt")
    bi_srt = video.with_suffix(".bilingual.srt")
    seg_json = video.with_suffix(".segments.json")

    if resume and en_srt.exists() and zh_srt.exists() and bi_srt.exists() and seg_json.exists():
        print(f"[SKIP] {video.name}")
        return

    print(f"[ASR ] {video.name}")
    lines = transcribe_to_english(video, asr_pipe)
    if not lines:
        raise RuntimeError(f"No subtitle segments generated for {video.name}")

    print(f"[TRAN] {video.name} ({len(lines)} lines)")
    zh_lines = batch_translate_en_to_zh([line.en for line in lines])
    for idx, zh in enumerate(zh_lines):
        lines[idx].zh = zh

    seg_json.write_text(
        json.dumps(
            [{"start": line.start, "end": line.end, "en": line.en, "zh": line.zh} for line in lines],
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    write_srt(lines, en_srt, mode="en")
    write_srt(lines, zh_srt, mode="zh")
    write_srt(lines, bi_srt, mode="bilingual")
    print(f"[DONE] {video.name}")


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

    print(f"[INFO] loading ASR model: {args.model}")
    asr_pipe = pipeline("automatic-speech-recognition", model=args.model, device=args.device)

    for video in videos:
        process_video(video, asr_pipe, resume=not args.no_resume)

    print("[INFO] all done")
    return 0
