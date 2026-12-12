"""Optional direct-antonym search on Princeton WordNet 3.0. The ZIP stays in memory."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
from urllib.request import Request, urlopen
from zipfile import ZipFile
from morse import transmit

URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip"
DIGEST = "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59"


def direct_pairs(lines):
    words, pointers = {}, []
    for line in lines:
        if not line or line[0].isspace():
            continue
        fields = line.partition("|")[0].split()
        offset, pos = fields[0], fields[2].replace("s", "a")
        stop = 4 + 2 * int(fields[3], 16)
        names = [re.sub(r"\([a-z]+\)$", "", w.lower()) for w in fields[4:stop:2]]
        words[offset, pos] = names
        for i in range(stop + 1, stop + 1 + 4 * int(fields[stop]), 4):
            symbol, target, target_pos, indexes = fields[i:i+4]
            if symbol != "!":
                continue
            # WordNet lexical pointers give 1-based word indices in hexadecimal.
            a, b = int(indexes[:2], 16), int(indexes[2:], 16)
            if not a or not b:
                raise ValueError("Expected a lexical pointer")
            pointers.append((names[a-1], (target, target_pos.replace("s", "a")), b-1))
    pairs = set()
    for x, target, index in pointers:
        y = words[target][index]
        if x != y and re.fullmatch("[a-z]+", x) and re.fullmatch("[a-z]+", y):
            pairs.add(tuple(sorted((x, y))))
    return sorted(pairs)


def search(raw):
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Expected the pinned WordNet 3.0 archive")
    with ZipFile(BytesIO(raw)) as z:
        files = ["wordnet/data." + part for part in ("adj", "adv", "noun", "verb")]
        pairs = direct_pairs(line for path in files for line in z.read(path).decode().splitlines())
    matches = [(x, y) for x, y in pairs if transmit(x).marks == transmit(y).marks]
    print(len(pairs), "distinct A-Z antonym pairs,", len(matches), "matching Morse strings")
    for x, y in matches:
        print(x, y, transmit(x).marks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--file", type=Path, help="Use a local wordnet.zip")
    src.add_argument("--download", action="store_true", help="Fetch the NLTK mirror")
    args = parser.parse_args()
    if args.file:
        search(args.file.read_bytes())
    else:
        request = Request(URL, headers={"User-Agent": "where-silence-falls/1.0"})
        with urlopen(request, timeout=60) as response:
            search(response.read(12_000_000))
