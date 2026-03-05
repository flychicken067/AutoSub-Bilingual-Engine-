from fatherlove_subtitles.models import SubtitleLine
from fatherlove_subtitles.srt import clean_en_text, sec_to_srt, write_srt


def test_sec_to_srt_rounding() -> None:
    assert sec_to_srt(0) == "00:00:00,000"
    assert sec_to_srt(61.234) == "00:01:01,234"
    assert sec_to_srt(3661.8) == "01:01:01,800"


def test_clean_en_text() -> None:
    assert clean_en_text("  hello   world  ! ") == "hello world!"


def test_write_srt(tmp_path) -> None:
    output = tmp_path / "out.srt"
    lines = [
        SubtitleLine(start=0.0, end=1.0, en="Hello", zh="你好"),
        SubtitleLine(start=1.0, end=2.0, en="World", zh="世界"),
    ]
    write_srt(lines, output, mode="bilingual")
    text = output.read_text(encoding="utf-8")
    assert "Hello\n你好" in text
    assert "World\n世界" in text
