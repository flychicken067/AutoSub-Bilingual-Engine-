# Bug Report: Font Rendering Issue ("Zhi Gang" Case)

## Issue Description
In the Antigravity `subtitle_pipeline_final.py` version, some Chinese characters (like "能", "有", "无", "任") appear as square boxes (`[][]`) in the burned video.

## Visual Evidence
![Zhi Gang Font Bug Logo](https://img.icons8.com/color/48/000000/bug.png)
_The screenshot shows yellow subtitles with multiple missing glyphs replaced by boxes._

## Root Cause Analysis
1.  **FFmpeg `drawtext` Limitations**: The Antigravity version uses the `drawtext` filter directly. This filter is sensitive to the font file specified (`PingFang.ttc`) and doesn't always handle font-index mapping correctly for complex Chinese character sets when called via manual filtergraphs.
2.  **Unicode Mapping**: Some characters in the translation might belong to a Unicode block not fully covered or correctly indexed by the specific font file/style selected by FFmpeg's `drawtext` on this OS version.
3.  **Lack of Fallback**: Unlike dedicated subtitle renderers, `drawtext` lacks a robust "font fallback" mechanism if a character is missing from the primary font.

## Resolution in Codex Version
The Codex `father-love-subtitle-studio` resolves this by:
1.  **Using `libass`**: Instead of `drawtext`, it uses the `subtitles` filter which relies on `libass`. This is the industry standard for high-quality subtitle rendering.
2.  **Superior Font Support**: It defaults to `Hiragino Sans GB` (or `Microsoft YaHei` in older iterations), which has high compatibility with both simplified and traditional Chinese glyphs on macOS.
3.  **Rich Styling**: ASS subtitles support advanced layout, shadows, and outlines that prevent the "box" issue and provide a much more professional look.

## Recommendation
Transition all production work to the **Codex version** provided in this repository.
