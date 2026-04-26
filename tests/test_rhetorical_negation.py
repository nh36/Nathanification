"""Tests for the rhetorical-negation detector."""

from src.rules.rhetorical_negation import detect_rhetorical_negation


def _names(text):
    return {f.pattern_name for f in detect_rhetorical_negation(text)}


def test_not_X_but_Y():
    text = ("What interests me is not a sterile comparison between nations "
            "with very distinct histories, but a fresh look at one tradition.")
    assert "not_X_but_Y" in _names(text)


def test_not_X_but_Y_no_comma():
    assert "not_X_but_Y" in _names(
        "I am not proposing a technocratic inventory of policies but rather a reading.")


def test_X_rather_than_Y():
    text = "a collaboration that can grow rather than dissipate"
    assert "X_rather_than_Y" in _names(text)


def test_not_only():
    assert "not_only_X_but_Y" in _names(
        "This is not only a methodological question but also a political one.")


def test_not_just():
    assert "not_just_X_but_Y" in _names(
        "We address not just the data but the assumptions behind it.")


def test_not_so_much_as():
    assert "not_so_much_X_as_Y" in _names(
        "It is not so much a finding as a re-framing.")


def test_clean_text_no_flags():
    text = "Old Chinese had six vowels. The reconstruction follows Baxter and Sagart."
    assert _names(text) == set()


def test_full_message_to_mark():
    """The three constructions Nathan flagged in his email to Mark."""
    text = (
        'What interests me is not a sterile comparison between nations with very '
        'distinct histories, but a fresh look. '
        'I am not proposing a technocratic inventory of policies. '
        'a collaboration that can grow rather than dissipate.'
    )
    names = _names(text)
    # First sentence triggers not_X_but_Y; third triggers X_rather_than_Y.
    assert "not_X_but_Y" in names
    assert "X_rather_than_Y" in names
