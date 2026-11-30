"""What works on this computer, for the "What DesMou does" view (USER D216, web/features.js).

GET /api/features: whether this is a packaged build, what the PDF renderer lacks (None when it
is installed; desmou.api.pdf_preview.renderer_missing reads package metadata and files only and
runs nothing), the TeX engines found (the same cached detection as the Documents view), whether
the formula preview and the thesis template are installed, and whether a chat relay address is
built in, and the Navigator's model (D222: 'rules' or the installed model chosen). Nothing here downloads, installs or contacts anything; the answer names no path.
"""
from desmou import packaged
from desmou.api.pdf_preview import renderer_missing
from desmou.community.relay import relay_url


def state(server):
    tex = server.latex.tex_state()
    assets = server.doc_assets.status()
    return {'packaged': packaged(), 'pdf': renderer_missing(), 'tex': list(tex['engines']),
            'katex': bool(assets['katex']['installed']), 'thesis': bool(assets['thesis']['installed']),
            'relay': relay_url() is not None, 'navigator_model': server.navigator_models.selected(),  # D222: 'rules' or the chosen model
            'ocr': ocr_state(server)}  # USER D240: image → LaTeX


def ocr_state(server):
    """'ready', 'setup' (pinned, not installed) or 'unpinned'; reads metadata and files only."""
    state = server.ocr_models.state()
    return 'ready' if state['installed'] and not state['runtime_missing'] else 'setup' if state['pinned'] else 'unpinned'
