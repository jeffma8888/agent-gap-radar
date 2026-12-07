"""What "resembles" means for register prose: one tokenizer for every caller.

Two doors compare prose against the register by WORD OVERLAP: `tools/promote.py`'s
lookalike advisory (does a candidate record duplicate a committed one?) and
`radar list --near TEXT` (which records does a builder's pitch resemble?). Both read the
same definition from here, because two copies of a stop-word list are two things that
drift apart, and then a pitch the advisory calls a twin is one `--near` never lists.

The tokenizer is deliberately crude -- lowercase, a word regex, a stop-word set, no
stemming, no weighting. Overlap is a DISPLAY ORDER and an advisory, never an input to
priority, confidence or the floor, so the crude rule cannot move a score; and a rule a
reader can apply by hand is a rule a reader can predict.

This module imports nothing at runtime (the `Gap` name is a type annotation only), so
importing it never loads pydantic: `tools/promote.py` and the CLI's light paths stay
light.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Gap

#: Words too common in this domain to carry any signal about WHICH gap a record
#: describes. Dropped before any overlap is computed.
STOP_WORDS = frozenset("""
a an the and or but if then than that this these those is are was were be been being
of to in on at by for with from into over under about as it its their there here so
not no nor does do did done doing have has had can could should would will shall may
might must one two any each every some all both other another same such only just also
very more most what which who whom whose when where why how because while during
before after agent agents run runs running system systems tool tools model models
call calls
""".split())

#: A word: a letter, then at least two more letters, digits or hyphens. Three
#: characters minimum, so `ab`, `ci` and `id` never carry a match on their own.
TOKEN = re.compile(r"[a-z][a-z0-9-]{2,}")


def text_tokens(text: str) -> set[str]:
    """The words of TEXT: lowercased regex matches, minus `STOP_WORDS`, as a set.

    A SET, not a multiset: repeating a word in a pitch must not count it twice, or the
    order `--near` displays would reward a pitch for repetition.
    """
    return {t for t in TOKEN.findall(text.lower()) if t not in STOP_WORDS}


def record_tokens(gap: Gap) -> set[str]:
    """The words of a record's title, problem and symptom -- and of nothing else.

    Those three fields say WHAT the gap is. `build_hypothesis`, `why_now`, `existing`
    and `tags` say what to do about it or where it shows up, and measured on the live
    register adding them made the ranking of intended records WORSE, because they share
    solution vocabulary across unrelated gaps.
    """
    return text_tokens(" ".join([gap.title, gap.problem, gap.symptom]))
