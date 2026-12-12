"""Read-only offline audit. Run from any working directory."""
import sys
sys.dont_write_bytecode = True

import unittest
import study
import test_morse


def main():
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_morse)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        return 1
    study.verify()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
