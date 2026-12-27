import pytest

from pycaption import (
    Caption,
    CaptionList,
    CaptionNode,
    CaptionReadNoCaptions,
    CaptionSet,
    SRTReader,
    SRTWriter,
)
from pycaption.exceptions import CaptionReadSyntaxError
from tests.mixins import ReaderTestingMixIn


class TestSRTReader(ReaderTestingMixIn):
    def setup_class(self):
        self.reader = SRTReader()

    def test_positive_answer_for_detection(self, sample_srt):
        super().assert_positive_answer_for_detection(sample_srt)

    def test_negative_answer_for_detection_dfxp(self, sample_dfxp):
        super().assert_negative_answer_for_detection(sample_dfxp)

    def test_negative_answer_for_detection_microdvd(self, sample_microdvd):
        super().assert_negative_answer_for_detection(sample_microdvd)

    def test_negative_answer_for_detection_sami(self, sample_sami):
        super().assert_negative_answer_for_detection(sample_sami)

    def test_negative_answer_for_detection_scc_pop_on(self, sample_scc_pop_on):
        super().assert_negative_answer_for_detection(sample_scc_pop_on)

    def test_negative_answer_for_detection_webvtt(self, sample_webvtt):
        super().assert_negative_answer_for_detection(sample_webvtt)

    def test_caption_length(self, sample_srt):
        captions = self.reader.read(sample_srt)

        assert 7 == len(captions.get_captions("en-US"))

    def test_proper_timestamps(self, sample_srt):
        captions = self.reader.read(sample_srt)
        third_paragraph = captions.get_captions("en-US")[2]

        assert 17000000 == third_paragraph.start
        assert 18752000 == third_paragraph.end

    def test_numeric_captions(self, sample_srt_numeric):
        captions = self.reader.read(sample_srt_numeric)
        paragraphs = captions.get_captions("en-US")

        assert 7 == len(captions.get_captions("en-US"))
        assert paragraphs[-3].get_text() == "NUMBER  IS  662-429-84-77."
        assert paragraphs[-1].get_text() == "3"

    @pytest.mark.parametrize("content", ["1", "", "abc"])
    def test_detect_returns_false_for_short_content(self, content):
        assert self.reader.detect(content) is False

    def test_empty_file(self, sample_srt_empty):
        with pytest.raises(CaptionReadNoCaptions) as exc_info:
            self.reader.read(sample_srt_empty)
        assert exc_info.value.args[0] == "empty caption file"

    @pytest.mark.parametrize(
        "content",
        [
            "1\n",  # caption number with no timing line following
            "1\n2\n",  # a second number where the timing line should be
            "1\n00:00:01,000\ntext\n",  # timing line without an arrow
            "1\n00:x:01,000 --> 00:00:04,000\ntext\n",  # non-numeric timestamp
            "1\n00:01,000 --> 00:04,000\ntext\n",  # timestamp missing a field
        ],
    )
    def test_malformed_input_raises_read_error(self, content):
        with pytest.raises(CaptionReadSyntaxError):
            self.reader.read(content)

    @pytest.mark.parametrize(
        "content",
        [
            # text after a blank line inside a cue, then a normal second cue
            "1\n00:00:01,000 --> 00:00:02,500\nHello\n\nthere\n\n"
            "2\n00:00:03,000 --> 00:00:04,000\nWorld\n",
            # the stray line runs straight into the next caption number
            "1\n00:00:01,000 --> 00:00:02,500\nHello\n\nthere\n"
            "2\n00:00:03,000 --> 00:00:04,000\nWorld\n",
            # the stray line is in the middle of the file, not the first block
            "1\n00:00:01,000 --> 00:00:02,500\nHello\n\n"
            "2\n00:00:03,000 --> 00:00:04,000\nWorld\n\nthere\n\n"
            "3\n00:00:05,000 --> 00:00:06,000\nAgain\n",
        ],
    )
    def test_stray_text_between_captions_raises_instead_of_dropping_the_rest(
        self, content
    ):
        with pytest.raises(CaptionReadSyntaxError, match="Expected a caption number"):
            self.reader.read(content)

    def test_stray_text_error_names_the_line(self):
        content = (
            "1\n00:00:01,000 --> 00:00:02,500\nHello\n\nthere\n\n"
            "2\n00:00:03,000 --> 00:00:04,000\nWorld\n"
        )
        with pytest.raises(CaptionReadSyntaxError, match=r"line 5 .*'there'"):
            self.reader.read(content)

    def test_trailing_text_after_the_last_caption_is_still_ignored(self):
        content = "1\n00:00:01,000 --> 00:00:02,500\nHello\n\nEND OF FILE\n"
        paragraphs = self.reader.read(content).get_captions("en-US")

        assert [p.get_text() for p in paragraphs] == ["Hello"]

    def test_extra_empty_line(self, sample_srt_blank_lines):
        captions = self.reader.read(sample_srt_blank_lines)
        paragraphs = captions.get_captions("en-US")

        assert 2 == len(paragraphs)
        assert "\n" not in paragraphs[0].get_text()
        assert "\n" not in paragraphs[1].get_text()

    def test_extra_trailing_empty_line(self, sample_srt_trailing_blanks):
        captions = self.reader.read(sample_srt_trailing_blanks)
        paragraphs = captions.get_captions("en-US")

        assert 2 == len(paragraphs)
        assert "\n" not in paragraphs[0].get_text()
        assert "\n" not in paragraphs[1].get_text()

    @pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x85", "\x0b", "\x0c"])
    def test_unicode_line_separator_does_not_end_cue(self, separator):
        srt = (
            f"1\n00:00:01,000 --> 00:00:03,000\nHello{separator}\nWorld\n\n"
            f"2\n00:00:04,000 --> 00:00:05,000\nSame{separator}line\n"
        )
        captions = self.reader.read(srt).get_captions("en-US")
        assert [c.get_text() for c in captions] == ["Hello\nWorld", "Same\nline"]

    def test_timestamps_without_micro(self, sample_srt_timestamps_without_microseconds):
        captions = self.reader.read(sample_srt_timestamps_without_microseconds)
        first_paragraph = captions.get_captions("en-US")[0]

        assert 13000000 == first_paragraph.start
        assert 16000000 == first_paragraph.end


class TestSRTWriter:
    def test_timestamps_over_24_hours_survive_round_trip(self):
        """Readers accept any number of hours, so recordings longer than
        a day must round-trip without wrapping modulo 24 hours (issue #458).
        """
        srt = "1\n25:00:03,500 --> 26:00:04,500\nhello\n"
        captions = SRTReader().read(srt)
        assert "25:00:03,500 --> 26:00:04,500" in SRTWriter().write(captions)

    def test_timestamps_over_100_hours_keep_all_millisecond_digits(self):
        """From 100 hours the timestamp is 13 characters long; cutting it to
        12 dropped the last millisecond digit, which SRTReader then misread.
        """
        start = 100 * 3600 * 1_000_000 + 3_500_000
        caption_set = CaptionSet(
            {
                "en-US": CaptionList(
                    [
                        Caption(
                            start, start + 1_000_000, [CaptionNode.create_text("hello")]
                        )
                    ]
                )
            }
        )
        output = SRTWriter().write(caption_set)
        assert "100:00:03,500 --> 100:00:04,500" in output

        back = SRTReader().read(output).get_captions("en-US")[0]
        assert (back.start, back.end) == (start, start + 1_000_000)

    @staticmethod
    def _cue(*nodes):
        caption_set = CaptionSet(
            {"en-US": CaptionList([Caption(1000000, 2000000, list(nodes))])}
        )
        return SRTWriter().write(caption_set).split("\n", 2)[2].rstrip("\n")

    def test_adjacent_text_nodes_are_separated_by_a_single_space(self):
        """A style change splits a line into several text nodes, which have to
        be separated — but only when neither side already supplies the space.
        Separating unconditionally left a double space at every such seam.
        """
        cue = self._cue(
            CaptionNode.create_text("NOVA"),
            CaptionNode.create_text(" is "),
            CaptionNode.create_text("a"),
            CaptionNode.create_text(" production"),
        )

        assert cue == "NOVA is a production"

    def test_adjacent_text_nodes_with_no_whitespace_are_still_separated(self):
        cue = self._cue(
            CaptionNode.create_text("Hello"),
            CaptionNode.create_text("world"),
        )

        assert cue == "Hello world"

    def test_trailing_space_is_stripped_from_every_line_not_just_the_cue(self):
        """A node's own content can end with a space, which dangles at the end
        of a line in the middle of a cue. Stripping only the whole cue left it
        there.
        """
        cue = self._cue(
            CaptionNode.create_text("first line "),
            CaptionNode.create_break(),
            CaptionNode.create_text("second line "),
        )

        assert cue == "first line\nsecond line"

    def test_leading_non_breaking_spaces_on_the_first_line_are_kept(self):
        """Leading non-breaking spaces are a line's indentation, which the SCC
        reader uses to place a line right of the cue's origin. Stripping the
        cue took them off its first line.
        """
        cue = self._cue(
            CaptionNode.create_text("\xa0\xa0MOLLY:"),
            CaptionNode.create_break(),
            CaptionNode.create_text("The story"),
        )

        assert cue == "\xa0\xa0MOLLY:\nThe story"

    def test_consecutive_breaks_do_not_leave_an_empty_line(self):
        cue = self._cue(
            CaptionNode.create_text("abab"),
            CaptionNode.create_break(),
            CaptionNode.create_break(),
            CaptionNode.create_break(),
            CaptionNode.create_text("efef"),
        )

        assert cue == "abab\nefef"
