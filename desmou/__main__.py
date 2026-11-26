"""Offline bootstrap CLI; GUI startup is intentionally deferred to T002."""
import argparse

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(description="DesMou — Open Engineering Workspace")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--lang", choices=("en", "el"), default="en")
    args = parser.parse_args(argv)
    message = {
        "en": "Repository baseline; desktop GUI is planned for T002.",
        "el": "Αρχική βάση αποθετηρίου· το γραφικό περιβάλλον προβλέπεται στο T002.",
    }[args.lang]
    print(f"DesMou {__version__}: {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
