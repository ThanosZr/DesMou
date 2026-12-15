"""Explicit live check for the optional video. Use only a temporary public cache."""
from pathlib import Path
import tempfile

from desmou.api.flight_http import FlightCache, NAME, SHA256, SIZE


def main():
    with tempfile.TemporaryDirectory() as tmp:
        cache = FlightCache(Path(tmp).resolve())
        if cache.installed() or not cache.install() or not cache.installed():
            raise RuntimeError('video installation failed')
        print(NAME, SIZE, SHA256)


if __name__ == '__main__':
    main()
