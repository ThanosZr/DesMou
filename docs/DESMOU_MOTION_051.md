# DesMou 0.51.1 · Ibiza Flight and private search

## Baseline

The main and 0.50 lab refs matched `bcc569cff09d5733274180e2bf4e23106d7d4fbd` on 14 December. The 21 successful push jobs belong to that commit, across [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49291914414), [Browser attempt 2](https://github.com/ThanosZr/DesMou/actions/runs/49291914118), [WASM](https://github.com/ThanosZr/DesMou/actions/runs/49291914129) and [Package](https://github.com/ThanosZr/DesMou/actions/runs/49291914138). The follow-up to 0.51.0 addresses the owner’s rejection of the 3D guests. The parent at `fab987b3180a86b823f17e90cd9ff13ac5990fd1` passed 20/21 jobs. See D493 for the P3 grade measurement. The handoff records the follow-up jobs against the new commit.

## Viewing the film

The 30 s 1080p24 master has 720 frames and stereo sound. SHA-256 is `94a5eda45943ddb77660b66cf695fe6f5b48dfe68d8209f1a44941b3fba4fe43`. The two 720p encodes carry effects and have separate Cala music files. The [credits](../web/ocean-drive/credits.html) and exact pins cover the app assets. Keep the production sources and WAV stems separate.

- From 1.91 to 3.25 s the blue pilot rolls once about the flight axis. The skull and neck follow the body independently of the moving fabric. Listen for the synthesized passing call from 2.15 to 3.46 s with effects on. The hang glider and five boat passes remain. Distant landscape depth is limited by the panorama.
- At frames 264–335 a low tracking shot follows a separate slower turn. Sampled front angles on the blue GT reach about 11.25 degrees. The four paths roll independently. The edit cuts back to the faster chase. This is a cinematic path, with no claimed tyre dynamics or continuous speed across edits.
- A two-tone pearl blue and deep blue GT, copper paint, moving reflections and wheel highlights carry over into the new pass. From 19 s check the palms, shrub clusters, awnings, balconies, paving and belfry. The camera banks past the tower towards a sailboat. At 24.25 s an edit cuts to a moving viewpoint at the café.
- The original Terrace production supplies the people and setting. Their heads, arms, hand grips and glasses use textured depth surfaces from the occupied and empty shots. The camera moves independently of the road, beach and sea. The two vehicle centres cross the table view at approximately 25.63 and 26.55 s. Only then does the title appear. There is no live performance or fluid solver. Look for edge effects at the wrists, collars and glasses and for synthetic reflections, foliage and architecture.
- Compare the original 2048 × 682 panorama at 1440 × 900 and 390 × 844. Home retains all of it. Entry keeps the island in the narrower crop. Test the film with the independent controls, repeat off, replay, reduced motion and a rapid tab switch. No interactive driving files changed.

## Local verification and remaining acceptance

Full master decode yielded no black frames or consecutive duplicates. Two preloaded Chrome runs completed without stalls, with two frames and one frame respectively reported dropped. Playback controls passed on the updated 720p media. On the same player in the parent revision the 100-course switch test retained the same video with one play event during the sequence including startup and a second after settling. Reset, preset restore and five immediate remounts passed.

The Documents search uses both private APIs concurrently. Up to 200 characters work for documents and up to 160 for notes. Longer inputs retain document results and show the note limit. Older note results can be paged through the study dialog. Test the first note in an empty library, accent-insensitive search, stale responses, Escape, concurrent drafts and guarded copy. The local synthetic Chrome test verified the attempt stayed out of mixed results. A real student's first attempt is still open.

The local JavaScript run passed 41 files. Python study, settings, sandbox-readback and search tests passed 10, 25, 11 and 26 respectively. The PDF subset passed 74 with 11 platform/runtime skips. The isolated Windows host lacks the pinned WASM runtime and Linux-only support. Check the CI jobs and physical device separately.

On 14 December the [R52 sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) showed only README.md at `1b8ada65380028cd084a5574694715a6f277b85d`, unprotected main, no rulesets and no PRs. Follow [setup](DESMOU_SANDBOX_SETUP.md), then use a licensed submission, two independent reviewers and a coordinator. Run [P10](DESMOU_SANDBOX_TEST.md) signed out after the real merge. No sandbox writes were made. The local School demo checked four courses and 84 exams, with 28 suppressed groups, an HTTP 304 and offline use. The [live pilot](DESMOU_INFRA_PILOT.md) awaits School infrastructure and is separate from readiness under D462.
