"""Build a portable Full distribution from the verified 0.75.0 Full archive.
The Windows runtime is supplied separately. Use the same player as the source build.
"""
from pathlib import Path
import argparse
import hashlib
import os
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
MOVIE = 'Mia-Thesi-Final-1080p.mp4'
VIDEO_SHA = 'bc95ed3683dd0d15a7c02155db40a28bb5b599362dbcda27144d6ed4392aff5f'
BASE_SHA = 'a854978ad49a03963fb292508d8d28a71b5b9b1cd7596163a14cbba27ebd2e8b'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def replace(value, old, new):
    if old not in value:
        raise ValueError('Unexpected base near ' + old[:50])
    return value.replace(old, new)


def edit(file, patches):
    text = file.read_text('utf-8')
    for old, new in patches:
        text = replace(text, old, new)
    file.write_text(text, 'utf-8', newline='\n')


def frontend(web):
    def source(name):
        return (HERE.parents[1] / 'web' / name).read_text('utf-8')

    js = web / 'ocean-presentation.js'
    original = js.read_text('utf-8')
    header = original[:original.index('function oceanFilmMount')]
    header = header.replace(" || sceneEngine === 'film' || sceneEngine === 'still'", '')
    header = header.replace(" || choice === 'photo-film' || choice === 'still'", '')
    header = replace(header, "? 'new' : 'street'", "? 'new' : 'poster'")
    header = replace(header, "return 'street';", "return 'ibiza-poster';")
    header = '\n'.join(line for line in header.splitlines() if not any(
        item in line for item in ('flightChanges', 'dataset.flight', "choice === 'photo-film'",
                                  "choice === 'still'", 'dm-flight-options')))
    js.write_text(header + '\n' + source('firefly.js').replace('function fireflyMount(', 'function oceanFlightMount('), 'utf-8', newline='\n')
    brand = web / 'brand.js'
    sky = web / 'sky.js'
    edit(brand, [
        ("scene.src = DM_BRAND +", "scene.src = oceanPresentation() === 'poster' ? OCEAN_DRIVE_MEDIA + 'nephele.webp' : DM_BRAND +"),
        ("'.flight-tools, .flight-stop'", "'.flight-tools, .flight-stop, .ff-video'"),
        ("'button, a[href]'", "'button, a[href], video[controls]'"),
        ('!b.disabled && b.getClientRects().length', "!b.disabled && b.getClientRects().length && getComputedStyle(b).visibility !== 'hidden'"),
        ('try { b.focus(', "if (!box.classList.contains('ff-playing')) try { b.focus("),
    ])
    edit(sky, [
        ('ibiza-home.webp', 'nephele.webp'),
        ('still.width = 2048; still.height = 682;', 'still.width = 1920; still.height = 1080;'),
        ("'sky-wide', mode === 'street'", "'sky-wide', mode === 'poster' || mode === 'street'"),
    ])
    for file in (brand, sky, web / 'app.js'):
        content = file.read_text('utf-8')
        if file == brand:
            pos = content.index("  if (mode === 'film' || mode === 'still') {")
            content = content[:pos] + content[content.index('  if (mode === ', pos+5):]
        if file == sky:
            pos = content.index("    if (mode === 'film' || mode === 'still') {")
            content = content[:pos] + '    {\n' + content[content.index('      show();', pos):]
        content = '\n'.join(line for line in content.split('\n') if 'oceanFilmCredit(' not in line)
        file.write_text(content, 'utf-8', newline='\n')
    css = web / 'sky.css'
    css.write_text(css.read_text('utf-8') + '\n' + source('firefly.css'), 'utf-8', newline='\n')
    edit(web / 'settings.js', [
        ("[['street','street'],['miami-3d','miami'],['ibiza-poster','poster'],['classic-scene','classic'],['photo-film','film'],['still','still'],",
         "[['ibiza-poster','poster'],['miami-3d','miami'],['classic-scene','classic'],"),
        ('Ίμπιζα · Αφίσα', 'Πυγολαμπίδα · Φωτογραφία (προεπιλογή)'),
        ('Ibiza · Poster', 'Firefly · Photo (default)'),
        ('Φόντο Ocean Drive', 'Εικόνα εισόδου και αρχικής'),
        ('Ocean Drive background', 'Entry and Home background'),
    ])


def backend(app):
    server = app / 'desmou/api/server.py'
    s = server.read_text('utf-8')
    start = s.index('               for name, mime in {', s.index('OCEAN_MEDIA = {'))
    s = s[:start] + ("               for name, mime in {'nephele.webp': 'image/webp',\n"
                     "                                  '" + MOVIE + "': 'video/mp4'}.items()}\n") + s[s.index('OCEAN_MEDIA.update'):]
    s = replace(s, 'import scene_assets_http, flight_http', 'import scene_assets_http')
    s = replace(s, '        self.hd_flight = flight_http.FlightCache(workspace_root)\n', '')
    start = s.index('            if self.path == flight_http.MEDIA:')
    s = s[:start] + ("            path, mime = OCEAN_MEDIA[self.path]\n"
                     "            stream = path.open('rb')\n") + s[s.index('        except OSError:', start):]
    s = replace(s, 'self.path == flight_http.MEDIA or ', '')
    for method in ('GET', 'POST'):
        s = replace(s, "        if flight_http.handle(self, '" + method + "'):\n            return\n", '')
    compile(s, str(server), 'exec')
    server.write_text(s, 'utf-8', newline='\n')
    edit(app / 'desmou/core/settings.py', [
        ("'scene_engine': 'street'", "'scene_engine': 'ibiza-poster'"),
        ("workspace['scene_engine'] = 'street'", "workspace['scene_engine'] = 'ibiza-poster'"),
    ])


def manifest(root):
    paths = sorted(p for p in root.rglob('*') if p.is_file() and p != root / 'SHA256SUMS.txt')
    data = ''.join(f'{digest(p)}  {p.relative_to(root).as_posix()}\n' for p in paths)
    (root / 'SHA256SUMS.txt').write_text(data, 'utf-8', newline='\n')


def build(base, movie, photo, icon, output):
    if digest(base) != BASE_SHA or digest(movie) != VIDEO_SHA:
        raise ValueError('Unexpected Full ZIP or movie')
    root = output / 'DesMou'
    root.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(base) as archive:
        prefix = 'DesMou-075-Full/'
        for line in archive.read(prefix + 'SHA256SUMS.txt').decode('utf-8-sig').splitlines():
            sha, rel = line.split('  ', 1)
            raw = archive.read(prefix + rel)
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError('Integrity error: ' + rel)
            if rel.startswith('app/web/ocean-drive/media/'):
                continue
            if rel.startswith(('app/desmou/', 'app/web/', 'runtime/', 'licenses/')) or rel in ('LICENSE.txt', 'THIRD_PARTY_NOTICES.txt'):
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
    app = root / 'app'
    frontend(app / 'web')
    backend(app)
    media = app / 'web/ocean-drive/media'
    media.mkdir()
    shutil.copyfile(photo, media / 'nephele.webp')
    shutil.copyfile(movie, media / MOVIE)
    shutil.copyfile(HERE / 'START-HERE.txt', root / 'START-HERE.txt')
    compiler = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([compiler, '/nologo', '/target:winexe', '/platform:x64', '/optimize+',
                    '/codepage:65001', '/r:System.Windows.Forms.dll', '/win32icon:' + str(icon),
                    '/out:' + str(root / 'DesMou.exe'), HERE / 'launcher.cs.txt'], check=True)
    subprocess.run([root / 'DesMou.exe', '--package-check'], check=True, timeout=90)
    manifest(root)
    final = output / 'DesMou-Full-Win64.zip'
    with zipfile.ZipFile(final, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sorted(p for p in root.rglob('*') if p.is_file()):
            z.write(path, path.relative_to(output), zipfile.ZIP_STORED if path.name == MOVIE else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(final) as z:
        if z.testzip() is not None:
            raise ValueError('Corrupt ZIP')
    print(final.name, final.stat().st_size, digest(final))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'movie', 'photo', 'icon', 'output'):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    build(**vars(parser.parse_args()))
