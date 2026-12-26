from bs4 import BeautifulSoup

from pycaption import DFXPReader, SAMIReader, WebVTTReader, WebVTTWriter
from pycaption.base import merge_concurrent_captions
from pycaption.utils import is_leaf


class TestFunctions:
    def test_merge_concurrent_captions(self, dfxp_with_concurrent_captions):
        initial_caption_set = DFXPReader().read(dfxp_with_concurrent_captions)
        initial_captions = initial_caption_set.get_captions("en-US")
        caption_set = merge_concurrent_captions(initial_caption_set)
        captions = caption_set.get_captions("en-US")

        assert len(initial_captions) == 5
        assert len(captions) == 3

    def test_merge_concurrent_captions_keeps_cue_positions(self):
        content = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:02.000 line:10% align:left position:20%\n"
            "Top left\n\n"
            "00:00:03.000 --> 00:00:04.000 line:10%\n"
            "Same\n\n"
            "00:00:03.000 --> 00:00:04.000 line:10%\n"
            "time\n"
        )
        caption_set = merge_concurrent_captions(WebVTTReader().read(content))

        assert WebVTTWriter().write(caption_set) == (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:02.000 line:10% align:left position:20%\n"
            "Top left\n\n"
            "00:00:03.000 --> 00:00:04.000 line:10%\n"
            "Same\n"
            "time\n"
        )

    def test_merge_concurrent_captions_keeps_language_layout(self, sample_sami):
        caption_set = SAMIReader().read(sample_sami)
        layout_info = caption_set.get_layout_info("en-US")
        merge_concurrent_captions(caption_set)

        assert layout_info is not None
        assert caption_set.get_layout_info("en-US") == layout_info

    def test_adjust_caption_timing_keeps_language_layout(self, sample_sami):
        caption_set = SAMIReader().read(sample_sami)
        layout_info = caption_set.get_layout_info("en-US")
        caption_set.adjust_caption_timing(offset=1000000)

        assert layout_info is not None
        assert caption_set.get_layout_info("en-US") == layout_info


class TestIsLeaf:
    def test_navigable_string_is_leaf(self):
        soup = BeautifulSoup("<p>hello</p>", "html.parser")

        assert is_leaf(soup.p.string)

    def test_br_tag_is_leaf(self):
        soup = BeautifulSoup("<br/>", "html.parser")

        assert is_leaf(soup.br)

    def test_non_br_tag_is_not_leaf(self):
        soup = BeautifulSoup("<p>x</p>", "html.parser")

        assert not is_leaf(soup.p)
