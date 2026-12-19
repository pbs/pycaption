import pytest

from pycaption import CaptionReadNoCaptions, MicroDVDReader
from pycaption.base import DEFAULT_LANGUAGE_CODE
from pycaption.exceptions import CaptionReadSyntaxError, CaptionReadTimingError
from tests.mixins import ReaderTestingMixIn


class TestMicroDVDReader(ReaderTestingMixIn):
    def setup_class(self):
        self.reader = MicroDVDReader()

    def test_positive_answer_for_detection(self, sample_microdvd):
        super().assert_positive_answer_for_detection(sample_microdvd)

    def test_negative_answer_for_detection_dfxp(self, sample_dfxp):
        super().assert_negative_answer_for_detection(sample_dfxp)

    def test_negative_answer_for_detection_sami(self, sample_sami):
        super().assert_negative_answer_for_detection(sample_sami)

    def test_negative_answer_for_detection_scc_pop_on(self, sample_scc_pop_on):
        super().assert_negative_answer_for_detection(sample_scc_pop_on)

    def test_negative_answer_for_detection_srt(self, sample_srt):
        super().assert_negative_answer_for_detection(sample_srt)

    def test_negative_answer_for_detection_webvtt(self, sample_webvtt):
        super().assert_negative_answer_for_detection(sample_webvtt)

    def test_caption_length(self, sample_microdvd):
        captions = MicroDVDReader().read(sample_microdvd)

        assert 7 == len(captions.get_captions(DEFAULT_LANGUAGE_CODE))

    def test_proper_timestamps(self, sample_microdvd):
        captions = MicroDVDReader().read(sample_microdvd)
        paragraph = captions.get_captions(DEFAULT_LANGUAGE_CODE)[2]

        # due to lossy nature of microsec -> frame# we check that
        # conversion is within a second of expected value
        # (fyi: timestamps in examples/ and tests/fixtures/ differ)
        assert abs(17350000 - paragraph.start) < 10**6
        assert abs(18752000 - paragraph.end) < 10**6

    def test_first_frame_fps_declaration(self):
        source = "{1}{1}24.000\n{24}{48}Hello"
        captions = self.reader.read(source).get_captions(DEFAULT_LANGUAGE_CODE)
        assert len(captions) == 1
        assert captions[0].start == 1000000
        assert captions[0].end == 2000000

    def test_first_frame_text_is_not_a_declaration(self):
        captions = self.reader.read("{1}{1}Hello").get_captions(DEFAULT_LANGUAGE_CODE)
        assert captions[0].get_text() == "Hello"

    def test_later_frame_one_number_is_content(self):
        source = "{0}{0}24\n{1}{1}30\n{24}{48}Hello"
        captions = self.reader.read(source).get_captions(DEFAULT_LANGUAGE_CODE)
        assert captions[0].get_text() == "30"
        assert captions[1].start == 1000000

    def test_empty_file(self, sample_microdvd_empty):
        with pytest.raises(CaptionReadNoCaptions):
            MicroDVDReader().read(sample_microdvd_empty)

    def test_invalid_format(self, sample_microdvd_invalid_format):
        with pytest.raises(CaptionReadSyntaxError):
            MicroDVDReader().read(sample_microdvd_invalid_format)

    def test_no_fps_provided(self, missing_fps_sample_microdvd):
        with pytest.raises(CaptionReadTimingError):
            MicroDVDReader().read(missing_fps_sample_microdvd)
