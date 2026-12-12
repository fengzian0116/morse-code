"""International Morse timing for letters A to Z and exact gap-query strategies."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import re
from string import ascii_uppercase

# ITU-R M.1677-1, Annex 1, Part I, 1.1.1 and 2.1–2.4.
CODE = dict(zip(ascii_uppercase, (
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- "
    "-. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.."
).split()))
DECODE = {v: k for k, v in CODE.items()}
LOWER = {k.lower(): v for k, v in CODE.items()}


@dataclass(frozen=True)
class Transmission:
    marks: str
    gaps: tuple

    @property
    def units(self):
        return len(self.marks) + 2 * self.marks.count("-") + sum(self.gaps)

    @property
    def word_breaks(self):
        return tuple(i for i, gap in enumerate(self.gaps, 1) if gap == 7)

    @property
    def unspaced(self):
        return Transmission(self.marks, (1,) * (len(self.marks) - 1))

    def decode(self):
        if not self.marks or len(self.gaps) != len(self.marks) - 1:
            raise ValueError("Wrong number of gaps")
        pieces = []
        start = 0
        for i, gap in enumerate(self.gaps + (3,), 1):
            if gap not in (1, 3, 7):
                raise ValueError("Invalid gap length")
            if gap > 1:
                piece = self.marks[start:i]
                if piece not in DECODE:
                    raise ValueError("Unknown letter " + piece)
                pieces.append(DECODE[piece])
                if gap == 7:
                    pieces.append(" ")
                start = i
        return "".join(pieces)


def transmit(message):
    """One silence between marks. No leading or trailing silence."""
    if not re.fullmatch(r"[A-Za-z]+(?: [A-Za-z]+)*", message):
        raise ValueError("Use letters and single spaces")
    marks, gaps = [], []
    for word_index, word in enumerate(message.upper().split()):
        if word_index:
            gaps.append(7)
        for letter_index, ch in enumerate(word):
            if letter_index:
                gaps.append(3)
            code = CODE[ch]
            marks.append(code)
            gaps.extend([1] * (len(code) - 1))
    return Transmission("".join(marks), tuple(gaps))


def gap_mask(word):
    """Bit i identifies a letter boundary after mark i, numbered from one."""
    mask = cursor = 0
    for letter in word.upper()[:-1]:
        cursor += len(CODE[letter])
        mask |= 1 << cursor
    return mask


def ambiguous(words):
    """Group the lowercase ENABLE list by mark sequence."""
    groups = {}
    for word in words:
        signal = "".join(map(LOWER.__getitem__, word))
        groups.setdefault(signal, []).append(word)
    return {k: v for k, v in groups.items() if len(v) > 1}


def strategy(masks):
    """Minimum worst-case queries, best first gap, and shortest fixed gap list.

    The masks must represent distinct words with the same dot-dash stream.
    One query reveals whether a single gap lasts one or three units.
    """
    if len(set(masks)) != len(masks) or not masks:
        raise ValueError("Expected distinct segmentations of one stream")
    if len(masks) == 1:
        return 0, None, ()
    full = (1 << len(masks)) - 1
    choices, seen = [], set()
    for i in range(1, max(masks).bit_length()):
        yes = sum(1 << j for j, bits in enumerate(masks) if bits & (1 << i))
        cut = min(yes, full ^ yes)
        if cut and cut not in seen:
            choices.append((i, yes))
            seen.add(cut)

    @lru_cache(None)
    def play(remaining):
        if remaining.bit_count() <= 1:
            return 0, 0, None
        options = []
        for gap, yes in choices:
            left = remaining & yes
            right = remaining ^ left
            if left and right:
                cost = 1 + max(play(left)[0], play(right)[0])
                options.append((cost, abs(left.bit_count()-right.bit_count()), gap))
        return min(options)

    turns, _, first = play(full)
    # A fixed set of gaps must separate every pair simultaneously.
    for size in range(turns, len(choices) + 1):
        for selected in combinations([i for i, _ in choices], size):
            test = sum(1 << i for i in selected)
            if len({m & test for m in masks}) == len(masks):
                return turns, first, selected
    raise AssertionError("No separating gap set")
