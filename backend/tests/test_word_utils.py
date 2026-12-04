import random

from app.services.word_utils import count_words, truncate_to_words


def test_count_words_edge_cases() -> None:
    """count_words handles empty strings, extra whitespace, newlines, and unicode."""
    assert count_words("") == 0
    assert count_words("   \n\t  ") == 0
    assert count_words("hello   world\nfrom\tpython") == 4
    assert count_words("café naïve résumé — done") == 5


def test_truncate_under_and_exact_limit() -> None:
    """Texts at or under the word limit normalize whitespace without losing words."""
    short_text = "  One   two\nthree.  "
    assert truncate_to_words(short_text, limit=100) == "One two three."

    exact_100 = " ".join(f"word{i}" for i in range(100))
    result = truncate_to_words(exact_100, limit=100)
    assert count_words(result) == 100
    assert result == exact_100


def test_truncate_at_sentence_boundary() -> None:
    """Over-limit text cuts at the last sentence ending at or after limit // 2."""
    first_part = " ".join(f"alpha{i}" for i in range(74)) + "."
    second_part = " ".join(f"beta{i}" for i in range(40)) + "."
    combined = f"{first_part} {second_part}"

    result = truncate_to_words(combined, limit=100)
    assert result == first_part
    assert count_words(result) == 74


def test_truncate_hard_cut_without_sentence_boundary() -> None:
    """Over-limit text with no sentence boundary hard-cuts at exactly limit words."""
    no_punct = " ".join(f"word{i}" for i in range(140))
    result = truncate_to_words(no_punct, limit=100)
    assert count_words(result) == 100
    assert result.endswith("word99")


def test_truncate_ignores_early_sentence_boundary() -> None:
    """Sentence end before half the limit triggers hard cut rather than tiny fragment."""
    early_sentence = "Short intro."
    rest = " ".join(f"term{i}" for i in range(120))
    result = truncate_to_words(f"{early_sentence} {rest}", limit=100)
    assert count_words(result) == 100


def test_truncate_never_exceeds_limit_property() -> None:
    """Property check: arbitrary texts never exceed the 100-word cap."""
    rng = random.Random(42)
    tokens = ["alpha", "beta", "gamma.", "delta!", "omega?", "zeta"]
    for _ in range(50):
        length = rng.randint(0, 220)
        sample = " ".join(rng.choice(tokens) for _ in range(length))
        result = truncate_to_words(sample, limit=100)
        assert count_words(result) <= 100
