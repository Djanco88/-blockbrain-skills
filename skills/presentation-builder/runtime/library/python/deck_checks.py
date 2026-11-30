"""Check a saved deck in the script that built it.

``check_deck`` reopens the saved file, so it proves the package reads back, and checks
the slide count and the text the request asked for. Text overlap and overflow
are ``render-pptx.mjs --check``'s job, not this module's.
"""

import re
from collections.abc import Iterable, Mapping

from pptx import Presentation
from pptx.shapes.group import GroupShape

__all__ = ["check_deck"]


def check_deck(path, slides=None, texts=None):
    """Reopen the deck saved at ``path``, check it, print a summary, and return it.

    ``slides`` is the expected slide count. ``texts`` is either an iterable of strings
    that must each appear somewhere in the deck, or a mapping from a 1-based slide
    number to a string or list of strings that must appear on that slide. Text is
    matched case-sensitively with runs of whitespace, including line breaks, collapsed,
    across text boxes, placeholders, autoshapes, groups, and table cells.

    Raises ``AssertionError`` listing every failed check, ``TypeError`` for a slide
    count or number that is not an int or a text that is not a string, and
    ``ValueError`` for a blank text, which would check nothing.
    """
    if slides is not None and not _is_int(slides):
        raise TypeError(f"slides is an int, not {slides!r}")
    prs = Presentation(path)
    count = len(prs.slides)
    failures = []
    if slides is not None and count != slides:
        failures.append(f"expected {slides} slides, found {count}")
    if texts is not None:
        slide_texts = [_slide_text(slide) for slide in prs.slides]
        if isinstance(texts, Mapping):
            for number, wanted in texts.items():
                if not _is_int(number):
                    raise TypeError(f"slide numbers are ints, not {number!r}")
                wanted = _wanted(wanted)
                if not 1 <= number <= count:
                    failures.append(f"slide {number} does not exist ({count} slides)")
                    continue
                for text in wanted:
                    if _normalize(text) not in slide_texts[number - 1]:
                        failures.append(f"slide {number} is missing {text!r}")
        else:
            whole = "\n".join(slide_texts)
            for text in _wanted(texts):
                if _normalize(text) not in whole:
                    failures.append(f"no slide contains {text!r}")
    if failures:
        raise AssertionError(f"{path}: " + "; ".join(failures))
    print(f"Saved {path} with {count} slides")
    return prs


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _wanted(texts):
    texts = [texts] if isinstance(texts, str) or not isinstance(texts, Iterable) else list(texts)
    for text in texts:
        if not isinstance(text, str):
            raise TypeError(f"texts are strings, not {text!r}")
    if any(not _normalize(text) for text in texts):
        raise ValueError(f"blank text matches any slide: {texts!r}")
    return texts


def _slide_text(slide):
    return "\n".join(_normalize(text) for text in _texts(slide.shapes))


def _texts(shapes):
    for shape in shapes:
        if isinstance(shape, GroupShape):
            yield from _texts(shape.shapes)
        elif shape.has_text_frame:
            yield shape.text_frame.text
        elif shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    yield cell.text_frame.text


def _normalize(text):
    return re.sub(r"\s+", " ", text).strip()
