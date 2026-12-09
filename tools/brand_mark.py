"""DesMou's mark and the files it appears in (D421, USER 09/12/2026 22:21: «βελτιωσε ποιοτικά και ασιθητικά το logo να φαίνεται
advanced διαδραστικό όχι κλασικό γραφικό αλλά και διακριτικό»; «το ίδιο παντού»; «να έχει κόκκινο προς ροζ και γαλάζιο προς βαθύ μπλε»).

One mark, written from this one place into every file that shows it, so it is the same everywhere:

    python -m tools.brand_mark --write    # web/brand/desmou/icon.svg, logo-dark.svg, logo-light.svg, wordmark-dark.svg, wordmark-light.svg, intro.svg
    python -m tools.brand_mark --check    # exit 1 when a file is not what this script writes (tests/test_brand_mark.py)

The mark: the d and the m of the name joined as one circuit on a night tile with a faint grid of solder points. The d is drawn in light
blue that deepens to deep blue; the m leaves the d's stem where the d's bowl closes and runs in red that turns to pink; three nodes mark
where the circuit starts, joins and ends. Nothing in it moves by itself. In the application (web/brand.js) the same file is put inline,
and then it answers: under the pointer a pulse of light runs along the circuit and a soft light follows the pointer across the tile, and
while DesMou is working (a job that can be cancelled) the pulse runs slowly; with «reduce motion» none of this moves. As a picture (the
window's icon, the brand board) it is still. The startup animation (intro.svg) draws the same mark once.

The letters of the name and of «Connect. Study. Create.» are outlines kept in tools/brand_glyphs.json (taken unchanged from the files of
D378); only their colours change here. Deterministic: no clock, no randomness.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'web' / 'brand' / 'desmou'
GLYPHS = json.loads((ROOT / 'tools' / 'brand_glyphs.json').read_text(encoding='utf-8'))

# The two gradients the owner asked for, and the tile's night.
SKY, DEEP = '#8FD6F4', '#2D4FD2'        # light blue → deep blue (the d)
RED, PINK = '#EE4A62', '#EE8CC2'        # red → pink (the m)
NIGHT, NIGHT_TOP = '#0C1428', '#16244A'
CREAM, NAVY = '#FFF7E8', '#101E38'
# The same pair, darker, where the name stands on a light surface (contrast against white).
SKY_ON_LIGHT, DEEP_ON_LIGHT = '#3C9FD6', '#2846B8'
RED_ON_LIGHT, PINK_ON_LIGHT = '#D23A52', '#C94A8E'

# The circuit, in the 128 × 128 tile (the d of D378's mark; the m now leaves the stem where the d's bowl closes).
D_PATH = 'M55 32V82H40C27 82 20 73 20 62S28 42 40 42 55 50 55 62'
M_PATH = 'M55 62C55 49 61 43 70 43S85 50 85 62V82M85 62C85 49 91 43 100 43S115 50 115 62V82'
NODES = (('dm-node dm-start', 55, 32, SKY), ('dm-node dm-hub', 55, 62, CREAM), ('dm-node dm-end-node', 115, 82, PINK))

# The application's interaction, scoped to .dm-mark. The page's policy allows only its own stylesheets (style-src 'self'), so these rules
# live in web/brand.css, between the two marker lines below, written there by this script; the file itself carries no style and is still.
CSS = ROOT / 'web' / 'brand.css'
CSS_BEGIN = '/* D421: the mark\'s interaction, written by python -m tools.brand_mark --write (do not edit by hand) */'
CSS_END = '/* end of the mark\'s interaction */'
MARK_STYLE = """
.dm-mark .dm-pulse{fill:none;stroke-dasharray:.14 3;stroke-dashoffset:.14;opacity:0}
.dm-mark .dm-sheen{opacity:var(--dm-o,0);transform:translate(var(--dm-x,0px),var(--dm-y,0px));transition:opacity .35s ease}
.dm-mark .dm-node{transition:stroke-width .25s ease}
.dm-mark.dm-live:hover .dm-pulse,.dm-mark.dm-busy .dm-pulse{animation:dm-run 1.8s cubic-bezier(.45,0,.25,1) infinite}
.dm-mark.dm-busy .dm-pulse{animation-duration:2.6s}
.dm-mark.dm-live:hover .dm-pulse-m,.dm-mark.dm-busy .dm-pulse-m{animation-delay:.6s}
.dm-mark.dm-live:hover .dm-node{stroke-width:2.6}
@keyframes dm-run{0%{stroke-dashoffset:.14;opacity:0}12%{opacity:1}78%{opacity:1}100%{stroke-dashoffset:-1;opacity:0}}
@media (prefers-reduced-motion:reduce){.dm-mark .dm-pulse{animation:none!important;opacity:0!important}.dm-mark *{transition:none!important}}
"""

INTRO_STYLE = """
.dm-icon{animation:dm-enter .45s cubic-bezier(.16,1,.3,1) both;transform-origin:112px 137px}
.dm-d,.dm-m{stroke-dasharray:1;animation:dm-trace .55s .12s ease-out both}
.dm-m{animation-delay:.36s}
.dm-glow{animation:dm-fade .5s .55s both}
.dm-node{animation:dm-pop .3s .7s cubic-bezier(.16,1,.3,1) both;transform-box:fill-box;transform-origin:center}
.dm-pulse{fill:none;stroke-dasharray:.14 3;stroke-dashoffset:.14;opacity:0;animation:dm-run .8s .85s cubic-bezier(.45,0,.25,1) both}
.dm-pulse-m{animation-delay:1.1s}
.dm-word{animation:dm-rise .66s .35s cubic-bezier(.16,1,.3,1) both}
.dm-trace{stroke-dasharray:1;animation:dm-trace .66s .93s ease-out both}
.dm-end{animation:dm-fade .28s 1.48s both}
.dm-tag{animation:dm-rise .48s 1.28s cubic-bezier(.16,1,.3,1) both}
@keyframes dm-trace{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes dm-enter{from{opacity:0;transform:scale(.88)}to{opacity:1;transform:scale(1)}}
@keyframes dm-rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
@keyframes dm-fade{from{opacity:0}to{opacity:1}}
@keyframes dm-pop{from{opacity:0;transform:scale(.3)}to{opacity:1;transform:scale(1)}}
@keyframes dm-run{0%{stroke-dashoffset:.14;opacity:0}12%{opacity:1}78%{opacity:1}100%{stroke-dashoffset:-1;opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;stroke-dashoffset:0!important}.dm-pulse{opacity:0!important}}
"""


def mark_defs():
    """The mark's gradients, grid and clip; the same ids in every file."""
    return (
        '<linearGradient id="dm-bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>\n'
        '<linearGradient id="dm-rim" x1="0" y1="0" x2="1" y2="1"><stop stop-color="%s" stop-opacity=".34"/><stop offset=".5" stop-color="#FFFFFF" stop-opacity=".04"/><stop offset="1" stop-color="%s" stop-opacity=".3"/></linearGradient>\n'
        '<linearGradient id="dm-blue" gradientUnits="userSpaceOnUse" x1="55" y1="30" x2="22" y2="84"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>\n'
        '<linearGradient id="dm-red" gradientUnits="userSpaceOnUse" x1="55" y1="62" x2="117" y2="62"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>\n'
        '<radialGradient id="dm-light"><stop stop-color="#FFFFFF" stop-opacity=".13"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>\n'
        '<pattern id="dm-grid" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r=".75" fill="#A9C2F0" fill-opacity=".08"/></pattern>\n'
        '<clipPath id="dm-clip"><rect x="3" y="3" width="122" height="122" rx="30"/></clipPath>\n'
        '<filter id="dm-soft" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="2.6"/></filter>'
    ) % (NIGHT_TOP, NIGHT, SKY, PINK, SKY, DEEP, RED, PINK)


def mark_body():
    """The mark itself, in the 128 × 128 tile: identical in every file (tests/test_brand_mark.py)."""
    nodes = ''.join('\n  <circle class="%s" cx="%d" cy="%d" r="4.2" fill="%s" stroke="%s" stroke-width="2"/>'
                    % (cls, x, y, NIGHT if 'hub' not in cls else CREAM, colour if 'hub' not in cls else NIGHT) for cls, x, y, colour in NODES)
    return (
        '<rect x="3" y="3" width="122" height="122" rx="30" fill="url(#dm-bg)"/>\n'
        '<rect x="3" y="3" width="122" height="122" rx="30" fill="url(#dm-grid)"/>\n'
        '<g clip-path="url(#dm-clip)"><circle class="dm-sheen" cx="64" cy="64" r="60" fill="url(#dm-light)" opacity="0"/></g>\n'
        '<rect x="3.75" y="3.75" width="120.5" height="120.5" rx="29.25" fill="none" stroke="url(#dm-rim)" stroke-width="1.5"/>\n'
        '<g transform="translate(-3 3)" fill="none" stroke-linecap="round" stroke-linejoin="round">\n'
        '  <g class="dm-glow" stroke-width="8" stroke-opacity=".32" filter="url(#dm-soft)"><path d="%s" stroke="url(#dm-red)"/><path d="%s" stroke="url(#dm-blue)"/></g>\n'
        '  <path class="dm-m" pathLength="1" d="%s" stroke="url(#dm-red)" stroke-width="7.6"/>\n'
        '  <path class="dm-d" pathLength="1" d="%s" stroke="url(#dm-blue)" stroke-width="7.6"/>\n'
        '  <path class="dm-pulse" pathLength="1" d="%s" stroke="#EAFBFF" stroke-opacity=".8" stroke-width="2.2" stroke-dasharray=".14 3" stroke-dashoffset=".14" opacity="0"/>\n'
        '  <path class="dm-pulse dm-pulse-m" pathLength="1" d="%s" stroke="#FFF0F7" stroke-opacity=".8" stroke-width="2.2" stroke-dasharray=".14 3" stroke-dashoffset=".14" opacity="0"/>%s\n'
        '</g>'
    ) % (M_PATH, D_PATH, M_PATH, D_PATH, D_PATH, M_PATH, nodes)


def glyph_defs():
    des = ''.join('<path d="%s"/>' % p for p in GLYPHS['des'])
    mou = ''.join('<path d="%s"/>' % p for p in GLYPHS['mou'])
    return '<g id="dm-des">%s</g><g id="dm-mou">%s</g>' % (des, mou)


def word_defs(dark):
    """The m of «Mou» takes the mark's red-to-pink; on a light surface the darker pair keeps its contrast."""
    a, b = (RED, PINK) if dark else (RED_ON_LIGHT, PINK_ON_LIGHT)
    return '<linearGradient id="dm-mou-fill" gradientUnits="userSpaceOnUse" x1="277" y1="0" x2="545" y2="0"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (a, b)


def trace_defs(dark):
    a, b = (SKY, DEEP) if dark else (SKY_ON_LIGHT, DEEP_ON_LIGHT)
    return '<linearGradient id="dm-under" gradientUnits="userSpaceOnUse" x1="31" y1="0" x2="560" y2="0"><stop stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (a, b)


def word(dark):
    shade, des, edge = ('#071525', CREAM, '#0A1730') if dark else ('#D5DCEB', NAVY, '#FFF7E8')
    return (
        '<g class="dm-word">\n'
        '  <g transform="translate(3 5)" fill="%s" stroke="%s" stroke-width="9" stroke-linejoin="round"><use href="#dm-des"/><use href="#dm-mou"/></g>\n'
        '  <g class="dm-des" fill="%s" stroke="%s" stroke-width="2.2" stroke-linejoin="round"><use href="#dm-des"/></g>\n'
        '  <g class="dm-mou" fill="url(#dm-mou-fill)" stroke="%s" stroke-width="2.2" stroke-linejoin="round"><use href="#dm-mou"/></g>\n'
        '</g>'
    ) % (shade, shade, des, edge, edge)


def tagline(dark):
    end = PINK if dark else PINK_ON_LIGHT
    paths = ''.join('<path d="%s"/>' % p for p in GLYPHS['tagline'])
    return (
        '  <path class="dm-trace" pathLength="1" d="M31 155C137 153 261 153 386 149L465 137H552" fill="none" stroke="url(#dm-under)" stroke-width="4.5" stroke-linecap="round"/>\n'
        '  <circle class="dm-end" cx="560" cy="137" r="4.5" fill="%s"/>\n'
        '  <g class="dm-tag" fill="%s">%s</g>'
    ) % (end, CREAM if dark else NAVY, paths)


HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" role="img" aria-labelledby="dm-title dm-desc"%s>\n<title id="dm-title">%s</title><desc id="dm-desc">%s</desc>\n'
LOCKUP_DESC = 'The d and m of DesMou joined as one circuit, light blue to deep blue and red to pink, with the name and «Connect. Study. Create.».'


def icon():
    return (HEAD % ('0 0 128 128', ' class="dm-mark"', 'DesMou', 'The d and m of DesMou joined as one circuit on a night tile: light blue to deep blue, red to pink.')
            + '<defs>\n' + mark_defs() + '\n</defs>\n' + mark_body() + '\n</svg>\n')


def lockup(dark, intro=False):
    style = '<style>' + INTRO_STYLE + '</style>\n' if intro else ''
    return (HEAD % ('0 0 850 280', '', 'DesMou — Connect. Study. Create.', LOCKUP_DESC)
            + '<defs>\n' + mark_defs() + '\n' + word_defs(dark) + '\n' + trace_defs(dark) + '\n' + glyph_defs() + '\n</defs>\n' + style
            + '<g class="dm-icon"><g transform="translate(43 58) scale(1.23)">\n' + mark_body() + '\n</g></g>\n'
            + '<g transform="translate(225 35)">\n' + word(dark) + '\n' + tagline(dark) + '\n</g>\n</svg>\n')


def wordmark(dark):
    return (HEAD % ('0 0 610 150', '', 'DesMou', 'Two-tone wordmark of DesMou: the «Mou» in red to pink.')
            + '<defs>' + word_defs(dark) + glyph_defs() + '</defs>\n\n' + word(dark) + '\n</svg>\n')


def files():
    return {
        'icon.svg': icon(),
        'logo-dark.svg': lockup(True),
        'logo-light.svg': lockup(False),
        'intro.svg': lockup(True, intro=True),
        'wordmark-dark.svg': wordmark(True),
        'wordmark-light.svg': wordmark(False),
    }


def css_with_style(text):
    """web/brand.css with the block of the mark's interaction in it (appended once, replaced after)."""
    block = CSS_BEGIN + MARK_STYLE + CSS_END + '\n'
    if CSS_BEGIN in text and CSS_END in text:
        head, rest = text.split(CSS_BEGIN, 1)
        return head + block + rest.split(CSS_END, 1)[1].lstrip('\n')
    return text.rstrip('\n') + '\n' + block


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    a = p.parse_args(argv)
    stale = []
    for name, text in files().items():
        path = OUT / name
        if a.write:
            path.write_text(text, encoding='utf-8', newline='\n')
        elif not path.exists() or path.read_text(encoding='utf-8') != text:
            stale.append(name)
    css = CSS.read_text(encoding='utf-8')
    if a.write:
        CSS.write_text(css_with_style(css), encoding='utf-8', newline='\n')
    elif css_with_style(css) != css:
        stale.append('../brand.css')
    if stale:
        print('not up to date (python -m tools.brand_mark --write): ' + ', '.join(stale))
        return 1
    print('brand mark: %d files %s' % (len(files()), 'written' if a.write else 'up to date'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
