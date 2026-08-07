"""Segmentation: offsets are absolute, guards hold, metrics are sane."""

from src.utils.text_segments import count_words, length_variation, segment

SAMPLE = (
    "Dr. Smith reviewed the draft on Tuesday. She flagged two sections.\n"
    "\n"
    "The team rewrote both. Harry S. Truman was quoted once, e.g. in the intro.\n"
)


def test_offsets_round_trip():
    seg = segment(SAMPLE)
    for para in seg.paragraphs:
        assert SAMPLE[para.start : para.end] == para.text
    for sent in seg.sentences:
        assert SAMPLE[sent.start : sent.end] == sent.text


def test_abbreviations_do_not_split():
    seg = segment("Dr. Smith arrived. She sat down.")
    assert [s.text for s in seg.sentences] == ["Dr. Smith arrived.", "She sat down."]


def test_single_initial_does_not_split():
    seg = segment("Harry S. Truman spoke. Then he left.")
    assert seg.sentence_count == 2


def test_decimal_numbers_do_not_split():
    seg = segment("It costs 3.5 million. Next question.")
    assert seg.sentence_count == 2


def test_paragraph_split_on_blank_lines():
    seg = segment("One sentence here.\n\nAnother paragraph now.")
    assert len(seg.paragraphs) == 2


def test_empty_text():
    seg = segment("")
    assert seg.word_count == 0
    assert seg.sentence_count == 0
    assert seg.paragraphs == ()
    assert seg.sentence_length_cv is None


def test_word_count_handles_contractions_and_hyphens():
    assert count_words("It's a well-known fact.") == 4


def test_length_variation_edges():
    assert length_variation([5]) is None
    assert length_variation([4, 4, 4, 4]) == 0.0
    cv = length_variation([2, 12])
    assert cv is not None and cv > 0.5
