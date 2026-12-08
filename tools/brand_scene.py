"""The startup picture's scene, «Miami Beach at dusk» (D378, redrawn in D385): Ocean Drive's art-deco hotels in neon, the sun going down between
them, palms, street lamps, a car crossing on the wet street that mirrors the sky. An original picture in the identity's mint and gold with the
dusk's violet and pink; no logo, sign text, character, vehicle or artwork of any game or film.

    python -m tools.brand_scene --write     # writes web/brand/desmou/scene-miami.svg, scene-miami-still.svg and the four hero-miami-*.svg files
    python -m tools.brand_scene --check     # exit 1 when the files are not what this script writes (tests/test_brand_scene.py)

The two files are the same picture: the first plays once in about 1.8 s (CSS inside the SVG, as an <img> shows it), the second is its last frame
with no motion at all, for «reduce motion» (an <img> does not see that setting, web/brand.js picks the file). Deterministic: a fixed seed.

D390 (the home page's hero): the same scene again, as a living picture that loops instead of playing once, in four more files written by this script
(`hero-miami-sky.svg`, `-city.svg`, `-street.svg`: three layers the page moves against each other, and `hero-miami-still.svg`: the same picture with no
motion, for «reduce motion», for the static home and as the first frame under the layers). The scene is moved 330 units to the right so that the sun sits
beside the hero's text card, not behind it; the left is filled with more hotels and a palm. Nothing in a layer waits for anything: the first frame is the
still picture, then the stars twinkle, a few windows go dark and come back, the searchlights sweep, the palms sway, the street's reflections shimmer, a
shooting star crosses now and then and the car passes every 25 s. Every motion is CSS inside the SVG (no script, no filter), off under «reduce motion».
"""
import argparse
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'web' / 'brand' / 'desmou'
W, H = 1600, 900
STREET = 700          # where the hotels stand and the sky ends
MINT, GOLD, CREAM, PINK = '#46E6D0', '#FFD184', '#FFF7E8', '#FF5FA8'
HOTEL, HOTEL_SIDE, NIGHT = '#1B1036', '#140B29', '#0D0820'

STYLE = """
.star{fill:#FFF7E8;animation:in .8s var(--d) both}
.sun{animation:rise 1.3s .05s cubic-bezier(.16,1,.3,1) both}
.glow{animation:in 1s .1s both}
.far{animation:in .6s .3s both}
.fill{animation:in .45s var(--d) both}
.neon{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;animation:draw .75s var(--d) ease-out both}
.blur{stroke-width:9;opacity:.25}
.win{animation:in .35s var(--d) both}
.sign{animation:in .3s var(--d) both}
.beam{animation:in .7s .45s both,sweep 1.7s .25s ease-in-out both}
.lamp,.refl{animation:in .6s var(--d) both}
.palm{animation:in .45s var(--d) both,sway 1.4s var(--d) cubic-bezier(.16,1,.3,1) both}
.car{animation:drive 1.75s linear both}
@keyframes in{from{opacity:0}to{opacity:1}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes rise{from{transform:translateY(170px)}to{transform:none}}
@keyframes sweep{from{transform:rotate(-10deg)}to{transform:rotate(6deg)}}
@keyframes sway{from{transform:rotate(-3deg)}to{transform:none}}
@keyframes drive{from{transform:translateX(-420px)}to{transform:translateX(1900px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;stroke-dashoffset:0!important}}
"""
HERO_DX = 330          # how far the hero's picture is moved right (the sun is then at x=1130 of 1600)
# The hero's loops move in steps, not continuously: a layer is an <img> of an SVG, and the browser paints the whole picture again at every instant when any
# element in it has changed (measured, docs/DESMOU_OPTIMIZATION_02.md OPT-061). Fifty loops with their own phases changed it at every frame (60 times a second);
# on one grid they change it 10 times a second (20 where the haze drifts). The steps are fine enough not to be seen (an opacity of .25 to 1 in 40 steps, a palm's
# 2.6 degrees in 50), and the car, which crosses 550 px a second, is not stepped at all: it is smooth for the four seconds it is on the picture.
HERO_FADE_HZ = 10   # glows, twinkles, reflections, lamps, sways, beams, the sun: every loop's durations and delays are multiples of 1/10 s
HERO_MOVE_HZ = 20   # the haze that drifts across the sky (a multiple of the first, so its ticks include the others')


def sec(x):
    """A duration as a short decimal (the grids give whole hundredths)."""
    return ('%.2f' % x).rstrip('0').rstrip('.') + 's'


HERO_STYLE = """
.star{fill:#FFF7E8}
.neon{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.blur{stroke-width:9;opacity:.25}
.tw{animation:tw 4s ease-in-out infinite}
.win.tw{animation-name:wtog;animation-timing-function:step-end}
.br{animation:br 6s ease-in-out infinite alternate}
.beam{animation:sweep 11s ease-in-out infinite alternate}
.sun{animation:breathe 9s steps(90) infinite alternate;transform-origin:800px 700px}
.wisp{animation:drift 90s linear infinite}
.shoot{opacity:0;animation:shoot 20s infinite}
.sh{animation:shim 5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
.lamp{animation:lamp 6s ease-in-out infinite alternate}
.palm{animation:sway 6s ease-in-out infinite alternate}
.car{animation:drive 25s linear infinite}
@keyframes tw{50%{opacity:.25}}
@keyframes wtog{0%,58%{opacity:1}62%,100%{opacity:.12}}
@keyframes br{from{opacity:.16}to{opacity:.38}}
@keyframes sweep{from{transform:rotate(-9deg)}to{transform:rotate(7deg)}}
@keyframes breathe{from{transform:scale(1)}to{transform:scale(1.025)}}
@keyframes drift{from{transform:translateX(-500px)}to{transform:translateX(1700px)}}
@keyframes shoot{0%,90%{opacity:0;transform:translate(0,0);animation-timing-function:step-end}91%{opacity:1;animation-timing-function:steps(24)}97%{opacity:0;transform:translate(340px,190px);animation-timing-function:step-end}100%{opacity:0}}
@keyframes shim{from{opacity:.55;transform:scaleX(.94)}to{opacity:1;transform:scaleX(1.05)}}
@keyframes lamp{from{opacity:.78}to{opacity:1}}
@keyframes sway{from{transform:rotate(-1.3deg)}to{transform:rotate(1.3deg)}}
@keyframes drive{0%{transform:translateX(-420px)}16%,100%{transform:translateX(1900px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
HERO_STILL_STYLE = """
.star{fill:#FFF7E8}
.neon{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.blur{stroke-width:9;opacity:.25}
"""
STILL_STYLE = """
.star{fill:#FFF7E8}
.neon{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.blur{stroke-width:9;opacity:.25}
"""


def f(x):
    return ('%.1f' % x).rstrip('0').rstrip('.')


class Scene:
    def __init__(self, still, hero=False):
        self.still, self.hero, self.parts, self.rng = still, hero, [], random.Random(20261207)
        self.loops = hero and not still                 # the hero's looping motion (never in a still picture)
        self.dx = HERO_DX if hero else 0                # the hero's picture is moved right
        self.hr = random.Random(20261208)               # the hero's own random numbers: the intro's sequence above is never touched, and a hero still draws the same ones as the moving one

    def loop(self, lo, hi, neutral=None, extra='', iv=1, hz=HERO_FADE_HZ, switch=False):
        """The style of one looping element: its own duration and a negative delay, so that the loop is already running when the picture is shown.
        `neutral` (an alternating motion that rests at its middle) starts it at rest, as the still picture shows it. The loop moves in steps of a grid
        (see HERO_FADE_HZ): the duration is a whole number of steps (`iv` is the number of keyframe intervals of one cycle), the delay a whole number of
        ticks, so every loop of a layer ticks on the same instants and the layer is painted only then. `switch`: no steps, a jump (a window's light)."""
        unit = iv / hz
        d = max(1, round(self.hr.uniform(lo, hi) / unit)) * unit
        delay = round((d * neutral if neutral is not None else self.hr.uniform(0, d)) * hz) / hz
        timing = 'step-end' if switch else 'steps(%d)' % round(d * hz / iv)
        return ' style="animation-duration:%s;animation-delay:-%s;animation-timing-function:%s%s"' % (sec(d), sec(delay), timing, extra) if self.loops else ''

    def add(self, s):
        self.parts.append(s)

    def d(self, seconds):
        """The animation delay attribute (nothing in the still picture)."""
        return '' if self.still or self.hero else ' style="--d:%.2fs"' % seconds

    def neon(self, path, colour, delay, width=None):
        w = '' if width is None else ' stroke-width="%s"' % f(width)
        dash = '' if self.still or self.hero else ' pathLength="1"'
        if self.hero:
            self.add('<path class="neon blur%s"%s stroke="%s" d="%s"%s/>' % (' br' if self.loops else '', self.loop(4, 9), colour, path, w))
            self.add('<path class="neon" stroke="%s" d="%s"%s/>' % (colour, path, w))
            return
        self.add('<path class="neon blur"%s%s stroke="%s" d="%s"%s/>' % (self.d(delay), dash, colour, path, w))
        self.add('<path class="neon"%s%s stroke="%s" d="%s"%s/>' % (self.d(delay), dash, colour, path, w))


def defs():
    return """<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#0A0F2A"/><stop offset=".28" stop-color="#1A1847"/><stop offset=".5" stop-color="#3A1E62"/><stop offset=".68" stop-color="#7B2C7E"/><stop offset=".84" stop-color="#D2497F"/><stop offset=".94" stop-color="#FF8A5C"/><stop offset="1" stop-color="#FFC478"/></linearGradient>
<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#FFF1B8"/><stop offset=".45" stop-color="#FFC46B"/><stop offset="1" stop-color="#FF5F8A"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop stop-color="#FFB06B" stop-opacity=".55"/><stop offset=".5" stop-color="#FF5FA8" stop-opacity=".18"/><stop offset="1" stop-color="#FF5FA8" stop-opacity="0"/></radialGradient>
<linearGradient id="street" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#24123F"/><stop offset=".35" stop-color="#170C2E"/><stop offset="1" stop-color="#0B0618"/></linearGradient>
<linearGradient id="refl" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#FFC46B" stop-opacity=".85"/><stop offset="1" stop-color="#FF5F8A" stop-opacity="0"/></linearGradient>
<linearGradient id="reflM" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#46E6D0" stop-opacity=".5"/><stop offset="1" stop-color="#46E6D0" stop-opacity="0"/></linearGradient>
<linearGradient id="reflP" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#FF5FA8" stop-opacity=".5"/><stop offset="1" stop-color="#FF5FA8" stop-opacity="0"/></linearGradient>
<linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#CFF7F0" stop-opacity=".2"/><stop offset="1" stop-color="#CFF7F0" stop-opacity="0"/></linearGradient>
<linearGradient id="head" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#FFF7E8" stop-opacity=".55"/><stop offset="1" stop-color="#FFF7E8" stop-opacity="0"/></linearGradient>
<radialGradient id="lamp" cx=".5" cy=".5" r=".5"><stop stop-color="#FFD184" stop-opacity=".6"/><stop offset=".45" stop-color="#FFD184" stop-opacity=".16"/><stop offset="1" stop-color="#FFD184" stop-opacity="0"/></radialGradient>
<clipPath id="above"><rect width="1600" height="700"/></clipPath>
<mask id="slits"><rect width="1600" height="900" fill="#fff"/>%s</mask>
<path id="frond" d="M0 0C30-38 92-50 142-12C152-4 150 3 141-1C96-26 40-21 0 0Z"/>
</defs>""" % ''.join('<rect x="560" y="%d" width="480" height="%d" fill="#000"/>' % (y, h) for y, h in ((600, 4), (622, 6), (643, 8), (664, 10), (686, 12)))


def sky(s):
    s.add('<rect width="1600" height="700" fill="url(#sky)"/>')
    for i in range(44):  # stars only where the sky is dark: above the logo's line and to its sides
        x, y = s.rng.uniform(20, 1580), s.rng.uniform(12, 300)
        r = s.rng.choice((1.1, 1.4, 1.8))
        op = '%.2f' % (s.rng.uniform(.45, .9) * (1 - y / 420))
        delay = s.d(s.rng.uniform(0, .9))
        s.add('<circle class="%s"%s cx="%s" cy="%s" r="%s" opacity="%s"/>' % ('star tw' if s.loops else 'star', s.loop(2.5, 6, iv=2) if s.hero else delay, f(x), f(y), f(r), op))
    if s.hero:
        wisps(s)
    # two searchlights from behind the hotels
    for x, lean in (HERO_BEAMS if s.hero else ((300, -1), (1300, 1))):
        top = x + lean * 170
        if s.hero:
            cls = ' class="beam"' + s.loop(9, 14, .54, ';transform-origin:%dpx 470px' % x)
        else:
            cls = '' if s.still else ' class="beam" style="transform-origin:%dpx 470px"' % x
        s.add('<path%s d="M%d 470L%d -60L%d -60Z" fill="url(#beam)"/>' % (cls, x, top - 60, top + 60))
    if s.hero:  # the sun and its glow stay in the scene's own coordinates (the slits of the mask are drawn in them), the group is moved
        s.add('<g transform="translate(%d 0)">' % s.dx)
    s.add('<ellipse class="glow" cx="800" cy="700" rx="620" ry="300" fill="url(#glow)" clip-path="url(#above)"/>')
    s.add('<g clip-path="url(#above)"><g class="sun"><circle cx="800" cy="700" r="215" fill="url(#sun)" mask="url(#slits)"/></g></g>')
    if s.hero:
        s.add('</g>')
        if s.loops:  # a shooting star, once in 19 s, the first after about 8 s
            s.add('<defs><linearGradient id="tail" x1="1" y1="0" x2="0" y2="0"><stop stop-color="#FFF7E8"/><stop offset="1" stop-color="#FFF7E8" stop-opacity="0"/></linearGradient></defs>')
            s.add('<g class="shoot" style="animation-delay:-9s"><path d="M470 96L350 30" stroke="url(#tail)" stroke-width="2.4" stroke-linecap="round" fill="none"/><circle cx="470" cy="96" r="2.4" fill="#FFF7E8"/></g>')


HERO_BEAMS = ((560, -1), (1480, 1))


def wisps(s):
    """Thin bands of warm haze that drift across the dusk: soft ellipses (the glow's gradient), no filter."""
    for cx, cy, rx, ry, op in ((250, 585, 380, 22, .55), (900, 520, 300, 16, .4), (1300, 600, 420, 24, .5)):
        style = s.loop(70, 120, hz=HERO_MOVE_HZ)
        s.add('<ellipse class="wisp"%s cx="%d" cy="%d" rx="%d" ry="%d" fill="url(#glow)" opacity="%s"/>' % (style, cx, cy, rx, ry, op))


def far_city(s, x0=470, x1=1130, gap=(700, 900)):
    """A low skyline across the bay, behind and in front of the sun: violet silhouettes."""
    x, out = x0, []
    rng = random.Random(7)
    while x < x1:
        w = rng.choice((22, 28, 34, 40))
        h = rng.choice((26, 34, 44, 58, 72)) if not gap[0] < x < gap[1] else rng.choice((18, 24, 30))
        out.append('M%d 700V%dH%dV700Z' % (x, 700 - h, x + w))
        x += w + rng.choice((0, 4, 8))
    s.add('<path class="far" fill="#4A2367" opacity=".85" d="%s"/>' % ''.join(out))


def windows(s, x0, x1, top, bottom, step=(26, 30), kind='rect', delay=0, lit=.62):
    """A grid of windows with the eyebrow ledge over each row (the art-deco «eyebrows»)."""
    rng = s.rng
    sx, sy = step
    cols = max(1, int((x1 - x0 - 16) // sx))
    left = x0 + (x1 - x0 - (cols - 1) * sx) / 2
    y = top
    while y + 14 < bottom:
        for c in range(cols):
            cx = left + c * sx
            if rng.random() > lit:
                colour, op = '#2A1C4A', 1
            else:
                colour, op = rng.choice((GOLD, GOLD, GOLD, CREAM, MINT, PINK)), 1
            dd = delay + .35 + rng.uniform(0, .6)
            cls, st = 'win', s.d(dd)
            if s.hero:  # a sixth of the windows go dark for a while and come back, each at its own pace
                pick, own = s.hr.random() < .16, s.loop(9, 28, switch=True)
                if pick and s.loops:
                    cls, st = 'win tw', own
            if kind == 'round':
                s.add('<circle class="%s"%s cx="%s" cy="%s" r="5.5" fill="%s"/>' % (cls, st, f(cx), f(y + 6), colour))
            else:
                s.add('<rect class="%s"%s x="%s" y="%s" width="10" height="13" rx="1.5" fill="%s" opacity="%s"/>' % (cls, st, f(cx - 5), f(y), colour, op))
        s.add('<rect class="fill"%s x="%s" y="%s" width="%s" height="3" rx="1.5" fill="#2E1D52"/>' % (s.d(delay + .3), f(left - 9), f(y - 6), f((cols - 1) * sx + 18)))
        y += sy


def hotel(s, outline, fill_path, colour, delay, win, sign=None, extra=()):
    s.add('<path class="fill"%s fill="%s" d="%s"/>' % (s.d(delay + .35), HOTEL, fill_path))
    s.neon(outline, colour, delay)
    for path, c in extra:
        s.neon(path, c, delay + .15)
    windows(s, *win, delay=delay)
    if sign:  # an art-deco finial: a mast with three rings and a diamond on top (no sign, no letters)
        x, base, top, c = sign
        s.neon('M%d %dV%d' % (x, base, top + 14), c, delay + .55)
        for i, r in enumerate((11, 8, 5)):
            y = base - 18 - i * (base - top - 40) / 3
            s.neon('M%s %sH%s' % (f(x - r), f(y), f(x + r)), c, delay + .7 + i * .06, width=3)
        s.neon('M%d %dL%d %dL%d %dL%d %dZ' % (x, top, x + 7, top + 10, x, top + 20, x - 7, top + 10), GOLD, delay + .9, width=2.2)


def hotels(s):
    # left: a stepped tower, a tall one with a spire and a blade sign, a streamline one with a rounded corner
    hotel(s, 'M40 700V470H62V448H96V426H156V448H190V470H212V700', 'M40 700V470H62V448H96V426H156V448H190V470H212V700Z', MINT, .18,
          (46, 206, 494, 690, (26, 30)), extra=(('M126 426V392', MINT),))
    hotel(s, 'M232 700V392Q232 376 248 376H352Q368 376 368 392V700', 'M232 700V392Q232 376 248 376H352Q368 376 368 392V700Z', PINK, .28,
          (240, 360, 412, 690, (26, 30), 'round'), sign=(300, 376, 262, MINT))
    hotel(s, 'M386 700V512Q386 476 422 476H556V700', 'M386 700V512Q386 476 422 476H556V700Z', MINT, .38,
          (392, 552, 506, 690, (24, 30)), extra=(('M394 540H548M394 600H548', PINK),))
    # right: a streamline one, a ziggurat with a fin, a wide one with a stepped crown
    hotel(s, 'M1044 700V476H1178Q1214 476 1214 512V700', 'M1044 700V476H1178Q1214 476 1214 512V700Z', PINK, .32,
          (1050, 1208, 506, 690, (24, 30)), extra=(('M1052 540H1206M1052 600H1206', MINT),))
    hotel(s, 'M1232 700V420H1252V396H1272V372H1328V396H1348V420H1368V700', 'M1232 700V420H1252V396H1272V372H1328V396H1348V420H1368V700Z', MINT, .22,
          (1238, 1362, 446, 690, (26, 30), 'round'), sign=(1300, 372, 270, PINK))
    if not s.hero:  # the hero's picture is moved right: this one would be out of it
        hotel(s, 'M1386 700V472H1406V452H1544V472H1564V700', 'M1386 700V472H1406V452H1544V472H1564V700Z', PINK, .42,
              (1392, 1558, 494, 690, (26, 30)))


def street(s):
    s.add('<rect y="700" width="1600" height="200" fill="url(#street)"/>')
    s.add('<rect y="700" width="1600" height="26" fill="#1E1038"/>')  # the sidewalk
    s.neon('M0 726H1600', MINT, .4, width=2)
    if s.hero:  # the reflections move with the picture; the shimmer is each streak's own
        s.add('<g transform="translate(%d 0)">' % s.dx)
    # the wet street mirrors the sun and the neon
    s.add('<path class="refl"%s fill="url(#refl)" d="M640 728H960L900 900H700Z" opacity=".55"/>' % s.d(.5))
    for i, (y, w, op) in enumerate(((744, 300, .8), (762, 250, .7), (784, 330, .6), (810, 210, .5), (840, 280, .4), (872, 170, .3))):
        s.add('<rect class="%s"%s x="%s" y="%d" width="%d" height="%d" rx="3" fill="%s" opacity="%s"/>' % (
            'refl sh' if s.loops else 'refl', s.loop(3.5, 7, .55) if s.hero else s.d(.6 + i * .06), f(800 - w / 2), y, w, 4 + i, GOLD if i % 3 else '#FF8A7A', op))
    rng = random.Random(11)
    for x0, x1, grad in ((40, 212, 'reflM'), (232, 368, 'reflP'), (386, 556, 'reflM'), (1044, 1214, 'reflP'), (1232, 1368, 'reflM'), (1386, 1564, 'reflP')):
        if s.hero and x0 > 1300 and x1 > 1500:  # that building is not in the hero's picture
            continue
        streaks = [x0, x1] + [rng.uniform(x0 + 14, x1 - 14) for _ in range(3)]  # the neon edges, and a few lit windows
        for i, x in enumerate(streaks):
            w, h = (5, rng.uniform(90, 140)) if i < 2 else (rng.uniform(4, 9), rng.uniform(40, 90))
            s.add('<rect class="%s"%s x="%s" y="730" width="%s" height="%s" rx="2" fill="url(#%s)" opacity="%s"/>' % (
                'refl sh' if s.loops else 'refl', s.loop(4, 8, .55) if s.hero else s.d(.8 + i * .05), f(x - w / 2), f(w), f(h), grad, '.75' if i < 2 else '.5'))
    if s.hero:
        s.add('</g>')
    # lane marks
    s.add('<path class="refl"%s d="%s" stroke="#3B2A5E" stroke-width="4" stroke-linecap="round"/>' % (
        s.d(.3), ''.join('M%d 812H%d' % (x, x + 60) for x in range(30, 1600, 140))))


def lamps(s, xs=(180, 600, 1000, 1420)):
    for i, x in enumerate(xs):
        s.add('<g class="lamp"%s><circle cx="%d" cy="642" r="60" fill="url(#lamp)"/><path d="M%d 726V646Q%d 634 %d 634" fill="none" stroke="#0B0618" stroke-width="5" stroke-linecap="round"/><circle cx="%d" cy="634" r="5.5" fill="#FFF7E8"/></g>'
              % (s.loop(4, 8) if s.hero else s.d(.55 + i * .1), x, x - 16, x - 16, x, x))


def palm(s, foot, crown, scale, width, delay, flip=False):
    cls = 'palm' if not s.still else 'palm-still'
    origin = '' if s.still else ';transform-origin:%dpx %dpx' % foot
    style = '' if s.still else ' style="--d:%.2fs%s"' % (delay, origin)
    if s.hero:  # a slow sway that never stops, each palm at its own pace, starting at rest
        style = s.loop(5, 8, .5, ';transform-origin:%dpx %dpx' % foot)
    fx, fy = foot
    cx, cy = crown
    mid = (fx + (cx - fx) * .3, fy - (fy - cy) * .55)
    fronds = ''.join('<use href="#frond" transform="%srotate(%d) scale(%s)"/>' % (m, a, k)
                     for m in ('', 'scale(-1 1) ') for a, k in ((-78, .82), (-48, 1), (-14, 1.05), (20, 1), (52, .9), (84, .7)))
    sx = -scale if flip else scale
    s.add('<g class="%s"%s><path d="M%d %dQ%s %s %d %d" fill="none" stroke="#0B0618" stroke-width="%d" stroke-linecap="round"/>'
          '<g transform="translate(%d %d) scale(%s %s)" fill="#0B0618">%s<circle r="9"/></g></g>'
          % (cls, style, fx, fy, f(mid[0]), f(mid[1]), cx, cy, width, cx, cy, f(sx), f(scale), fronds))


def car(s):
    # D391 (USER 08/12 18:03: «το αμάξι πάει ανάποδα»): the car drives to the right, so its front is the right: a long low bonnet and a raked
    # windscreen on the right, the cabin towards the rear, a short tail with a small spoiler on the left, the lamp and its beam on the right, the
    # tail lamp and the streak behind it on the left. (Before, the cabin sat to the right of a long sloping left end: it read as a car facing left
    # that drove backwards, whatever its lamps said.)
    body = ('<g transform="translate(0 790)">'
            '<path d="M214 40L460 14V70L214 48Z" fill="url(#head)"/>'
            '<path d="M-60 36H6" stroke="#FF5FA8" stroke-width="4" stroke-linecap="round" opacity=".7"/>'
            '<path d="M4 50V40Q4 34 11 33L38 31L70 12Q74 9 82 9H112Q118 9 124 12L164 28L202 32Q214 34 214 41V50Z" fill="#0B0618" stroke="%s" stroke-width="2.4" stroke-linejoin="round"/>'
            '<path d="M-2 26H22M10 27V33" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>'
            '<path d="M67 27L79 13H96V27ZM101 13H112L141 27H101Z" fill="#3A1E62"/>'
            '<path d="M20 38H200" stroke="%s" stroke-width="1.6" opacity=".8"/>'
            '<circle cx="46" cy="50" r="12" fill="#0B0618" stroke="%s" stroke-width="2.2"/><circle cx="172" cy="50" r="12" fill="#0B0618" stroke="%s" stroke-width="2.2"/>'
            '<circle cx="209" cy="38" r="4" fill="#FFF7E8"/><rect x="2" y="34" width="6" height="5" rx="2" fill="#FF5FA8"/>'
            '<path d="M30 66H190" stroke="%s" stroke-width="3" stroke-linecap="round" opacity=".35"/></g>') % (MINT, MINT, PINK, MINT, MINT, MINT)
    if s.hero:  # it crosses every 25 s; the still picture has no car
        if s.loops:
            s.add('<g class="car">%s</g>' % body)
        return
    if s.still:
        s.add('<g transform="translate(860 0)">%s</g>' % body)
    else:
        s.add('<g class="car">%s</g>' % body)


def build(still):
    s = Scene(still)
    s.add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" preserveAspectRatio="xMidYMid slice" role="img" aria-labelledby="dm-mi-t">' % (W, H))
    s.add('<title id="dm-mi-t">Miami Beach at dusk</title>')
    s.add(defs())
    s.add('<style>%s</style>' % (STILL_STYLE if still else STYLE).strip())
    sky(s)
    far_city(s)
    hotels(s)
    street(s)
    lamps(s)
    palm(s, (110, 900), (150, 560), 1.15, 18, .1)
    palm(s, (650, 900), (612, 676), .5, 8, .3, flip=True)
    palm(s, (952, 900), (990, 690), .46, 8, .35)
    palm(s, (1500, 900), (1470, 520), 1.3, 20, .05, flip=True)
    car(s)
    s.add('</svg>')
    return '\n'.join(s.parts) + '\n'


FILES = {'scene-miami.svg': False, 'scene-miami-still.svg': True}
HERO_FILES = ('hero-miami-sky.svg', 'hero-miami-city.svg', 'hero-miami-street.svg', 'hero-miami-still.svg')


def hero_layers(still):
    """The hero's picture in three layers, back to front: {'sky': parts, 'city': parts, 'street': parts}. One Scene, so the same random numbers
    draw the same windows in the layers and in the still picture."""
    s = Scene(still, hero=True)
    dx = s.dx
    layers = {}
    s.parts = []
    sky(s)
    layers['sky'] = s.parts
    s.parts = []
    far_city(s, 0, 1600, (700 + dx, 900 + dx))
    # two more hotels on the left, where the moved picture leaves room: a streamline one and a stepped tower with a mast
    hotel(s, 'M30 700V510Q30 474 66 474H176V700', 'M30 700V510Q30 474 66 474H176V700Z', PINK, .3, (36, 172, 504, 690, (24, 30)), extra=(('M38 560H168M38 620H168', MINT),))
    hotel(s, 'M196 700V430H212V408H232V386H280V408H300V430H316V700', 'M196 700V430H212V408H232V386H280V408H300V430H316V700Z', MINT, .2,
          (202, 310, 452, 690, (26, 30), 'round'), sign=(256, 386, 290, PINK))
    s.add('<g transform="translate(%d 0)">' % dx)
    hotels(s)
    s.add('</g>')
    layers['city'] = s.parts
    s.parts = []
    street(s)
    lamps(s, (150, 340) + tuple(x + dx for x in (180, 600, 1000)))
    palm(s, (150, 900), (190, 560), 1.15, 18, 0)
    palm(s, (650 + dx, 900), (612 + dx, 676), .5, 8, 0, flip=True)
    palm(s, (952 + dx, 900), (990 + dx, 690), .46, 8, 0)
    palm(s, (1530, 900), (1500, 520), 1.3, 20, 0, flip=True)
    car(s)
    layers['street'] = s.parts
    return layers


def build_hero(name):
    """One of the hero's files (HERO_FILES): a layer that moves, or the still picture (all three layers, no motion, no car)."""
    still = name == 'hero-miami-still.svg'
    layers = hero_layers(still)
    parts = [p for k in ('sky', 'city', 'street') for p in layers[k]] if still else layers[name.split('-')[2].split('.')[0]]
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" preserveAspectRatio="xMaxYMax slice" aria-hidden="true">' % (W, H)
    return '\n'.join([head, defs(), '<style>%s</style>' % (HERO_STILL_STYLE if still else HERO_STYLE).strip()] + parts + ['</svg>']) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    stale = []
    for name, text in [(n, build(st)) for n, st in FILES.items()] + [(n, build_hero(n)) for n in HERO_FILES]:
        path = OUT / name
        if args.write:
            path.write_text(text, encoding='utf-8')
        elif not path.exists() or path.read_text(encoding='utf-8') != text:
            stale.append(name)
    if stale:
        print('not up to date: %s (python -m tools.brand_scene --write)' % ', '.join(stale))
        return 1
    print('written' if args.write else 'up to date')
    return 0


if __name__ == '__main__':
    sys.exit(main())
