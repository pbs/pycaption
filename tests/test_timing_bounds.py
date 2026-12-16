"""Regression tests for numeric magnitudes rejected at read time (issue #476)."""

import pytest

from pycaption import DFXPReader, SRTReader, WebVTTReader
from pycaption.base import Caption
from pycaption.exceptions import CaptionReadTimingError


HUGE_HOURS = "999999999999"


class TestTimingRange:
    def test_srt_rejects_timestamp_past_timedelta_range(self):
        content = f"1\n{HUGE_HOURS}:59:59,999 --> {HUGE_HOURS}:59:59,999\nHello\n"
        with pytest.raises(CaptionReadTimingError):
            SRTReader().read(content)

    def test_dfxp_rejects_clock_time_past_timedelta_range(self):
        content = (
            "<tt><body><div>"
            f'<p begin="{HUGE_HOURS}:00:00.000" '
            f'end="{HUGE_HOURS}:00:01.000">Hi</p>'
            "</div></body></tt>"
        )
        with pytest.raises(CaptionReadTimingError):
            DFXPReader().read(content)

    def test_webvtt_rejects_timestamp_past_timedelta_range(self):
        content = f"WEBVTT\n\n00:00:00.000 --> {HUGE_HOURS}:00:01.000\nHi\n"
        with pytest.raises(CaptionReadTimingError):
            WebVTTReader().read(content)

    def test_large_timestamp_inside_timedelta_range_still_reads(self):
        content = "1\n100000:00:00,000 --> 100000:00:01,000\nHello\n"
        caption = SRTReader().read(content).get_captions("en-US")[0]
        assert caption.format_start() == "100000:00:00.000"

    def test_caption_accepts_timedelta_max(self):
        caption = Caption(0, 86399999999999999999, ["x"])
        assert caption.format_end() == "23999999999:59:59.999"

    def test_caption_rejects_timedelta_overflow(self):
        with pytest.raises(CaptionReadTimingError):
            Caption(86400000000000000000, 0, ["x"])
        with pytest.raises(CaptionReadTimingError):
            Caption(0, 86400000000000000000, ["x"])
