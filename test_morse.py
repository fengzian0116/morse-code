"""Independent checks of timing, dictionary collisions, and exact gap queries."""
from itertools import combinations
import unittest

from antonyms import direct_pairs
from morse import CODE, Transmission, ambiguous, gap_mask, strategy, transmit
from study import compare, messages
from vocabulary import dictionary, load


class Timing(unittest.TestCase):
    def test_alphabet(self):
        self.assertEqual(len(CODE), 26)
        self.assertEqual(len(set(CODE.values())), 26)
        self.assertEqual(transmit("abcdefghijklmnopqrstuvwxyz").decode(), "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        self.assertEqual(transmit("SOS").marks, "...---...")
        self.assertEqual(transmit("PARIS").units + 7, 50)

    def test_itu_breaks_and_zero_padding(self):
        self.assertEqual(transmit("ET I"), Transmission(".-..", (3, 7, 1)))
        self.assertEqual(transmit("ET I").units, 17)
        self.assertEqual(transmit("T").units, 3)
        self.assertEqual(transmit("EE").unspaced.decode(), "I")

    def test_antonym_word_indices_and_filter(self):
        mock = [
            "  license text",
            "00000001 00 a 02 less 0 short(a) 0 2 ! 00000002 a 0201 & 00000004 a 0101 | gloss",
            "00000002 00 a 01 long 0 1 ! 00000001 a 0102 | gloss",
            "00000003 00 a 01 two_words 0 1 ! 00000001 a 0101 | gloss",
            "00000004 00 s 01 SHORT 0 1 ! 00000001 a 0102 | gloss",
        ]
        self.assertEqual(direct_pairs(mock), [("long", "short")])

    def test_invalid_transmissions(self):
        for text in ("1", " HELLO", "A  B", "IS HE SAFE?", " ", "ß"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                transmit(text)
        for s in (Transmission("-----", (1, 1, 1, 1)), Transmission("..", (2,)),
                  Transmission(".", (1,)), Transmission("", ())):
            with self.subTest(s=s), self.assertRaises(ValueError):
                s.decode()

    def test_add_one_pause(self):
        cash = transmit("CASH")
        self.assertEqual(cash.marks, "-.-..-.......")
        self.assertEqual(cash.gaps[0], 1)
        trash = Transmission(cash.marks, (3,) + cash.gaps[1:])
        self.assertEqual(trash, transmit("TRASH"))
        self.assertEqual(trash.decode(), "TRASH")
        self.assertEqual(trash.units, cash.units + 2)

    def test_telegram_positions_and_duration(self):
        rows = [compare(m) for m in messages()]
        cash = rows[0]
        self.assertEqual(cash["length"], 32)
        self.assertEqual(cash["changed_gaps_position_a_b"], [[1, 1, 3], [20, 3, 1]])
        self.assertEqual(cash["word_boundaries_after"], (13, 19))
        self.assertEqual(cash["units_without_boundaries"], 85)
        self.assertEqual([(v["units_a"], v["units_b"]) for v in rows],
                         [(115, 115), (95, 95), (65, 65), (103, 105)])
        for m in messages():
            a, b = [s.split() for s in (m["a"], m["b"])]
            self.assertEqual([transmit(w).marks for w in a], [transmit(w).marks for w in b])

    def test_reject_changed_word_boundaries(self):
        with self.assertRaises(ValueError):
            compare(dict(a="EE EE", b="E EEE", focus=2))


def oracle(codes):
    """Unpruned search on strings. No bit sets, complement merging, or memoization."""
    def choose(remaining):
        if len(remaining) == 1:
            return 0
        cost = len(remaining)
        for i in range(len(remaining[0])):
            left = [row for row in remaining if row[i] == 1]
            right = [row for row in remaining if row[i] == 3]
            if left and right:
                cost = min(cost, 1 + max(choose(left), choose(right)))
        return cost

    def fixed():
        for n in range(len(codes[0]) + 1):
            for indices in combinations(range(len(codes[0])), n):
                signatures = {tuple(row[i] for i in indices) for row in codes}
                if len(signatures) == len(codes):
                    return n
    return choose(codes), fixed()


class Vocabulary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = load()
        cls.groups = ambiguous(cls.words)

    def test_reject_unpinned_data(self):
        with self.assertRaises(ValueError):
            dictionary(b"cash\ntrash\n")

    def test_dictionary_counts(self):
        self.assertEqual(len(self.words), 172823)
        self.assertEqual(len(self.groups), 10330)
        self.assertEqual(sum(map(len, self.groups.values())), 25790)
        self.assertEqual(max(map(len, self.groups.values())), 13)

    def test_gaps_equal_to_alternative_extraction(self):
        for stream, words in self.groups.items():
            for word in words:
                msg = transmit(word)
                self.assertEqual(stream, msg.marks)
                gaps = {i for i, length in enumerate(msg.gaps, 1) if length == 3}
                self.assertEqual(gap_mask(word), sum(1 << i for i in gaps))
                self.assertEqual(msg.decode(), word.upper())

    def test_strategy_matches_brute_force(self):
        for size in (2, 3, 4, 5, 6, 7):
            sample = [v for v in self.groups.values() if len(v) == size][:5]
            for group in sample:
                with self.subTest(words=group):
                    codes = [transmit(w).gaps for w in group]
                    adaptive, _, fixed = strategy([gap_mask(w) for w in group])
                    self.assertEqual((adaptive, len(fixed)), oracle(codes))

    def test_play_all_secrets(self):
        for word, expected in [("cash", (3, 5)), ("death", (4, 7)), ("minus", (5, 5))]:
            group = self.groups[transmit(word).marks]
            turns, first, preset = strategy([gap_mask(w) for w in group])
            self.assertEqual((turns, len(preset)), expected)
            fixed_patterns = {tuple(transmit(w).gaps[i-1] for i in preset) for w in group}
            self.assertEqual(len(fixed_patterns), len(group))
            worst = 0
            for answer in group:
                remaining, count = list(group), 0
                while len(remaining) > 1:
                    _, i, _ = strategy([gap_mask(w) for w in remaining])
                    clue = transmit(answer).gaps[i-1]
                    after = [w for w in remaining if transmit(w).gaps[i-1] == clue]
                    self.assertLess(len(after), len(remaining))
                    remaining = after
                    count += 1
                self.assertEqual(remaining, [answer])
                worst = max(worst, count)
            self.assertEqual(worst, turns)

    def test_five_independent_clues_for_grits(self):
        answers = {"MERITS": [2], "GREETS": [7], "GASTS": [5, 6],
                   "GENUS": [4, 8], "GRIDE": [9, 11]}
        target = transmit("GRITS")
        seen = set()
        for word, positions in answers.items():
            other = transmit(word)
            self.assertEqual(target.marks, other.marks)
            changed = [i for i, pair in enumerate(zip(target.gaps, other.gaps), 1)
                       if pair[0] != pair[1]]
            self.assertEqual(changed, positions)
            self.assertTrue(seen.isdisjoint(changed))
            seen.update(changed)

    def test_singleton_and_bad_group(self):
        self.assertEqual(strategy([0]), (0, None, ()))
        with self.assertRaises(ValueError):
            strategy([2, 2])


if __name__ == "__main__":
    unittest.main()
