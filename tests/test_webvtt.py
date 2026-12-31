import warnings

import pytest

from pycaption import (
    CaptionReadError,
    CaptionReadNoCaptions,
    CaptionReadSyntaxError,
    CaptionReadWarning,
    DFXPReader,
    DFXPWriter,
    SAMIReader,
    SAMIWriter,
    WebVTTReader,
    WebVTTWriter,
)
from pycaption.base import CaptionNode
from pycaption.geometry import (
    Alignment,
    HorizontalAlignmentEnum,
    Layout,
    LineAlignmentEnum,
    Point,
    Size,
    Stretch,
    UnitEnum,
    WritingDirectionEnum,
)
from pycaption.webvtt.constants import LINE_HEIGHT_VH
from tests.mixins import ReaderTestingMixIn


def _box(layout):
    """(left edge, width or None) of a horizontal cue box, in percent."""
    width = layout.extent.horizontal.value if layout.extent else None
    return round(layout.origin.x.value, 2), width


class TestWebVTTReader(ReaderTestingMixIn):
    def setup_method(self):
        self.reader = WebVTTReader()

    def test_positive_answer_for_detection(self, sample_webvtt):
        super().assert_positive_answer_for_detection(sample_webvtt)

    def test_negative_answer_for_detection_dfxp(self, sample_dfxp):
        super().assert_negative_answer_for_detection(sample_dfxp)

    def test_negative_answer_for_detection_microdvd(self, sample_microdvd):
        super().assert_negative_answer_for_detection(sample_microdvd)

    def test_negative_answer_for_detection_sami(self, sample_sami):
        super().assert_negative_answer_for_detection(sample_sami)

    def test_negative_answer_for_detection_scc_pop_on(self, sample_scc_pop_on):
        super().assert_negative_answer_for_detection(sample_scc_pop_on)

    def test_negative_answer_for_detection_srt(self, sample_srt):
        super().assert_negative_answer_for_detection(sample_srt)

    def test_caption_length(self, sample_webvtt_2):
        captions = self.reader.read(sample_webvtt_2)

        assert len(captions.get_captions("en-US")) == 7

    def test_read_supports_multiple_languages(self, sample_webvtt):
        captions = self.reader.read(sample_webvtt, lang="es")

        assert captions.get_captions("es") is not None

    def test_proper_timestamps(self, sample_webvtt):
        captions = self.reader.read(sample_webvtt)
        cue = captions.get_captions("en-US")[2]

        assert cue.start == 17000000
        assert cue.end == 18752000

    def test_forward_time_shift(self, sample_webvtt):
        captions = WebVTTReader(time_shift_milliseconds=15).read(sample_webvtt)
        cue = captions.get_captions("en-US")[2]

        assert cue.start == 17015000
        assert cue.end == 18767000

    def test_backward_time_shift(self, sample_webvtt):
        captions = WebVTTReader(time_shift_milliseconds=-15).read(sample_webvtt)
        cue = captions.get_captions("en-US")[2]

        assert cue.start == 16985000
        assert cue.end == 18737000

    def test_negative_shift_clamps_cue_crossing_zero(
        self, sample_webvtt_negative_shift
    ):
        captions = WebVTTReader(time_shift_milliseconds=-1000).read(
            sample_webvtt_negative_shift
        )
        cue = captions.get_captions("en-US")[0]

        assert cue.get_text() == "Straddles zero"
        assert cue.start == 0
        assert cue.end == 500000

    def test_negative_shift_keeps_cue_starting_exactly_at_zero(
        self, sample_webvtt_negative_shift
    ):
        captions = WebVTTReader(time_shift_milliseconds=-1000).read(
            sample_webvtt_negative_shift
        )
        cue = captions.get_captions("en-US")[1]

        assert cue.get_text() == "Fully before zero"
        assert cue.start == 0
        assert cue.end == 800000

    def test_negative_shift_drops_cues_ending_at_or_before_zero(
        self, sample_webvtt_negative_shift
    ):
        # -1500: "Straddles zero" ends exactly at 0, "Fully before zero"
        # crosses 0. -2000: both end before 0.
        captions = WebVTTReader(time_shift_milliseconds=-1500).read(
            sample_webvtt_negative_shift
        )
        assert [c.get_text() for c in captions.get_captions("en-US")] == [
            "Fully before zero",
            "After zero",
        ]

        captions = WebVTTReader(time_shift_milliseconds=-2000).read(
            sample_webvtt_negative_shift
        )
        cues = captions.get_captions("en-US")

        assert [c.get_text() for c in cues] == ["After zero"]
        assert cues[0].start == 1000000
        assert cues[0].end == 3000000

    def test_negative_shift_leaves_cue_after_zero_unchanged(
        self, sample_webvtt_negative_shift
    ):
        captions = WebVTTReader(time_shift_milliseconds=-1000).read(
            sample_webvtt_negative_shift
        )
        cue = captions.get_captions("en-US")[2]

        assert cue.start == 2000000
        assert cue.end == 4000000

    def test_negative_shift_drops_last_cue_without_trailing_blank_line(self):
        captions = WebVTTReader(time_shift_milliseconds=-3500).read(
            "WEBVTT\n\n00:00:03.000 --> 00:00:04.000\nKept\n\n"
            "00:00:03.000 --> 00:00:03.500\nDropped"
        )

        assert [c.get_text() for c in captions.get_captions("en-US")] == ["Kept"]

    def test_negative_shift_dropping_every_cue_raises_no_captions(
        self, sample_webvtt_negative_shift
    ):
        with pytest.raises(CaptionReadNoCaptions):
            WebVTTReader(time_shift_milliseconds=-5000).read(
                sample_webvtt_negative_shift
            )

    def test_negative_shift_clamping_passes_strict_timing_validation(
        self, sample_webvtt_negative_shift
    ):
        captions = WebVTTReader(
            ignore_timing_errors=False, time_shift_milliseconds=-1000
        ).read(sample_webvtt_negative_shift)

        assert [c.start for c in captions.get_captions("en-US")] == [
            0,
            0,
            2000000,
        ]

    def test_negative_shift_still_rejects_inverted_dropped_cue(self):
        with pytest.raises(CaptionReadError):
            WebVTTReader(
                ignore_timing_errors=False, time_shift_milliseconds=-5000
            ).read("WEBVTT\n\n00:00:02.000 --> 00:00:01.000\nInverted\n")

    def test_negative_float_shift_clamps(self, sample_webvtt_negative_shift):
        captions = WebVTTReader(time_shift_milliseconds=-1000.5).read(
            sample_webvtt_negative_shift
        )
        cues = captions.get_captions("en-US")

        assert cues[0].start == 0
        assert cues[0].end == 499500
        assert cues[1].start == 0

    def test_zero_shift_keeps_cue_at_zero(self):
        captions = WebVTTReader(time_shift_milliseconds=0).read(
            "WEBVTT\n\n00:00:00.000 --> 00:00:00.000\nZero length\n"
        )

        assert len(captions.get_captions("en-US")) == 1

    def test_webvtt_cue_components_parsed_from_text(self):
        nodes = self.reader._parse_cue_text(
            "<c vIntro><b>Wikipedia</b> is a great adventure. <i>It may have "
            "its shortcomings</i>, but it is<u> the largest</u> collective "
            "knowledge construction endevour</c> <ruby>base text <rt>"
            "annotation</rt></ruby> <v Audry><b>Yes</b>, indeed!"
        )
        from pycaption.base import CaptionNode

        text = "".join(n.content for n in nodes if n.type_ == CaptionNode.TEXT)
        expected = (
            "Wikipedia is a great adventure. It may have "
            "its shortcomings, but it is the largest collective "
            "knowledge construction endevour base text annotation"
            " Audry: Yes, indeed!"
        )
        assert text == expected

    def test_empty_file(self, sample_webvtt_empty):
        with pytest.raises(CaptionReadNoCaptions):
            WebVTTReader().read(sample_webvtt_empty)

    def test_not_ignoring_timing_errors(self):
        # todo: same assert w/ different arguments -> this can be parametrized;
        with pytest.raises(CaptionReadError):
            WebVTTReader(ignore_timing_errors=False).read(
                "WEBVTT\n\n00:00:20.000 --> 00:00:10.000\nfoo bar baz"
            )

        with pytest.raises(CaptionReadError):
            WebVTTReader(ignore_timing_errors=False).read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:10.000\n"
                "Start time is greater than end time.\n"
            )

        with pytest.raises(CaptionReadError):
            WebVTTReader(ignore_timing_errors=False).read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:30.000\n"
                "Start times should be consecutive.\n"
                "\n"
                "00:00:10.000 --> 00:00:20.000\n"
                "This cue starts before the previous one.\n"
            )

    @pytest.mark.parametrize(
        "bad_time",
        [
            "00:01.2345",
            "00:01.234oops",
            "00:60.000",
            "60:00.000",
            "01:60:00.000",
            "01:00:60.000",
            "1:00:00.000",
        ],
    )
    def test_malformed_timestamp_is_not_truncated_or_normalized(self, bad_time):
        for start, end in [("00:00.000", bad_time), (bad_time, "99:00:00.000")]:
            with pytest.raises(CaptionReadSyntaxError):
                WebVTTReader().read(f"WEBVTT\n\n{start} --> {end}\ntext\n")

    def test_timestamp_boundaries_with_cue_settings(self):
        captions = WebVTTReader().read(
            "WEBVTT\n\n59:59.999 --> 100:00:00.001 align:start\ntext\n"
        )
        cue = captions.get_captions("en-US")[0]
        assert cue.start == 3_599_999_000
        assert cue.end == 360_000_001_000

    def test_ignoring_timing_errors(self):
        # Even if timing errors are ignored, this has to raise an exception
        with pytest.raises(CaptionReadSyntaxError):
            WebVTTReader().read(
                "WEBVTT\n\nNOTE invalid cue stamp\n\n00:00:20.000 --> \nfoo bar baz\n"
            )

        # And this too
        with pytest.raises(CaptionReadSyntaxError):
            WebVTTReader().read(
                "WEBVTT\n\n"
                "00:00:20,000 --> 00:00:22,000\n"
                "Note the comma instead of point.\n"
            )

        # todo: at this point it can be split into 2 separate tests
        try:
            WebVTTReader().read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:10.000\n"
                "Start time is greater than end time.\n"
            )
        except CaptionReadError:
            pytest.fail("Shouldn't raise CaptionReadError")

        try:
            WebVTTReader().read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:30.000\n"
                "Start times should be consecutive.\n"
                "\n"
                "00:00:10.000 --> 00:00:20.000\n"
                "This cue starts before the previous one.\n"
            )
        except CaptionReadError:
            pytest.fail("Shouldn't raise CaptionReadError")

    def test_invalid_files(self):
        with pytest.raises(CaptionReadError):
            WebVTTReader(ignore_timing_errors=False).read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:10.000\n"
                "Start time is greater than end time."
            )

        with pytest.raises(CaptionReadError):
            WebVTTReader(ignore_timing_errors=False).read(
                "WEBVTT\n\n"
                "00:00:20.000 --> 00:00:30.000\n"
                "Start times should be consecutive.\n"
                "\n"
                "00:00:10.000 --> 00:00:20.000\n"
                "This cue starts before the previous one.\n"
            )

    def test_zero_start(self, sample_webvtt_last_cue_zero_start):
        captions = self.reader.read(sample_webvtt_last_cue_zero_start)
        cue = captions.get_captions("en-US")[0]

        assert cue.start == 0

    def test_webvtt_empty_cue(self, sample_webvtt_empty_cue):
        assert 1 == len(self.reader.read(sample_webvtt_empty_cue).get_captions("en-US"))

    @pytest.mark.parametrize("ignore_timing_errors", [True, False])
    @pytest.mark.parametrize(
        "fixture_name",
        [
            "sample_webvtt_empty_cue_then_id",
            "sample_webvtt_empty_cue_then_note",
            "sample_webvtt_empty_cue_then_style",
            "sample_webvtt_empty_cue_then_region",
            "sample_webvtt_empty_cue_multiple_blanks",
        ],
    )
    def test_blank_line_closes_empty_cue(
        self, request, fixture_name, ignore_timing_errors
    ):
        captions = WebVTTReader(ignore_timing_errors=ignore_timing_errors).read(
            request.getfixturevalue(fixture_name)
        )

        assert [
            (c.start, c.end, c.get_text()) for c in captions.get_captions("en-US")
        ] == [(4000000, 5000000, "C")]

    def test_empty_last_cue_is_dropped(self, sample_webvtt_empty_last_cue):
        captions = self.reader.read(sample_webvtt_empty_last_cue)

        assert [
            (c.start, c.end, c.get_text()) for c in captions.get_captions("en-US")
        ] == [(0, 2000000, "A")]

    @pytest.mark.parametrize("ignore_timing_errors", [True, False])
    def test_empty_cue_id_counts_for_duplicate_warning(
        self, sample_webvtt_empty_cue_then_duplicate_id, ignore_timing_errors
    ):
        reader = WebVTTReader(ignore_timing_errors=ignore_timing_errors)
        with pytest.warns(CaptionReadWarning, match="Duplicate cue identifier 'cue-1'"):
            captions = reader.read(sample_webvtt_empty_cue_then_duplicate_id)

        assert [c.get_text() for c in captions.get_captions("en-US")] == ["C"]

    def test_dropped_empty_cue_before_zero_is_closed(self):
        captions = WebVTTReader(time_shift_milliseconds=-2000).read(
            "WEBVTT\n\n00:00.000 --> 00:01.000\n\ncue-2\n00:03.000 --> 00:04.000\nC\n"
        )

        assert [
            (c.start, c.end, c.get_text()) for c in captions.get_captions("en-US")
        ] == [(1000000, 2000000, "C")]

    @pytest.mark.parametrize("ignore_timing_errors", [True, False])
    def test_orphan_text_after_empty_cue_is_ignored(
        self, sample_webvtt_empty_cue_then_orphan_text, ignore_timing_errors
    ):
        captions = WebVTTReader(ignore_timing_errors=ignore_timing_errors).read(
            sample_webvtt_empty_cue_then_orphan_text
        )

        assert [
            (c.start, c.end, c.get_text()) for c in captions.get_captions("en-US")
        ] == [(4000000, 5000000, "C")]

    @pytest.mark.parametrize("ignore_timing_errors", [True, False])
    def test_only_orphan_text_after_empty_cue_raises_no_captions(
        self, sample_webvtt_empty_cue_only_orphan_text, ignore_timing_errors
    ):
        reader = WebVTTReader(ignore_timing_errors=ignore_timing_errors)
        with pytest.raises(CaptionReadNoCaptions):
            reader.read(sample_webvtt_empty_cue_only_orphan_text)


class TestWebVTTWriter:
    def setup_method(self):
        self.writer = WebVTTWriter()

    def test_timestamps_over_24_hours_survive_round_trip(self):
        """The reader accepts any number of hours, so a read-write round
        trip must not wrap timestamps of recordings longer than a day
        modulo 24 hours (#458)."""
        vtt = "WEBVTT\n\n25:00:03.500 --> 26:00:04.500\nhello\n"
        caption_set = WebVTTReader().read(vtt)
        assert "25:00:03.500 --> 26:00:04.500" in WebVTTWriter().write(caption_set)

    def test_double_br(self, sample_webvtt_double_br, sample_sami_double_br):
        caption_set = SAMIReader().read(sample_sami_double_br)
        results = WebVTTWriter().write(caption_set)

        assert sample_webvtt_double_br == results

    def test_break_node_positioning_is_ignored(
        self, webvtt_from_dfxp_with_conflicting_align, dfxp_style_region_align_conflict
    ):
        caption_set = DFXPReader().read(dfxp_style_region_align_conflict)
        results = WebVTTWriter().write(caption_set)

        assert webvtt_from_dfxp_with_conflicting_align == results

    def test_lang_option(
        self,
        sample_webvtt_multi_lang_en,
        sample_webvtt_multi_lang_de,
        sample_sami_with_multi_lang,
    ):
        caption_set = SAMIReader().read(sample_sami_with_multi_lang)
        results = WebVTTWriter().write(caption_set, "de-DE")

        assert sample_webvtt_multi_lang_de == results
        results = WebVTTWriter().write(caption_set, "en-US")
        assert sample_webvtt_multi_lang_en == results

    def test_anchored_position_is_written_at_its_anchor_without_fit_to_screen(self):
        # A layout with no raw cue settings left, still anchored at its center
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:02.000 align:center position:50% size:40%\nHi\n"
        )
        caption_set = WebVTTReader().read(vtt)
        caption_set.get_captions("en-US")[0].layout_info.webvtt_positioning = None

        results = WebVTTWriter(fit_to_screen=False).write(caption_set)

        assert "align:center position:50% line:93.33% size:40%" in results

    @pytest.mark.parametrize(
        "source_default, expected",
        [
            # WebVTT's own default, for a source without align
            (HorizontalAlignmentEnum.CENTER, "align:center position:50%"),
            # Each source format's default text alignment
            (HorizontalAlignmentEnum.LEFT, "align:left position:30%"),
            (HorizontalAlignmentEnum.START, "align:start position:30%,line-left"),
            # A caption set that declares no default gets WebVTT's
            (None, "align:center position:50%"),
        ],
    )
    def test_layout_without_alignment_takes_the_source_default(
        self, source_default, expected
    ):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000 position:50% size:40%\nHi\n"
        caption_set = WebVTTReader().read(vtt)
        caption_set.get_captions("en-US")[0].layout_info.webvtt_positioning = None
        caption_set.visual_alignment_default = source_default

        results = WebVTTWriter().write(caption_set)

        assert f"00:00:01.000 --> 00:00:02.000 {expected} " in results

    @pytest.mark.parametrize(
        "align, expected",
        [
            # The box reaches the screen edge, which an anchor elsewhere than
            # its left edge only keeps with the width stated
            (
                HorizontalAlignmentEnum.CENTER,
                "align:center position:55% line:80% size:90%",
            ),
            (
                HorizontalAlignmentEnum.RIGHT,
                "align:right position:100% line:80% size:90%",
            ),
            (
                HorizontalAlignmentEnum.END,
                "align:end position:100%,line-right line:80% size:90%",
            ),
        ],
    )
    def test_box_without_size_keeps_reaching_the_screen_edge(self, align, expected):
        layout = Layout(alignment=Alignment(horizontal=align))
        position, line = Size(10, UnitEnum.PERCENT), Size(80, UnitEnum.PERCENT)

        settings = WebVTTWriter._format_cue_settings(
            layout, position, line, None, "center"
        )

        assert settings == f" {expected}"

    @pytest.mark.parametrize(
        "align, expected",
        [
            # Cut at the screen edge, as main's position:92%,line-left was,
            # so the position stays a valid percentage
            (HorizontalAlignmentEnum.LEFT, "align:left position:92% size:20%"),
            (HorizontalAlignmentEnum.CENTER, "align:center position:96% size:8%"),
            (HorizontalAlignmentEnum.RIGHT, "align:right position:100% size:8%"),
            (
                HorizontalAlignmentEnum.END,
                "align:end position:100%,line-right size:8%",
            ),
        ],
    )
    def test_box_past_the_screen_edge_is_cut_at_it(self, align, expected):
        layout = Layout(alignment=Alignment(horizontal=align))
        position, size = Size(92, UnitEnum.PERCENT), Size(20, UnitEnum.PERCENT)

        settings = WebVTTWriter._format_cue_settings(
            layout, position, None, size, "center"
        )

        assert settings == f" {expected}"

    @pytest.mark.parametrize("direction", ["rl", "lr"])
    def test_vertical_cue_is_written_with_its_axes(self, direction):
        # Position and size run down the screen, the line across it
        vtt = (
            "WEBVTT\n\n00:00:01.000 --> 00:00:02.000 "
            f"vertical:{direction} position:50% line:20% size:40%\nHi\n"
        )
        caption_set = WebVTTReader().read(vtt)
        caption_set.get_captions("en-US")[0].layout_info.webvtt_positioning = None

        results = WebVTTWriter(fit_to_screen=False).write(caption_set)

        assert (
            f"vertical:{direction} align:center position:50% line:20% size:40%"
        ) in results


class TestWebVTTRegionParsing:
    def setup_method(self):
        self.reader = WebVTTReader()

    def test_region_block_parsed_into_layout(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:subtitle_area\n"
            "width:50%\n"
            "lines:3\n"
            "regionanchor:0%,100%\n"
            "viewportanchor:10%,90%\n"
            "scroll:up\n\n"
            "00:00:01.000 --> 00:00:03.000 region:subtitle_area\n"
            "Hello world\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info is not None
        assert cue.layout_info.origin is not None
        assert cue.layout_info.extent is not None

    def test_region_origin_calculation(self):
        """origin_x = viewportanchor_x - (regionanchor_x / 100 * width)
        origin_y = viewportanchor_y - (regionanchor_y / 100 * height)
        height = lines * 5.33
        """
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:box\n"
            "width:50%\n"
            "lines:3\n"
            "regionanchor:0%,100%\n"
            "viewportanchor:10%,90%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:box\n"
            "Test\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info
        # origin_x = 10 - (0/100 * 50) = 10.0
        assert layout.origin.x.value == pytest.approx(10.0)
        # height = 3 * 5.33 = 15.99
        # origin_y = 90 - (100/100 * 15.99) = 74.01
        assert layout.origin.y.value == pytest.approx(74.01)
        # extent = width=50%, height=15.99%
        assert layout.extent.horizontal.value == pytest.approx(50.0)
        assert layout.extent.vertical.value == pytest.approx(15.99)

    def test_region_defaults(self):
        """width=100%, lines=3, regionanchor=0%,100%, viewportanchor=0%,100%"""
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:minimal\n\n"
            "00:00:01.000 --> 00:00:03.000 region:minimal\n"
            "Test\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info
        # width=100, lines=3, height=15.99
        # regionanchor=0,100 viewportanchor=0,100
        # origin_x = 0 - (0/100 * 100) = 0
        # origin_y = 100 - (100/100 * 15.99) = 84.01
        assert layout.origin.x.value == pytest.approx(0.0)
        assert layout.origin.y.value == pytest.approx(84.01)
        assert layout.extent.horizontal.value == pytest.approx(100.0)
        assert layout.extent.vertical.value == pytest.approx(15.99)

    def test_region_webvtt_positioning_passthrough(self):
        """VTT->VTT round-trip: cue settings string preserved."""
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:r1\n"
            "width:50%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:r1\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info.webvtt_positioning == "region:r1"

    def test_invalid_region_reference_ignored(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 region:nonexistent\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        # Falls back to raw positioning passthrough
        assert cue.layout_info.webvtt_positioning == "region:nonexistent"
        assert cue.layout_info.origin is None

    def test_duplicate_region_id_first_wins(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:dup\n"
            "width:40%\n\n"
            "REGION\n"
            "id:dup\n"
            "width:80%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:dup\n"
            "Test\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info.extent.horizontal.value == pytest.approx(40.0)

    def test_multiple_regions(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:top\n"
            "width:100%\n"
            "lines:2\n"
            "viewportanchor:0%,10%\n"
            "regionanchor:0%,0%\n\n"
            "REGION\n"
            "id:bottom\n"
            "width:100%\n"
            "lines:2\n"
            "viewportanchor:0%,90%\n"
            "regionanchor:0%,0%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:top\n"
            "Top caption\n\n"
            "00:00:01.000 --> 00:00:03.000 region:bottom\n"
            "Bottom caption\n"
        )
        captions = self.reader.read(vtt)
        cues = captions.get_captions("en-US")
        # top: origin_y = 10 - (0/100 * 10.66) = 10.0
        assert cues[0].layout_info.origin.y.value == pytest.approx(10.0)
        # bottom: origin_y = 90 - (0/100 * 10.66) = 90.0
        assert cues[1].layout_info.origin.y.value == pytest.approx(90.0)

    def test_region_without_id_ignored(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "width:50%\n"
            "lines:3\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "No region reference\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info is None

    def test_duplicate_setting_in_region_first_wins(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:r1\n"
            "width:40%\n"
            "width:80%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:r1\n"
            "Test\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info.extent.horizontal.value == pytest.approx(40.0)

    # Region r1 is 40% wide from x=10%, 3 lines tall ending at y=90%
    REGION_R1 = (
        "WEBVTT\n\nREGION\nid:r1\nwidth:40%\nlines:3\n"
        "regionanchor:0%,100%\nviewportanchor:10%,90%\n\n"
    )

    def _region_cue_layout(self, settings):
        vtt = self.REGION_R1 + f"00:00:01.000 --> 00:00:03.000 {settings}\nHi\n"
        return self.reader.read(vtt).get_captions("en-US")[0].layout_info

    @pytest.mark.parametrize(
        "settings, left, width",
        [
            # The default anchors put the box on the region
            ("region:r1", 10, 40),
            ("region:r1 align:left", 10, 40),
            ("region:r1 align:right", 10, 40),
            ("region:r1 position:50%", 10, 40),
            # offset = 30 * 40 / 100 - 40 / 2 = -8, i.e. -8% of the region
            # width: the box starts 3.2% before the region, which hides it
            ("region:r1 position:30%", 10, 36.8),
            # offset = 30 * 40 / 100 = 12, so the box starts 4.8% in
            ("region:r1 position:30%,line-left", 14.8, 35.2),
            # size:100% keeps the cue in the region
            ("region:r1 position:30%,line-left size:100%", 14.8, 35.2),
        ],
    )
    def test_cue_in_a_region_is_placed_in_it(self, settings, left, width):
        layout = self._region_cue_layout(settings)
        region_top = 90 - 3 * LINE_HEIGHT_VH

        assert layout.origin.x.value == pytest.approx(left)
        assert layout.origin.y.value == pytest.approx(region_top)
        assert layout.extent.horizontal.value == pytest.approx(width)
        assert layout.extent.vertical.value == pytest.approx(3 * LINE_HEIGHT_VH)
        assert layout.position_alignment is None

    @pytest.mark.parametrize(
        "settings, without_region",
        [
            ("region:r1 line:80%", "line:80%"),
            ("region:r1 size:40%", "size:40%"),
            ("region:r1 vertical:rl", "vertical:rl"),
            ("region:r1 position:30% line:80%", "position:30% line:80%"),
            # There are no vertical regions, whichever comes first
            ("vertical:rl region:r1", "vertical:rl"),
        ],
    )
    def test_cue_with_line_size_or_vertical_drops_out_of_its_region(
        self, settings, without_region
    ):
        layout = self._region_cue_layout(settings)
        expected = self._region_cue_layout(without_region)
        layout.webvtt_positioning = expected.webvtt_positioning = None

        assert layout == expected

    @pytest.mark.parametrize("settings", ["region:r1 region:nope", "region:nope"])
    def test_cue_naming_an_unknown_region_last_is_in_none(self, settings):
        # The last region named counts, and an unknown id names none
        layout = self._region_cue_layout(settings)

        assert layout.origin is None
        assert layout.extent is None

    @pytest.mark.parametrize(
        "settings",
        [
            # WebVTT reads the settings in order: a line or size set before
            # the region is named doesn't take the cue out of it
            "line:80% region:r1",
            "size:40% region:r1",
            "region:nope region:r1",
        ],
    )
    def test_cue_naming_its_region_last_stays_in_it(self, settings):
        layout = self._region_cue_layout(settings)
        layout.webvtt_positioning = None
        expected = self._region_cue_layout("region:r1")
        expected.webvtt_positioning = None

        assert layout == expected

    @pytest.mark.parametrize("viewport_y", ["90%", "100%"])
    @pytest.mark.parametrize("settings", ["region:r1", "line:80% region:r1"])
    def test_multiline_cue_in_a_region_keeps_the_region_box(self, settings, viewport_y):
        # The region places the cue: it is neither lifted like a cue on the
        # auto line nor checked for overflow like one placed by its line
        region = self.REGION_R1.replace(
            "viewportanchor:10%,90%", f"viewportanchor:10%,{viewport_y}"
        )
        cue = f"00:00:01.000 --> 00:00:03.000 {settings}\n"

        def layout_of(text):
            vtt = region + cue + text + "\n"
            return self.reader.read(vtt).get_captions("en-US")[0].layout_info

        expected = layout_of("one")
        with warnings.catch_warnings():
            warnings.simplefilter("error", CaptionReadWarning)
            layout = layout_of("one\ntwo\nthree")

        assert layout.origin == expected.origin
        assert layout.extent == expected.extent

    def test_cue_without_region_unaffected(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:r1\n"
            "width:50%\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "No region\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        assert cue.layout_info is None


class TestWebVTTInlineMarkupParsing:
    def setup_method(self):
        self.reader = WebVTTReader()

    def test_italic_tags_produce_style_nodes(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("Hello <i>world</i>")
        assert len(nodes) == 4
        assert nodes[0].type_ == CaptionNode.TEXT
        assert nodes[0].content == "Hello "
        assert nodes[1].type_ == CaptionNode.STYLE
        assert nodes[1].start is True
        assert nodes[1].content == {"italics": True}
        assert nodes[2].type_ == CaptionNode.TEXT
        assert nodes[2].content == "world"
        assert nodes[3].type_ == CaptionNode.STYLE
        assert nodes[3].start is False
        assert nodes[3].content == {"italics": True}

    def test_bold_tags(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<b>bold text</b>")
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"bold": True}
        assert nodes[0].start is True
        assert nodes[1].type_ == CaptionNode.TEXT
        assert nodes[1].content == "bold text"
        assert nodes[2].type_ == CaptionNode.STYLE
        assert nodes[2].content == {"bold": True}
        assert nodes[2].start is False

    def test_underline_tags(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<u>underlined</u>")
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"underline": True}
        assert nodes[0].start is True

    def test_nested_tags(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<b><i>nested</i></b>")
        assert len(nodes) == 5
        assert nodes[0].content == {"bold": True}
        assert nodes[0].start is True
        assert nodes[1].content == {"italics": True}
        assert nodes[1].start is True
        assert nodes[2].type_ == CaptionNode.TEXT
        assert nodes[2].content == "nested"
        assert nodes[3].content == {"italics": True}
        assert nodes[3].start is False
        assert nodes[4].content == {"bold": True}
        assert nodes[4].start is False

    def test_class_tag(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<c.yellow>text</c>")
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"classes": ["yellow"]}
        assert nodes[0].start is True
        assert nodes[2].type_ == CaptionNode.STYLE
        assert nodes[2].content == {"classes": []}
        assert nodes[2].start is False

    def test_class_tag_multiple_classes(self):
        nodes = self.reader._parse_cue_text("<c.yellow.bg_blue>text</c>")
        assert nodes[0].content == {"classes": ["yellow", "bg_blue"]}

    def test_lang_tag(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<lang en>English</lang>")
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"lang": "en"}
        assert nodes[0].start is True
        assert nodes[2].content == {"lang": ""}
        assert nodes[2].start is False

    def test_ruby_and_rt_tags(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<ruby>base<rt>annotation</rt></ruby>")
        assert nodes[0].content == {"ruby": True}
        assert nodes[0].start is True
        assert nodes[1].type_ == CaptionNode.TEXT
        assert nodes[1].content == "base"
        assert nodes[2].content == {"ruby_text": True}
        assert nodes[2].start is True
        assert nodes[3].type_ == CaptionNode.TEXT
        assert nodes[3].content == "annotation"
        assert nodes[4].content == {"ruby_text": True}
        assert nodes[4].start is False
        assert nodes[5].content == {"ruby": True}
        assert nodes[5].start is False

    def test_timestamp_tag(self):
        from pycaption.webvtt import microseconds

        nodes = self.reader._parse_cue_text("text <00:01:23.456> more")
        ts_nodes = [n for n in nodes if n.type_ == 2 and "timestamp" in n.content]
        assert len(ts_nodes) == 1
        assert ts_nodes[0].content["timestamp"] == microseconds(0, 1, 23, 456)
        assert ts_nodes[0].start is True

    def test_timestamp_tag_without_hours(self):
        from pycaption.webvtt import microseconds

        nodes = self.reader._parse_cue_text("text <01:23.456> more")
        ts_nodes = [n for n in nodes if n.type_ == 2 and "timestamp" in n.content]
        assert len(ts_nodes) == 1
        assert ts_nodes[0].content["timestamp"] == microseconds(0, 1, 23, 456)

    @pytest.mark.parametrize("tag", ["<01:23.4567>", "<01:23.456abc>", "<01:60.000>"])
    def test_malformed_timestamp_tag_stays_literal(self, tag):
        nodes = self.reader._parse_cue_text(tag)
        assert len(nodes) == 1
        assert nodes[0].type_ == CaptionNode.TEXT
        assert nodes[0].content == tag

    def test_entity_decoding_in_text(self):
        nodes = self.reader._parse_cue_text("A &amp; B &lt;C&gt;")
        assert len(nodes) == 1
        assert nodes[0].content == "A & B <C>"

    def test_plain_text_no_tags(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("No tags here")
        assert len(nodes) == 1
        assert nodes[0].type_ == CaptionNode.TEXT
        assert nodes[0].content == "No tags here"

    def test_unrecognized_angle_brackets_preserved(self):
        nodes = self.reader._parse_cue_text("<LAUGHING & WHOOPS!>")
        assert len(nodes) == 1
        assert nodes[0].content == "<LAUGHING & WHOOPS!>"

    def test_voice_tag_still_baked_into_text(self):
        nodes = self.reader._parse_cue_text("<v Roger>Hello</v>")
        text_nodes = [n for n in nodes if n.type_ == 1]
        combined = "".join(n.content for n in text_nodes)
        assert "Roger: " in combined
        assert "Hello" in combined

    def test_full_caption_read_with_styles(self, sample_webvtt_with_inline_style):
        from pycaption.base import CaptionNode

        captions = self.reader.read(sample_webvtt_with_inline_style)
        cues = captions.get_captions("en-US")
        assert len(cues) == 3

        # First cue: "Hello <i>world</i>"
        nodes = cues[0].nodes
        text_nodes = [n for n in nodes if n.type_ == CaptionNode.TEXT]
        style_nodes = [n for n in nodes if n.type_ == CaptionNode.STYLE]
        assert any(n.content == "Hello " for n in text_nodes)
        assert any(n.content == "world" for n in text_nodes)
        assert any(
            n.content == {"italics": True} and n.start is True for n in style_nodes
        )
        assert any(
            n.content == {"italics": True} and n.start is False for n in style_nodes
        )

    def test_full_caption_read_with_structural_tags(
        self, sample_webvtt_with_structural_tags
    ):
        from pycaption.base import CaptionNode

        captions = self.reader.read(sample_webvtt_with_structural_tags)
        cues = captions.get_captions("en-US")
        assert len(cues) == 4

        # First cue: "<c.yellow>colored text</c>"
        nodes = cues[0].nodes
        style_nodes = [n for n in nodes if n.type_ == CaptionNode.STYLE]
        assert style_nodes[0].content == {"classes": ["yellow"]}
        assert style_nodes[0].start is True

        # Second cue: "<lang fr>Bonjour le monde</lang>"
        nodes = cues[1].nodes
        style_nodes = [n for n in nodes if n.type_ == CaptionNode.STYLE]
        assert style_nodes[0].content == {"lang": "fr"}
        assert style_nodes[0].start is True

    def test_multiline_cue_with_style_spanning_lines(self):
        from pycaption.base import CaptionNode

        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<i>line one\nline two</i>\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        nodes = cue.nodes
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"italics": True}
        assert nodes[0].start is True
        assert nodes[1].type_ == CaptionNode.TEXT
        assert nodes[1].content == "line one"
        assert nodes[2].type_ == CaptionNode.BREAK
        assert nodes[3].type_ == CaptionNode.TEXT
        assert nodes[3].content == "line two"
        assert nodes[4].type_ == CaptionNode.STYLE
        assert nodes[4].content == {"italics": True}
        assert nodes[4].start is False

    def test_tag_with_class_on_known_style_tag(self):
        from pycaption.base import CaptionNode

        nodes = self.reader._parse_cue_text("<i.highlight>text</i>")
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"italics": True}
        assert nodes[0].start is True
        assert nodes[1].type_ == CaptionNode.TEXT
        assert nodes[1].content == "text"
        assert nodes[2].type_ == CaptionNode.STYLE
        assert nodes[2].content == {"italics": True}
        assert nodes[2].start is False

    def test_empty_cue_text(self):
        nodes = self.reader._parse_cue_text("")
        assert nodes == []

    def test_whitespace_only_cue_text(self):
        nodes = self.reader._parse_cue_text("   ")
        assert nodes == []

    def test_adjacent_different_style_tags(self):
        nodes = self.reader._parse_cue_text("<i>italic</i><b>bold</b><u>underline</u>")
        assert len(nodes) == 9
        assert nodes[0].content == {"italics": True}
        assert nodes[0].start is True
        assert nodes[1].content == "italic"
        assert nodes[2].content == {"italics": True}
        assert nodes[2].start is False
        assert nodes[3].content == {"bold": True}
        assert nodes[3].start is True
        assert nodes[4].content == "bold"
        assert nodes[5].content == {"bold": True}
        assert nodes[5].start is False
        assert nodes[6].content == {"underline": True}
        assert nodes[6].start is True
        assert nodes[7].content == "underline"
        assert nodes[8].content == {"underline": True}
        assert nodes[8].start is False

    def test_unclosed_tag_auto_closed_at_cue_end(self):
        from pycaption.base import CaptionNode

        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<i>no close\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        nodes = cue.nodes
        assert nodes[0].type_ == CaptionNode.STYLE
        assert nodes[0].content == {"italics": True}
        assert nodes[0].start is True
        assert nodes[1].type_ == CaptionNode.TEXT
        assert nodes[1].content == "no close"
        # Auto-closed at cue end
        assert nodes[2].type_ == CaptionNode.STYLE
        assert nodes[2].content == {"italics": True}
        assert nodes[2].start is False

    def test_multiple_unclosed_tags_closed_in_reverse_order(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<b><i>text\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        nodes = cue.nodes
        # open bold, open italic, text, auto-close italic, auto-close bold
        assert nodes[0].content == {"bold": True}
        assert nodes[0].start is True
        assert nodes[1].content == {"italics": True}
        assert nodes[1].start is True
        assert nodes[2].content == "text"
        assert nodes[3].content == {"italics": True}
        assert nodes[3].start is False
        assert nodes[4].content == {"bold": True}
        assert nodes[4].start is False

    def test_partially_closed_tags_only_unclosed_auto_closed(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<b><i>text</i>\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        nodes = cue.nodes
        # open bold, open italic, text, close italic, auto-close bold
        assert nodes[0].content == {"bold": True}
        assert nodes[0].start is True
        assert nodes[1].content == {"italics": True}
        assert nodes[1].start is True
        assert nodes[2].content == "text"
        assert nodes[3].content == {"italics": True}
        assert nodes[3].start is False
        assert nodes[4].content == {"bold": True}
        assert nodes[4].start is False

    def test_unclosed_tag_spanning_multiline_cue(self):
        from pycaption.base import CaptionNode

        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<i>line one\nline two\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        nodes = cue.nodes
        assert nodes[0].content == {"italics": True}
        assert nodes[0].start is True
        assert nodes[1].content == "line one"
        assert nodes[2].type_ == CaptionNode.BREAK
        assert nodes[3].content == "line two"
        # Auto-closed at cue end
        assert nodes[4].content == {"italics": True}
        assert nodes[4].start is False


class TestWebVTTCueSettingsParsing:
    def setup_method(self):
        self.reader = WebVTTReader()

    def test_position_and_line_percent(self, sample_webvtt_with_position_and_line):
        captions = self.reader.read(sample_webvtt_with_position_and_line)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        # Centered on 50% with the default size: the whole width
        assert layout.origin is not None
        assert layout.origin.x == Size(0, UnitEnum.PERCENT)
        assert layout.origin.y == Size(75, UnitEnum.PERCENT)
        assert layout.extent is None

    def test_line_integer_positive(self, sample_webvtt_with_line_integer):
        captions = self.reader.read(sample_webvtt_with_line_integer)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.origin is not None
        assert layout.origin.y == Size(20.0, UnitEnum.PERCENT)

    def test_line_integer_negative(self, sample_webvtt_with_line_integer):
        captions = self.reader.read(sample_webvtt_with_line_integer)
        cue = captions.get_captions("en-US")[1]
        layout = cue.layout_info

        expected_pct = (15 + (-1)) / 15 * 100  # ~93.33
        assert layout.origin is not None
        assert layout.origin.y.unit == UnitEnum.PERCENT
        assert abs(layout.origin.y.value - expected_pct) < 0.01

    def test_size_percent(self, sample_webvtt_with_size_and_align):
        captions = self.reader.read(sample_webvtt_with_size_and_align)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.extent is not None
        assert layout.extent.horizontal == Size(80, UnitEnum.PERCENT)

    def test_align_center(self, sample_webvtt_with_size_and_align):
        captions = self.reader.read(sample_webvtt_with_size_and_align)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.alignment is not None
        assert layout.alignment.horizontal == HorizontalAlignmentEnum.CENTER

    def test_vertical_rl(self, sample_webvtt_with_vertical):
        captions = self.reader.read(sample_webvtt_with_vertical)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.writing_direction == WritingDirectionEnum.VERTICAL_RL

    def test_combined_settings(self, sample_webvtt_with_combined_settings):
        captions = self.reader.read(sample_webvtt_with_combined_settings)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.origin.x == Size(10, UnitEnum.PERCENT)
        assert layout.origin.y == Size(80, UnitEnum.PERCENT)
        assert layout.extent.horizontal == Size(60, UnitEnum.PERCENT)
        assert layout.alignment.horizontal == HorizontalAlignmentEnum.START

    def test_raw_string_preserved(self, sample_webvtt_with_combined_settings):
        captions = self.reader.read(sample_webvtt_with_combined_settings)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        expected = "position:10% line:80% size:60% align:start"
        assert layout.webvtt_positioning == expected

    def test_position_only_uses_default_y(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 position:50%\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        expected_y = (15 - 1) / 15 * 100  # ~93.33%
        assert layout.origin is not None
        assert layout.origin.x == Size(0, UnitEnum.PERCENT)
        assert layout.origin.y.unit == UnitEnum.PERCENT
        assert abs(layout.origin.y.value - expected_y) < 0.01
        assert layout.webvtt_positioning == "position:50%"

    @pytest.mark.parametrize(
        "settings, without",
        [
            ("line:bogus position:30%", "position:30%"),
            ("line:150% position:30%", "position:30%"),
            ("vertical:lr line:x position:30%", "vertical:lr position:30%"),
        ],
    )
    def test_ignored_line_still_lifts_a_multiline_cue(self, settings, without):
        # An invalid line is WebVTT's auto line, so the cue is lifted to keep
        # its three lines on screen, and no overflow is reported
        def layout_of(settings):
            vtt = (
                f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 {settings}\none\ntwo\nthree\n"
            )
            layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info
            layout.webvtt_positioning = None
            return layout

        with warnings.catch_warnings():
            warnings.simplefilter("error", CaptionReadWarning)
            assert layout_of(settings) == layout_of(without)

    def test_region_with_cue_override(self):
        vtt = """\
WEBVTT

REGION
id:region1
width:50%
viewportanchor:25%,75%
regionanchor:0%,0%

00:00:01.000 --> 00:00:03.000 region:region1 align:end
Hello
"""
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.alignment.horizontal == HorizontalAlignmentEnum.END
        assert layout.origin is not None

    def test_position_with_alignment_subvalue(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 position:50%,line-left line:0\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.origin.x == Size(50, UnitEnum.PERCENT)
        assert layout.extent is None

    def test_position_alignment_center_places_the_box(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 position:50%,center line:80%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        # The box is resolved: the origin is its left edge, not the anchor
        assert _box(layout) == (0, None)
        assert layout.position_alignment is None

    def test_position_alignment_line_right_places_the_box(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 position:70%,line-right line:10%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        # Right edge at 70%, as wide as the room to its left
        assert _box(layout) == (0, 70)
        assert layout.position_alignment is None

    @pytest.mark.parametrize(
        "align, expected",
        [
            # Centered on 50%: the whole width
            ("", (0, None)),
            (" align:center", (0, None)),
            (" align:middle", (0, None)),
            # Left edge at 50%: the right half
            (" align:left", (50, None)),
            (" align:start", (50, None)),
            # Right edge at 50%: the left half
            (" align:right", (0, 50)),
            (" align:end", (0, 50)),
        ],
    )
    def test_unqualified_position_anchors_where_align_puts_the_text(
        self, align, expected
    ):
        # An invalid align (middle) is ignored, leaving the center default
        vtt = (
            "WEBVTT\n\n"
            f"00:00:01.000 --> 00:00:03.000 position:50% line:80%{align}\n"
            "Hello\n"
        )
        layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info

        assert _box(layout) == expected

    @pytest.mark.parametrize("align", ["center", "left", "right"])
    def test_no_box_for_an_align_that_keeps_the_full_width(self, align):
        # Its computed box is the default one, 0-100% on the last line
        vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 align:{align}\nHello\n"
        layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info

        assert layout.origin is None
        assert layout.extent is None
        assert layout.position_alignment is None

    @pytest.mark.parametrize(
        "align, box",
        [
            # The computed position is 50%, so the box is the right half
            # for start and the left half for end, as WebVTT renders them
            ("start", (50, None)),
            ("end", (0, 50)),
        ],
    )
    def test_align_alone_narrows_the_box_for_start_and_end(self, align, box):
        vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 align:{align}\nHello\n"
        layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info

        assert _box(layout) == box

    @pytest.mark.parametrize(
        "settings, without",
        [
            ("position:20%,bogus line:80% size:40%", "line:80% size:40%"),
            ("position:20%,auto line:80% size:40%", "line:80% size:40%"),
            ("position:20%, line:80% size:40%", "line:80% size:40%"),
            ("position:20% line:80%,bogus size:40%", "position:20% size:40%"),
            ("position:20% line:80%, size:40%", "position:20% size:40%"),
            ("position:20% line:80% size:40%,", "position:20% line:80%"),
            ("position:20% line:80% align:right,", "position:20% line:80%"),
            ("vertical:rl, position:20% line:80%", "position:20% line:80%"),
            # Each setting is read whole, up to the next space
            ("position:20%,line-left,center line:80%", "line:80%"),
            ("position:20% line:80% size:40%;", "position:20% line:80%"),
            ("vertical:rl; position:20% line:80%", "position:20% line:80%"),
            ("position:20% line:80% align:right;", "position:20% line:80%"),
            # Not a WebVTT percentage, or out of 0-100%
            ("position:150% line:80%", "line:80%"),
            ("position:nan% line:80%", "line:80%"),
            ("position:inf% line:80%", "line:80%"),
            ("position:1e1% line:80%", "line:80%"),
            ("position:+20% line:80%", "line:80%"),
            ("position:\u0662\u0660% line:80%", "line:80%"),
            ("position:20% size:150%", "position:20%"),
            ("position:20% size:-10%", "position:20%"),
            ("position:20% line:nan%", "position:20%"),
            ("position:20% line:+3", "position:20%"),
            # A later invalid setting leaves an earlier valid one
            ("position:20% position:bogus line:80%", "position:20% line:80%"),
            # A no-break space doesn't separate settings
            ("position:20%\u00a0size:40% line:80%", "line:80%"),
        ],
    )
    def test_setting_with_invalid_value_or_qualifier_is_ignored(
        self, settings, without
    ):
        # WebVTT drops the whole setting, as if it were not given
        def layout_of(settings):
            vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 {settings}\nHello\n"
            layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info
            layout.webvtt_positioning = None
            return layout

        assert layout_of(settings) == layout_of(without)

    def test_position_alignment_center_adjusts_origin_in_dfxp(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 "
            "position:50%,center line:80% size:60%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        output = DFXPWriter().write(captions)
        dfxp_captions = DFXPReader().read(output)
        cue = dfxp_captions.get_captions("en-US")[0]

        assert cue.layout_info.origin.x == Size(20.0, UnitEnum.PERCENT)

    def test_position_alignment_line_right_adjusts_origin_in_dfxp(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 "
            "position:80%,line-right line:10% size:60%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        output = DFXPWriter().write(captions)
        dfxp_captions = DFXPReader().read(output)
        cue = dfxp_captions.get_captions("en-US")[0]

        assert cue.layout_info.origin.x == Size(20.0, UnitEnum.PERCENT)

    def test_position_alignment_center_clamps_to_zero_in_dfxp(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 "
            "position:10%,center line:10% size:50%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        output = DFXPWriter().write(captions)
        dfxp_captions = DFXPReader().read(output)
        cue = dfxp_captions.get_captions("en-US")[0]

        assert cue.layout_info.origin.x == Size(0.0, UnitEnum.PERCENT)

    @pytest.mark.parametrize("qualifier", ["start", "middle", "end"])
    def test_legacy_position_qualifier_is_ignored(self, qualifier):
        # Earlier drafts' qualifiers aren't WebVTT: the position is dropped,
        # leaving the computed one (0% and line-left for align:left)
        vtt = (
            "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 "
            f"align:left position:40%,{qualifier} line:10%\nHello\n"
        )
        cue = self.reader.read(vtt).get_captions("en-US")[0]

        assert _box(cue.layout_info) == (0, None)

    def test_position_alignment_vertical_rl_adjusts_y(self):
        # For vertical cues position and size run down the screen, and the
        # line is the horizontal offset
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 "
            "vertical:rl position:50%,center line:20% size:40%\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        output = DFXPWriter(relativize=False, fit_to_screen=False).write(captions)
        dfxp_captions = DFXPReader().read(output)
        cue = dfxp_captions.get_captions("en-US")[0]

        assert cue.layout_info.origin == Point(
            Size(20.0, UnitEnum.PERCENT), Size(30.0, UnitEnum.PERCENT)
        )
        assert cue.layout_info.extent == Stretch(
            Size(100.0, UnitEnum.PERCENT), Size(40.0, UnitEnum.PERCENT)
        )

    @pytest.mark.parametrize(
        "settings, origin, extent",
        [
            # line:N% is the left edge for either direction
            (
                "vertical:rl line:20% position:10%,line-left size:40%",
                (20, 10),
                (100, 40),
            ),
            (
                "vertical:lr line:20% position:10%,line-left size:40%",
                (20, 10),
                (100, 40),
            ),
            # Line numbers count from the right for rl, from the left for lr
            ("vertical:rl line:0 position:10%,line-left", (93.33, 10), None),
            ("vertical:lr line:0 position:10%,line-left", (0, 10), None),
            ("vertical:rl line:-1 position:10%,line-left", (0, 10), None),
            ("vertical:lr line:-1 position:10%,line-left", (93.33, 10), None),
            # No line: WebVTT's auto line, -1
            ("vertical:rl position:10%,line-left size:40%", (0, 10), (100, 40)),
            ("vertical:lr position:10%,line-left size:40%", (93.33, 10), (100, 40)),
        ],
    )
    def test_vertical_cue_box_axes(self, settings, origin, extent):
        vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 {settings}\nHello\n"
        layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info

        assert (
            round(layout.origin.x.value, 2),
            round(layout.origin.y.value, 2),
        ) == origin
        if extent is None:
            assert layout.extent is None
        else:
            assert (
                layout.extent.horizontal.value,
                layout.extent.vertical.value,
            ) == extent

    def test_multiple_cues_with_different_position_alignments(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 "
            "position:50%,line-left line:10% size:40%\n"
            "Left-anchored\n\n"
            "00:00:04.000 --> 00:00:06.000 "
            "position:50%,center line:10% size:40%\n"
            "Center-anchored\n\n"
            "00:00:07.000 --> 00:00:09.000 "
            "position:80%,line-right line:10% size:60%\n"
            "Right-anchored\n"
        )
        captions = self.reader.read(vtt)
        output = DFXPWriter().write(captions)
        dfxp_captions = DFXPReader().read(output)
        cues = dfxp_captions.get_captions("en-US")

        assert cues[0].layout_info.origin.x == Size(50.0, UnitEnum.PERCENT)
        assert cues[1].layout_info.origin.x == Size(30.0, UnitEnum.PERCENT)
        assert cues[2].layout_info.origin.x == Size(20.0, UnitEnum.PERCENT)

    def test_line_with_alignment_subvalue(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 line:80%,center\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]
        layout = cue.layout_info

        assert layout.origin.y == Size(80, UnitEnum.PERCENT)
        assert layout.line_alignment == LineAlignmentEnum.CENTER

    def test_line_alignment_end_stored(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 line:80%,end\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        assert cue.layout_info.line_alignment == LineAlignmentEnum.END

    def test_line_alignment_none_when_absent(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 line:80%\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        assert cue.layout_info.line_alignment is None

    def test_default_line_adjusts_for_multiline_cue(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 position:50%\n"
            "Line one\nLine two\nLine three\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        assert cue.layout_info.origin.y == Size(80, UnitEnum.PERCENT)

    def test_default_line_unchanged_for_single_line_cue(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 position:50%\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        assert cue.layout_info.origin.y == Size((14 / 15) * 100, UnitEnum.PERCENT)

    @pytest.mark.parametrize(
        "line, rounded", [("2.6", "3"), ("2.4", "2"), ("-1.4", "-1"), ("-1.6", "-2")]
    )
    def test_line_number_is_rounded_as_webvtt_does(self, line, rounded):
        # Adding 0.5 and flooring, as WebVTT's snap-to-lines rendering does
        def origin_of(line):
            vtt = (
                "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 "
                f"position:20% line:{line}\nHello\n"
            )
            return self.reader.read(vtt).get_captions("en-US")[0].layout_info.origin

        assert origin_of(line) == origin_of(rounded)

    @pytest.mark.parametrize(
        "settings, box",
        [
            # WebVTT's computed position: 0% for left, 100% for right,
            # otherwise 50%, anchored where align puts the text
            ("line:80%", (0, None)),
            ("line:80% align:center", (0, None)),
            ("line:80% align:left", (0, None)),
            ("line:80% align:right", (0, None)),
            ("line:80% align:start", (50, None)),
            ("line:80% align:end", (0, 50)),
            ("line:80% align:middle", (0, None)),
            ("size:40% align:right", (60, 40)),
            ("size:40%", (30, 40)),
        ],
    )
    def test_cue_without_position_takes_the_computed_position(self, settings, box):
        vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000 {settings}\nHello\n"
        layout = self.reader.read(vtt).get_captions("en-US")[0].layout_info

        assert _box(layout) == box

    def test_neither_position_nor_line_origin_is_none(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello\n"
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        assert cue.layout_info is None or cue.layout_info.origin is None

    def test_position_only_dfxp_output_has_horizontal(self):
        # Centered on 70% with the default size: the box is 40-100%, which
        # fit_to_screen trims to 90%, keeping a row (6%) of height
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 position:70%\nHello\n"
        captions = self.reader.read(vtt)
        output = DFXPWriter().write(captions)

        assert 'tts:extent="50% 6%" tts:origin="40% 93.33%"' in output

    def test_position_only_sami_output_has_margin_left(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 position:70%\nHello\n"
        captions = self.reader.read(vtt)
        output = SAMIWriter().write(captions)

        assert "margin-left" in output

    def test_position_only_no_false_overflow_warning(self):
        vtt = (
            "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 position:70%\nLine one\nLine two\n"
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            self.reader.read(vtt)

        overflow_warnings = [
            w
            for w in caught
            if issubclass(w.category, CaptionReadWarning)
            and "extends beyond viewport" in str(w.message)
        ]
        assert len(overflow_warnings) == 0


class TestWebVTTStyleBlockParsing:
    def setup_method(self):
        self.reader = WebVTTReader()

    def test_class_style_parsed(self, sample_webvtt_with_style_block_class):
        captions = self.reader.read(sample_webvtt_with_style_block_class)
        styles = dict(captions.get_styles())

        assert "yellow" in styles
        assert styles["yellow"] == {"color": "yellow"}

    def test_base_style_parsed(self, sample_webvtt_with_style_block_base):
        captions = self.reader.read(sample_webvtt_with_style_block_base)
        styles = dict(captions.get_styles())

        assert "::cue" in styles
        assert styles["::cue"] == {"color": "white", "background-color": "black"}

    def test_multiple_properties(self, sample_webvtt_with_style_and_class_span):
        captions = self.reader.read(sample_webvtt_with_style_and_class_span)
        styles = dict(captions.get_styles())

        assert "yellow" in styles
        assert styles["yellow"] == {"color": "yellow", "italics": True}

    def test_font_family_comma_separated_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            '::cue { font-family: Arial, "Helvetica Neue", sans-serif }\n\n'
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.any>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert styles["::cue"] == {"font-family": "Arial, Helvetica Neue, sans-serif"}

    def test_quoted_font_family_roundtrips_with_quotes(self):
        from pycaption import WebVTTWriter

        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            '::cue(.fancy) { font-family: "Courier New", monospace }\n\n'
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.fancy>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        result = WebVTTWriter().write(captions)

        assert 'font-family: "Courier New", monospace' in result

    def test_font_size_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-size: 120% }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.any>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert styles["::cue"] == {"font-size": "120%"}

    def test_class_font_properties(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.custom) { font-family: Arial; font-size: 1.2em }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.custom>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content["font-family"] == "Arial"
                assert node.content["font-size"] == "1.2em"
                break

    def test_text_shadow_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { text-shadow: 2px 2px 4px black }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.any>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert styles["::cue"] == {"text-shadow": "2px 2px 4px black"}

    def test_opacity_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { opacity: 0.8 }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.any>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert styles["::cue"] == {"opacity": "0.8"}

    def test_line_height_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { line-height: 1.5 }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.any>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert styles["::cue"] == {"line-height": "1.5"}

    def test_compound_selector_parsed(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold.yellow>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        styles = dict(captions.get_styles())

        assert "bold.yellow" in styles
        assert styles["bold.yellow"] == {"color": "yellow"}

    def test_compound_selector_cascades_to_span(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold.yellow>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "yellow"
                break

    def test_compound_selector_no_partial_match(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert "color" not in node.content
                break

    def test_compound_selector_vtt_roundtrip(self):
        from pycaption import WebVTTWriter

        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold.yellow>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        result = WebVTTWriter().write(captions)

        assert "::cue(.bold.yellow)" in result

    def test_compound_selector_three_classes(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.a.b.c) { color: red }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.a.b.c>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "red"
                break

    def test_compound_selector_superset_span(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold.yellow) { color: gold }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold.yellow.italic>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "gold"
                break

    def test_compound_selector_overrides_single(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue(.bold) { color: white }\n"
            "::cue(.bold.yellow) { color: gold }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.bold.yellow>Hello</c>\n"
        )
        captions = self.reader.read(vtt)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "gold"
                break

    def test_cascade_specificity(self, sample_webvtt_with_style_block_cascade):
        captions = self.reader.read(sample_webvtt_with_style_block_cascade)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "red"
                break

    def test_base_style_applied_to_all_classes(
        self, sample_webvtt_with_style_block_cascade
    ):
        captions = self.reader.read(sample_webvtt_with_style_block_cascade)
        cue = captions.get_captions("en-US")[1]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert node.content.get("color") == "white"
                break

    def test_class_resolved_into_node(self, sample_webvtt_with_style_block_class):
        captions = self.reader.read(sample_webvtt_with_style_block_class)
        cue = captions.get_captions("en-US")[0]

        for node in cue.nodes:
            if node.type_ == CaptionNode.STYLE and node.start:
                assert "color" in node.content
                assert node.content["color"] == "yellow"
                assert node.content["classes"] == ["yellow"]
                break

    def test_tag_selector_ignored(self, sample_webvtt_with_style_block_tag_selector):
        captions = self.reader.read(sample_webvtt_with_style_block_tag_selector)
        styles = dict(captions.get_styles())

        assert "b" not in styles
        assert "::cue(b)" not in styles


class TestWebVTTInputValidation:
    """Tests for input validation hardening."""

    def setup_method(self):
        self.reader = WebVTTReader()

    # --- Header & Encoding ---

    def test_valid_header_accepted(self, sample_webvtt):
        captions = self.reader.read(sample_webvtt)
        assert len(captions.get_captions("en-US")) > 0

    def test_header_with_description_accepted(self):
        vtt = "WEBVTT - This is a description\n\n00:00:01.000 --> 00:00:03.000\nHello\n"
        captions = self.reader.read(vtt)
        assert len(captions.get_captions("en-US")) == 1

    def test_header_with_tab_description_accepted(self):
        vtt = "WEBVTT\tKind: captions\n\n00:00:01.000 --> 00:00:03.000\nHello\n"
        captions = self.reader.read(vtt)
        assert len(captions.get_captions("en-US")) == 1

    def test_missing_header_raises(self, sample_webvtt_no_header):
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(sample_webvtt_no_header)

    def test_wrong_case_header_raises(self, sample_webvtt_bad_case_header):
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(sample_webvtt_bad_case_header)

    def test_webvtt_substring_only_rejected(self):
        vtt = (
            "This file mentions WEBVTT but isn't one\n\n"
            "00:00:01.000 --> 00:00:03.000\nHello\n"
        )
        assert self.reader.detect(vtt) is False
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(vtt)

    def test_no_blank_after_header_raises(self, sample_webvtt_no_blank_after_header):
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(sample_webvtt_no_blank_after_header)

    def test_metadata_header_multi_line(self):
        vtt = (
            "WEBVTT\n"
            "Kind: captions\n"
            "Language: en\n"
            "\n"
            "00:00:01.000 --> 00:00:05.000\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        assert len(captions.get_captions("en-US")) == 1
        assert captions.get_captions("en-US")[0].get_text() == "Hello"

    def test_metadata_header_no_blank_line_anywhere_raises(self):
        vtt = (
            "WEBVTT\n"
            "Kind: captions\n"
            "Language: en\n"
            "00:00:01.000 --> 00:00:05.000\n"
            "Hello\n"
        )
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(vtt)

    def test_bom_stripped_before_parsing(self, sample_webvtt_with_bom):
        captions = self.reader.read(sample_webvtt_with_bom)
        assert len(captions.get_captions("en-US")) == 1

    def test_detect_with_bom(self, sample_webvtt_with_bom):
        assert self.reader.detect(sample_webvtt_with_bom) is True

    def test_crlf_line_endings(self):
        vtt = "WEBVTT\r\n\r\n00:00:01.000 --> 00:00:03.000\r\nHello\r\n"
        captions = self.reader.read(vtt)
        assert len(captions.get_captions("en-US")) == 1

    def test_cr_line_endings(self):
        vtt = "WEBVTT\r\r00:00:01.000 --> 00:00:03.000\rHello\r"
        captions = self.reader.read(vtt)
        assert len(captions.get_captions("en-US")) == 1

    # --- Entity Decoding ---

    def test_decimal_numeric_entity(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n&#169;\n"
        captions = self.reader.read(vtt)
        assert "©" in captions.get_captions("en-US")[0].get_text()

    def test_hex_numeric_entity(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n&#x266B;\n"
        captions = self.reader.read(vtt)
        assert "♫" in captions.get_captions("en-US")[0].get_text()

    def test_invalid_numeric_entity_preserved(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n&#xZZZZ;\n"
        captions = self.reader.read(vtt)
        assert "&#xZZZZ;" in captions.get_captions("en-US")[0].get_text()

    def test_numeric_entity_full_read(self, sample_webvtt_numeric_entities):
        captions = self.reader.read(sample_webvtt_numeric_entities)
        text = captions.get_captions("en-US")[0].get_text()
        assert "©" in text
        assert "♫" in text

    def test_amp_entity_not_double_decoded(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n&amp;#65;\n"
        captions = self.reader.read(vtt)
        assert "&#65;" in captions.get_captions("en-US")[0].get_text()

    # --- Special Blocks ---

    def test_note_block_skipped(self, sample_webvtt_with_note_block):
        captions = self.reader.read(sample_webvtt_with_note_block)
        cues = captions.get_captions("en-US")
        assert len(cues) == 1
        assert cues[0].get_text() == "Hello"

    def test_note_with_arrow_not_treated_as_timing(self, sample_webvtt_note_with_arrow):
        captions = self.reader.read(sample_webvtt_note_with_arrow)
        cues = captions.get_captions("en-US")
        assert len(cues) == 1
        assert cues[0].get_text() == "Hello"

    def test_multiline_note_block_skipped(self):
        vtt = (
            "WEBVTT\n\n"
            "NOTE\n"
            "This is a multi-line\n"
            "comment block\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "Hello\n"
        )
        captions = self.reader.read(vtt)
        cues = captions.get_captions("en-US")
        assert len(cues) == 1
        assert cues[0].get_text() == "Hello"

    def test_style_with_arrow_not_treated_as_timing(
        self, sample_webvtt_style_with_arrow
    ):
        captions = self.reader.read(sample_webvtt_style_with_arrow)
        cues = captions.get_captions("en-US")
        assert len(cues) == 1

    # --- Unicode ---

    def test_unicode_not_normalized(self):
        # U+00E9 (pre-composed e-acute) vs U+0065 U+0301 (decomposed)
        precomposed = "é"
        decomposed = "é"
        vtt = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n{precomposed} {decomposed}\n"
        captions = self.reader.read(vtt)
        text = captions.get_captions("en-US")[0].get_text()
        assert precomposed in text
        assert decomposed in text


class TestWebVTTCueBaseStylePropagation:
    """Change 1: ::cue base style wraps bare text in STYLE nodes."""

    def setup_method(self):
        self.reader = WebVTTReader()

    def test_bare_text_gets_italic_from_base_cue(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "Plain text\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "<i>Plain text</i>" in result

    def test_bare_text_gets_bold_underline_from_base_cue(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-weight: bold; text-decoration: underline }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "Text\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "<b>" in result
        assert "<u>" in result
        assert "</b>" in result
        assert "</u>" in result

    def test_style_nodes_created_in_internal_model(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "Hello\n"
        )
        caption_set = self.reader.read(vtt)
        nodes = caption_set.get_captions("en-US")[0].nodes
        style_nodes = [n for n in nodes if n.type_ == CaptionNode.STYLE]
        assert len(style_nodes) == 2
        assert style_nodes[0].start is True
        assert style_nodes[0].content == {"italics": True}
        assert style_nodes[1].start is False

    def test_no_double_wrap_when_already_italic(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<i>Already italic</i>\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert result.count("<i>") == 1

    def test_wraps_when_mixed_bare_and_span(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n"
            "::cue(.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<c.yellow>Hello</c> world\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "<i>" in result

    def test_color_only_base_style_wraps(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { color: white }\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "Plain text\n"
        )
        caption_set = self.reader.read(vtt)
        nodes = caption_set.get_captions("en-US")[0].nodes
        style_nodes = [n for n in nodes if n.type_ == CaptionNode.STYLE]
        assert len(style_nodes) == 2
        assert style_nodes[0].content == {"color": "white"}
        assert style_nodes[0].start is True


class TestWebVTTRoundtripPreservation:
    """Change 2: VTT→VTT roundtrip preserves positioning and styles."""

    def setup_method(self):
        self.reader = WebVTTReader()

    def test_positioning_roundtrip(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 line:50% align:start position:25%\n"
            "Hello world\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "line:50%" in result
        assert "align:start" in result
        assert "position:25%" in result

    def test_inline_style_roundtrip(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000\n"
            "<i>italic</i> <b>bold</b> <u>underline</u>\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "<i>italic</i>" in result
        assert "<b>bold</b>" in result
        assert "<u>underline</u>" in result

    def test_style_block_roundtrip(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n"
            "::cue(.yellow) { color: yellow }\n\n"
            "00:00:01.000 --> 00:00:03.000 line:80%\n"
            "<c.yellow>highlighted</c>\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "line:80%" in result
        assert "::cue { font-style: italic }" in result
        assert "::cue(.yellow)" in result
        assert "color: yellow" in result

    def test_base_style_roundtrip_with_bare_text(self):
        vtt = (
            "WEBVTT\n\n"
            "STYLE\n"
            "::cue { font-style: italic }\n\n"
            "00:00:01.000 --> 00:00:03.000 line:50%\n"
            "Hello world\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "line:50%" in result
        assert "::cue { font-style: italic }" in result
        assert "<i>" in result


class TestWebVTTLineOverflowWarning:
    """Change 3: Warn when line:% would place text off-screen."""

    def setup_method(self):
        self.reader = WebVTTReader()

    def test_warns_on_overflow(self):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:03.000 line:90%\n"
            "Line one\n"
            "Line two\n"
            "Line three\n"
        )
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.reader.read(vtt)
            caption_warnings = [
                x for x in w if issubclass(x.category, CaptionReadWarning)
            ]
            assert len(caption_warnings) == 1
            assert "90%" in str(caption_warnings[0].message)
            assert "3 lines" in str(caption_warnings[0].message)

    def test_no_warning_within_bounds(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 line:50%\nSingle line\n"
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.reader.read(vtt)
            caption_warnings = [
                x for x in w if issubclass(x.category, CaptionReadWarning)
            ]
            assert len(caption_warnings) == 0

    def test_no_warning_without_line_setting(self):
        vtt = (
            "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nLine one\nLine two\nLine three\n"
        )
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.reader.read(vtt)
            caption_warnings = [
                x for x in w if issubclass(x.category, CaptionReadWarning)
            ]
            assert len(caption_warnings) == 0

    def test_no_warning_at_boundary(self):
        # line:80% + 2 lines × 6.67% = 93.3% — within bounds
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000 line:80%\nLine one\nLine two\n"
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            self.reader.read(vtt)
            caption_warnings = [
                x for x in w if issubclass(x.category, CaptionReadWarning)
            ]
            assert len(caption_warnings) == 0


class TestWebVTTRegionRoundtrip:
    """Change 4: REGION blocks are preserved through read→write."""

    def setup_method(self):
        self.reader = WebVTTReader()

    def test_region_block_roundtrip(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:r1\n"
            "width:40%\n"
            "lines:3\n"
            "regionanchor:0%,100%\n"
            "viewportanchor:10%,90%\n"
            "scroll:up\n\n"
            "00:00:01.000 --> 00:00:03.000 region:r1\n"
            "Hello\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "REGION" in result
        assert "id:r1" in result
        assert "width:40%" in result
        assert "lines:3" in result
        assert "regionanchor:0%,100%" in result
        assert "viewportanchor:10%,90%" in result
        assert "scroll:up" in result

    def test_multiple_regions(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:top\n"
            "width:50%\n"
            "lines:2\n\n"
            "REGION\n"
            "id:bottom\n"
            "width:80%\n"
            "lines:4\n\n"
            "00:00:01.000 --> 00:00:03.000 region:top\n"
            "Hello\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "id:top" in result
        assert "id:bottom" in result
        assert "width:50%" in result
        assert "width:80%" in result

    def test_no_region_block_when_none_defined(self):
        vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello\n"
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "REGION" not in result

    def test_region_reference_still_in_cue_settings(self):
        vtt = (
            "WEBVTT\n\n"
            "REGION\n"
            "id:r1\n"
            "width:40%\n\n"
            "00:00:01.000 --> 00:00:03.000 region:r1\n"
            "Hello\n"
        )
        caption_set = self.reader.read(vtt)
        result = WebVTTWriter().write(caption_set)
        assert "region:r1" in result
