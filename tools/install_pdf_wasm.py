"""Explicit installer for pinned public WASM and notices; never runs at startup.

The code is desmou.api.pdf_wasm_install (also run by the PDF viewer's install button, D179)."""
from desmou.api.pdf_wasm_install import BASE, NOTICES, TARGET, atomic, fetch, install  # noqa: F401


def main():
    print('Installed pinned PDFium WASM SHA-256:', install())


if __name__ == '__main__': main()
