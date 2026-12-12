"""Regenerate the Morse word classes and the timing of the four telegram pairs."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import combinations
import io
import json

from morse import CODE, ambiguous, gap_mask, strategy, transmit
from vocabulary import ROOT, load

MESSAGES = ROOT / "data" / "messages.js"
PREFIX = "window.MESSAGES = "


def messages():
    body = MESSAGES.read_text(encoding="utf-8")
    if not body.startswith(PREFIX) or not body.endswith(";\n"):
        raise ValueError("Unexpected messages.js wrapper")
    return json.loads(body[len(PREFIX):-2])


def compare(scene):
    a, b = (transmit(scene[k]) for k in ("a", "b"))
    if a.marks != b.marks or a.word_breaks != b.word_breaks:
        raise ValueError("Marks or word boundaries changed")
    if a.decode() != scene["a"] or b.decode() != scene["b"]:
        raise ValueError("Decoding differs from original")
    diff = [[i, x, y] for i, (x, y) in enumerate(zip(a.gaps, b.gaps), 1) if x != y]
    if not diff or not 0 < scene["focus"] < len(a.marks):
        raise ValueError("Expected a useful excerpt")
    return {
        "a": a.decode(), "b": b.decode(), "marks": a.marks, "length": len(a.marks),
        "word_boundaries_after": a.word_breaks, "units_a": a.units, "units_b": b.units,
        "units_without_boundaries": a.unspaced.units,
        "changed_gaps_position_a_b": diff
    }


def formatted(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def analyze(words):
    groups = ambiguous(words)
    depth, fixed, edits = Counter(), Counter(), Counter()
    sizes = Counter(map(len, groups.values()))
    equal_pairs = equal_words = one_move = 0
    examples = {}
    table = io.StringIO()
    output = csv.writer(table, lineterminator="\n")
    output.writerow(("marks", "size", "words", "adaptive_worst", "best_first_gap",
                     "fixed_worst", "fixed_gaps"))
    for signal, candidates in sorted(groups.items()):
        masks = [gap_mask(w) for w in candidates]
        same_sizes = Counter(map(len, candidates))
        equal_words += sum(n for n in same_sizes.values() if n > 1)
        equal_pairs += sum(n * (n-1) // 2 for n in same_sizes.values())
        for x, y in combinations(masks, 2):
            change = (x ^ y).bit_count()
            edits[change] += 1
            if change == 2 and x.bit_count() == y.bit_count():
                one_move += 1
        worst, first, positions = strategy(masks)
        depth[worst] += 1
        fixed[len(positions)] += 1
        output.writerow((signal, len(candidates), " ".join(candidates), worst, first,
                         len(positions), " ".join(map(str, positions))))
        if len(candidates) == max(sizes) or worst >= 5 or "cash" in candidates:
            examples[signal] = {
                "words": candidates, "adaptive_worst": worst,
                "best_first_gap": first, "fixed_gaps": positions
            }
    total_ambiguous = sum(map(len, groups.values()))
    summary = {
        "words": len(words), "unique_signals": len(words) - total_ambiguous + len(groups),
        "ambiguous_signals": len(groups), "ambiguous_words": total_ambiguous,
        "ambiguous_words_with_duration": equal_words,
        "pairs": sum(edits.values()), "pairs_with_duration": equal_pairs,
        "pairs_by_number_of_changed_gaps": dict(sorted(edits.items())),
        "pairs_move_one_letter_boundary": one_move,
        "signals_by_group_size": dict(sorted(sizes.items())),
        "signals_by_adaptive_worst": dict(sorted(depth.items())),
        "signals_by_fixed_worst": dict(sorted(fixed.items())),
        "examples": examples
    }
    return {
        "data/code.js": "window.LETTERS = " + formatted(CODE).strip() + ";\n",
        "results/telegrams.json": formatted([compare(m) for m in messages()]),
        "results/groups.csv": table.getvalue(),
        "results/summary.json": formatted(summary)
    }


def verify(write=False):
    files = analyze(load())
    for relative, text in files.items():
        path = ROOT / relative
        data = text.encode("utf-8")
        if write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        if path.read_bytes() != data:
            raise ValueError("Recomputed data differ in " + relative)
        print(relative, sha256(data).hexdigest()[:16])
    stats = json.loads(files["results/summary.json"])
    print(stats["words"], "words,", stats["ambiguous_signals"], "ambiguous signals,",
          stats["pairs"], "pairs")
    print("Worst-case adaptive queries", stats["signals_by_adaptive_worst"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Rewrite the code table and results")
    verify(parser.parse_args().write)
