from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from .models import SubtitleLine


def sec_to_srt(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hh = ms // 3_600_000
    mm = (ms % 3_600_000) // 60_000
    ss = (ms % 60_000) // 1000
    ms = ms % 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def clean_en_text(text: str) -> str:
    text = normalize_spaces(text)
    text = text.replace(" ,", ",").replace(" .", ".").replace(" !", "!").replace(" ?", "?")
    return text


def clean_zh_text(text: str) -> str:
    text = clean_en_text(text)
    text = text.replace(",", "，").replace(".", "。").replace("!", "！").replace("?", "？")
    text = text.replace(" :", "：").replace(" ;", "；")
    return text


def write_srt(lines: Iterable[SubtitleLine], out_path: Path, mode: str) -> None:
    blocks: list[str] = []
    idx = 1
    for line in lines:
        if line.end <= line.start:
            continue

        if mode == "en":
            body = line.en
        elif mode == "zh":
            body = line.zh
        elif mode in {"bilingual", "bi"}:
            body = f"{line.en}\n{line.zh}"
        else:
            raise ValueError(f"Unsupported SRT mode: {mode}")

        body = body.strip()
        if not body:
            continue

        blocks.append(str(idx))
        blocks.append(f"{sec_to_srt(line.start)} --> {sec_to_srt(line.end)}")
        blocks.append(body)
        blocks.append("")
        idx += 1

    out_path.write_text("\n".join(blocks).strip() + "\n", encoding="utf-8")
