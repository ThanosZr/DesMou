# DesMou 0.76.0 · Full Windows package

## Entry and Home from source · D597

Start with `python run.py --lang el`. Choose **Προβολή → Μία θέση** for the 1080p film. Closing playback restores the group photo, as does reaching the end with repeat off. Existing saved flight preferences cannot start the movie. Explicit 3D choices and the setting that skips Entry are preserved.

For a legacy Ibiza session set `DESMOU_LEGACY_IBIZA=1` for the process only. In Windows Command Prompt use `cmd /d /c "set DESMOU_LEGACY_IBIZA=1&& python run.py --lang el"`. On Linux or macOS use `DESMOU_LEGACY_IBIZA=1 python run.py --lang el`. The usual launch returns to Firefly.

The approved WebP and eleven ordered parts of the original MP4 are bundled under `web/ocean-drive/media`. Full serves the parts through a single local URL with HTTP byte ranges. No network download, transcoding, manual assembly or additional cache is needed. The source and package share the player and stylesheet. Verify with `python -m unittest tests.test_firefly`.

## Original portable edition · D595

The following procedure builds the original Windows distribution from the verified 0.75.0 Full archive at `1a3cbe267ac1abbfeac927c121ea751bad95b99d`.

## Build

On Windows x64 use Python 3.11 or later and the Microsoft .NET Framework 4 compiler. Supply the verified 0.75.0 Full archive, the approved 90-second 1080p movie, the 1920 × 1080 WebP group still and an ICO rendered from `web/brand/desmou/icon.svg`. Keep inputs and build output outside the checkout.

```powershell
python tools/firefly/make.py $fullArchive $movie $photo $icon $outputDirectory
```

The build checks both input hashes and the base archive manifest, copies the runtime and application, replaces the media allowlist and presentation code, compiles the windowed launcher, runs the offline package check and creates a new manifest and ZIP. It refuses to overwrite a distribution. The release executable is unsigned. Distribute the complete folder. The embedded Python runtime starts the full application in Greek. An installed Chrome or Edge provides its window. The optional PDF renderer and online features retain their own setup requirements.

## Verification

- Extract the archive into a new directory. Check all SHA-256 entries. Confirm that there is one MP4 and no other video or old soundtrack.
- Run `DesMou.exe --package-check` and check exit code zero. For `--smoke-browser`, set `DESMOU_SMOKE_DATA_ROOT` to an empty absolute temporary directory. Chromium must finish the authenticated local bootstrap.
- Check Entry and Home, including a narrow viewport and reduced motion. Before selection, only the photo is requested from the media route. Choose the film, verify the 1920 × 1080 video and audio, seek using HTTP ranges, let it end and verify restoration of the photo. Test explicit repeat, closing and switching to the image.
- A desktop pilot must also check a normal double-click, the separate window, user-initiated external browser actions and any desired sign-in. Automated browser tests alone do not certify another Windows machine or live credentials.
- No changes to the earlier HD Release, Git media pins, driving simulation or browser security configuration.
