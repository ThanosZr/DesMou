# DesMou — brand and motion proposal

**Display name:** DesMou  
**Platform handle:** `desmou`  
**Tagline:** Connect. Study. Create.

Status: design proposal, adopted by the owner in D378: the application, its package and its identifiers are named DesMou; what is protocol, a deployed address, an external repository or already stored in people's documents and repositories is renamed only with the owner's explicit approval of the exact diff (`docs/DESMOU_DECISIONS_06.md`, D378).

![DesMou startup animation preview](../web/brand/desmou/intro-preview.gif)

## Concept and positioning

DesMou evokes the Greek word for a bond (δεσμός): an electrical connection, a link between learners, and the exchange of knowledge. The monogram interlocks a lowercase `d` and `m` as a single circuit, with terminal pads at its endpoints. The three verbs describe the product's social, academic and creative pillars — conversations and community; courses, exams and study; and making/sharing solutions and documents.

The visual language is inspired by retro 1980s Miami neon signage: heavy italic letterforms, a precise offset shadow, a calligraphic signature and an underlining circuit trace. It is an original mark, not a reproduction of game artwork. A modern rounded app tile and a clean, content-led social interface give it a more contemporary character.

**D421 (the owner, 09/12/2026 22:21): the mark redrawn, the same everywhere.** «βελτιωσε ποιοτικά και ασιθητικά το logo να φαίνεται advanced διαδραστικό όχι κλασικό γραφικό αλλά και διακριτικό», «το ίδιο παντού», «να έχει κόκκινο προς ροζ και γαλάζιο προς βαθύ μπλε»: the earlier rule of no pink is replaced. The d and the m are one circuit on a night tile with a faint grid of solder points: the d in **light blue deepening to deep blue**, the m in **red turning to pink**, leaving the d's stem where its bowl closes; three nodes mark where the circuit starts, joins and ends, with a soft neon glow. «Mou» of the wordmark takes the same red to pink; the trace under the name the light blue to deep blue. Every file that shows the mark (`icon.svg`, both lockups, both wordmarks, `intro.svg`) is written by `python -m tools.brand_mark --write`, never by hand, and `tests/test_brand_mark.py` fails when one is not what the script writes or when the mark differs between them. **Interactive, and discreet:** nothing in the mark moves by itself; in the application the same `icon.svg` is put inline in the header and on the rail's home tile (`web/brand.js`), and there a pulse of light runs along the circuit under the pointer and a soft light follows the pointer across the tile; while DesMou is working (a job that can be cancelled) the pulse runs slowly; «reduce motion» stops all of it. The rules live in `web/brand.css` (the page allows only its own stylesheets), written there by the same script. As a picture (the window's icon, the board, the documentation) it is still.

### Visual decisions

| Colour | Hex | Role |
| --- | --- | --- |
| Light blue → deep blue (D421) | `#8FD6F4` → `#2D4FD2` | The mark's d; the trace under the name (on light surfaces `#3C9FD6` → `#2846B8`) |
| Red → pink (D421) | `#EE4A62` → `#EE8CC2` | The mark's m; «Mou» of the wordmark (on light surfaces `#D23A52` → `#C94A8E`) |
| Night tile (D421) | `#16244A` → `#0C1428` | The mark's tile |
| Midnight navy | `#101E38` | Primary dark brand surface, dark text on light surfaces |
| Warm cream | `#FFF7E8` | Dark-surface wordmark, monogram and warm cream backgrounds |
| Electric mint | `#46E6D0` | Dark-surface circuit accent and highlighting |
| Deep teal | `#087C83` | Light-surface wordmark and accent |
| Signal blue | `#1257A2` | App icon gradient anchor |
| Signal gold | `#FFD184` | Tiny contact pads; use sparingly, never for body text on light surfaces |

The gradients belong to the app tile; keep most app chrome calm and readable. Use the darker teal for small text/actions on light surfaces, the mint for dark-surface accents. Do not blanket the actual feed, menus, editor, or course map in the splash gradient. Use existing theme/accessibility conventions for the interface.

The supplied wordmark and calligraphic signature are outlined vector artwork, based on Noto Sans Display Bold and Z003 Medium Italic letterforms. No external fonts or network calls are required to render any asset. The lettering is not a general UI font; retain the existing accessible system/host UI font. The visual distinction is intentional.

## Files and usage

All design assets are at `web/brand/desmou/`. `preview.html` can be opened locally in a browser with no server or internet connection. It presents both lockups, various icon sizes, a compact social header and an animation replay control.

| File | Use |
| --- | --- |
| `icon.svg` | App icon, favicon, compact navigation, installer artwork; render at 24–128px or rasterize at target platform sizes. Since D421 also the inline, interactive mark of the header and the rail (web/brand.js) |
| `wordmark-light.svg` | Compact header on light background; no tagline |
| `wordmark-dark.svg` | Compact header on dark background; no tagline |
| `logo-light.svg` | Full horizontal lockup (icon, wordmark, tagline) on light/sand/white surfaces |
| `logo-dark.svg` | Full horizontal lockup on navy/dark surfaces |
| `intro.svg` | Self-contained one-shot CSS/SVG startup animation, transparent; intended for dark surface |
| `intro-preview.gif` | Raster review preview of the same motion and timing, for GitHub documentation; not the production animation. Rendered again for D421 from `intro.svg` in Chromium, its animations paused frame by frame |
| `brand-tokens.css` | Scoped brand token examples; no modification to existing theme machinery |
| `brand.json` | Machine-readable brand spelling, colour and asset inventory |
| `preview.html`, `preview.css`, `preview.js` | Offline visual test page with replay |

Use the icon alone when space is narrow. Try the wordmark at 100–180 CSS px in a desktop header; hide the tagline at small sizes. Preserve aspect ratio. Keep at least one mark stroke-width of clear space around the icon and about 20px around the hero lockup. Avoid stretching, rotating, recolouring the monogram, or pairing with a second icon of the same size. Supply the `DesMou` accessible name in application markup; if text is adjacent, mark the decorative icon as `alt=""`.

## Animation: Signal → Connection → Identity

The standalone `intro.svg` uses the exact same paths and colours as the dark lockup. Its final state is visually the same as `logo-dark.svg`. It is silent, one-shot, approximately 1.8 seconds, without flashes or infinite loops.

| Time | Action |
| --- | --- |
| 0–0.45s | App tile settles into view |
| 0.12–0.91s | The d draws in light blue to deep blue, then the m in red to pink (D421) |
| 0.55–1.05s | The neon glow comes up; the three nodes pop in |
| 0.85–1.90s | One pulse of light runs along the d, then the m |
| 0.35–1.01s | Two-tone wordmark rises into position |
| 0.93–1.59s | Underline traces across to the contact pad |
| 1.28–1.76s | The tagline rises and resolves |
| ≥1.8s | Final logo remains visible |

The `prefers-reduced-motion: reduce` media query disables all motion and shows the final state. A host should additionally choose `logo-dark.svg` directly when reduced motion is enabled. The animation must never hold up app launch, sign-in or navigation. If loading finishes faster, reveal the app immediately; a screen reader should not have to wait. Do not replay on navigation, message arrival, or theme changes.

```html
<!-- Static compact header, on a dark background -->
<img src="/brand/desmou/icon.svg" alt="" width="32" height="32">
<img src="/brand/desmou/wordmark-dark.svg" alt="DesMou" width="120" height="30">

<!-- Optional splash; choose the static logo if reduced motion is requested -->
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="/brand/desmou/logo-dark.svg">
  <img src="/brand/desmou/intro.svg" alt="DesMou — Connect. Study. Create.">
</picture>
```

## Integration plan for Claude

1. Treat this branch as a design input, not a migration or a merge of application logic. Review `preview.html` and the SVG assets first.
2. Introduce `DesMou` only as a **user-facing** presentation label at the agreed integration points: desktop/window title, legacy/new shell header, favicon, about/help, mobile/public viewer and installer surfaces as applicable. Preserve existing behavior and IDs. Keep `desmou` for a lowercase handle or short brand label, not a blanket rename of code.
3. *(Superseded by D378, the owner's order.)* The package, API routes, storage paths and configuration keys were renamed with the product, the earlier ones read and moved once (`desmou/legacy.py`); the portable schemas, the community/relay protocols and the names inside people's repositories and documents are not renamed without the owner's approval of the exact diff. Audit user-visible labels separately from internal identifiers.
4. Existing `web/index.html` contains inline legacy wordmarks; replace or adapt only the brand presentation once its existing CSS/DOM dependencies have been inspected. `web/theme.css` is generated; if theme changes are separately approved, use source stylesheets and the existing theme builder rather than editing the generated file by hand. Keep the current light/dark/dim/black modes functioning.
5. Prioritize a social-first, content-forward feel: clean feed, consistent header, prominent profile/avatar affordances, clear connection and chat entrypoints. Use the branding to identify the app, not to make every screen look like a splash screen. The existing planner, exams, courses, editor and community behavior remain unchanged.
6. Make the startup mark optional, reduced-motion-aware, non-blocking and one-shot. Use the static variant as fallback when animation is disabled or unsupported. Test that the workspace opens correctly without the animation.
7. Verify desktop and mobile layouts, dark/light rendering, 24/32px icon legibility, keyboard navigation, accessible labels, offline rendering, and an uninterrupted app startup. Run the existing front-end and integration tests before proposing a merge to `main`.

### The startup scene and the home hero

The picture of Miami Beach at dusk (D378, D385) is the identity's scene: the startup shows it, and since D390 the home's hero is the same scene, alive. Both are written by `python -m tools.brand_scene --write` (never by hand): `web/brand/desmou/scene-miami*.svg` for the startup, `hero-miami-{still,sky,city,street}.svg` for the hero. The hero's shape puts the sun to the right of the text card; its three layers move on their own, step on one grid (OPT-061) and lean with the pointer; «reduce motion», the static home and a hero that is off screen show or keep the still twin. The scene has the same colours in every theme (it is the identity's picture); the card over it follows the theme. No script, no filter, no foreign request, each file under 64 KB (`tests/test_brand_scene.py`). The mint and gold of the identity are in the neon and the windows; nothing in it says anything in words.

### Suggested prompt to Claude

> Review branch `design/desmou-branding` of `ThanosZr/DesMou`, especially `docs/DESMOU_BRAND_GUIDE.md` and `web/brand/desmou/preview.html`. Adopt DesMou — Connect. Study. Create. as the user-facing brand (original SVG icon, logo and animation supplied). Propose a separate, carefully scoped integration branch based on the latest `main`; preserve all functionality (the identifiers: see item 3 above, D378). Start with a read-only audit of current branding touchpoints and provide the proposed edits before merging anything. Favor a clean, social-first UI with the provided mint/teal/navy identity, without pink. Do not delay startup for the splash or repeat animation during ordinary navigation; respect reduced motion. Verify both themes, mobile and desktop, accessibility and existing tests.

## Academic resources · D518

**MegaKAR**

Knowledge & Academic Resources

Use this secondary name for exam papers, shared solutions and private study tools inside DesMou. Keep the same English subtitle in both languages. Place it above the Home presentation with a localized action, in the study library, alongside course exams and solutions, and in the published solutions view. Navigator can open the same library. Keep DesMou as the application title, primary mark, entry identity and package name.
