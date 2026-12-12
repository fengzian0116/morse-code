"""Load a byte-for-byte copy of ENABLE1 inside an offline JavaScript string."""
import argparse
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "data" / "enable.js"
URL = ("https://raw.githubusercontent.com/dolph/dictionary/"
       "233d25a56b9ac8bef906916ccf091a976995cce0/enable1.txt")
DIGEST = "3f16130220645692ed49c7134e24a18504c2ca55b3c012f7290e3e77c63b1a89"
START = b"// ENABLE1 by M. Cooper and Alan Beale, public domain\nwindow.ENABLE = \x60"
END = b"\x60;\n"


def dictionary(raw):
    """Validate the source before using any of it in a script."""
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected ENABLE1 fingerprint")
    words = raw.decode("ascii").splitlines()
    if len(words) != 172823 or sorted(set(words)) != words:
        raise ValueError("Expected 172823 unique words in lexicographic order")
    if not all(word.isalpha() and word.islower() for word in words):
        raise ValueError("Unexpected character in word list")
    return words


def load():
    js = FILE.read_bytes()
    if not js.startswith(START) or not js.endswith(END):
        raise ValueError("Unexpected script format")
    return dictionary(js[len(START):-len(END)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true", help="Fetch the pinned copy of ENABLE1")
    source.add_argument("--file", type=Path, help="Check a local enable1.txt")
    parser.add_argument("--write", action="store_true", help="Rebuild data/enable.js")
    args = parser.parse_args()
    if args.file:
        raw = args.file.read_bytes()
    else:
        request = Request(URL, headers={"User-Agent": "where-silence-falls/1.0"})
        with urlopen(request, timeout=40) as response:
            raw = response.read(2_000_000)
    words = dictionary(raw)
    wrapped = START + raw + END
    if args.write:
        FILE.parent.mkdir(exist_ok=True)
        FILE.write_bytes(wrapped)
    if FILE.read_bytes() != wrapped:
        raise ValueError("Source differs from data/enable.js")
    print(len(words), "words, SHA-256", DIGEST)


if __name__ == "__main__":
    main()
