"""Conservative outbound source scan; human rights/privacy review remains required."""
import argparse
from hashlib import sha256
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOTS = {'desmou', 'web', 'tests', 'tools', 'docs', 'fixtures', '.github', 'relay'}  # relay: R58 Worker source (D089)
TOP = {'run.py', 'pyproject.toml', 'requirements.txt', 'requirements-pdf.txt', 'requirements-models.txt', 'requirements-window.txt', 'LICENSE', 'readme.md', 'README.md', '.gitignore'}
DENY = {'private', 'workspace', 'outbox', 'cache', 'backups', 'browser-profile', '__pycache__', '.venv', 'screenshots', 'node_modules', '.wrangler'}
SUFFIX = {'.py', '.md', '.html', '.css', '.js', '.json', '.toml', '.txt', '.yml', '.yaml'}
# D378: the identity's pictures (web/brand/): vector files are read as text and scanned like any source; the one raster preview (a GIF) is checked by its signature and size and
# scanned byte for byte as latin-1, because a GIF can carry a comment. Nothing else outside SUFFIX, and nothing outside web/brand/, is allowed.
BRAND_DIR, BRAND_SUFFIX, RASTER_SUFFIX = 'web/brand/', {'.svg'}, {'.gif'}
# Reviewed public media only. See web/ocean-drive/credits.html for each source and licence.
OCEAN_MEDIA_PINS = {
    'web/ocean-drive/media/sirtaki-effects.m4a': (487848, 'd4e323ee033397ef05a9c4c029fc76501847e76a1872664abfeaf06276f9ffbe'),
    'web/ocean-drive/media/sirtaki-effects.ogg': (325189, '00681ce338f1c05464147ba7fa160c44910be91206d91550e2a57cb0031363c3'),
    'web/ocean-drive/media/sirtaki-final.mp4.part01': (2400000, '4a1072540eb14fb038451873508a6a0cbaf5ec48772f3a1c59b20dccf1b394fb'),
    'web/ocean-drive/media/sirtaki-final.mp4.part02': (2400000, 'f31d6b8b136c76e2458a31fb74e3766fca4f02cf8e27f7e020c250fffe9b9d55'),
    'web/ocean-drive/media/sirtaki-final.mp4.part03': (2400000, '67921ff548739186ff393637d66c3f4061a2c6b9fd3eacbb490a85039476d4d5'),
    'web/ocean-drive/media/sirtaki-final.mp4.part04': (2400000, '8bc17c0c812f5183a3ba977cd860007544869a932fca22ee8064ff192b107f44'),
    'web/ocean-drive/media/sirtaki-final.mp4.part05': (2400000, 'e26725987acd3898cbea8a5d17659a321bebac13280d0a850c630e697b4943e4'),
    'web/ocean-drive/media/sirtaki-final.mp4.part06': (711982, 'b475d5ff3bb66d8bce89084b5573842261c2b0ee3c2645a526068f82d2c874f6'),
    'web/ocean-drive/media/sirtaki-final.webm.part01': (2400000, '536223e407305f0e28c33212fd7dbd5e074196ac12b539461d1e6706bf77ee4d'),
    'web/ocean-drive/media/sirtaki-final.webm.part02': (2400000, '601f39ff4ee1ba4a2e283f7a2e94d149cf79c9312777e160005903a6525f9c7e'),
    'web/ocean-drive/media/sirtaki-final.webm.part03': (2400000, '8bee766cb2c511c8c36511d665b209a90cd2e4d3a591c0df02fe0a54993b676f'),
    'web/ocean-drive/media/sirtaki-final.webm.part04': (500226, 'e21325a63ca46c25d4760165440bb54abd3cb5345f5833d7342541e6d3b77c37'),
    'web/ocean-drive/media/sirtaki-frame-0719.webp': (300392, 'e24872b1d22b8e1754e666bc8151e516aeb0ef716cba94758079b335d4737098'),
    'web/ocean-drive/media/sirtaki-music.m4a': (491080, '9a2871ae3a1b932c916d933f8dd145d1c6bdf61625e7719b185abf807a940921'),
    'web/ocean-drive/media/sirtaki-music.ogg': (412064, 'd3cc5f3c1ddb7fc3f7088d4407702bd26e738089140572520f8daff3c8fe27dd'),
    'web/ocean-drive/media/ibiza-flight.webm': (7382800, 'a189ca1b39842d8dd1857e23184b0ed38e181ff0cf11352651c893004337fc58'),
    'web/ocean-drive/media/ibiza-score.ogg': (550394, 'ab625b47758abc09d01eb6d47b70535048c9ae4561d49eb58a89206f61be4c64'),
    'web/ocean-drive/media/ibiza-flight.mp4': (11134929, 'a22554d7b87cd66df7266584647fa1291dd30a713cfeb88d51640d09e9a4f5be'),
    'web/ocean-drive/media/ibiza-score.m4a': (594021, '46e0c87524d1a7c47d45958dde359934bd16b02d3d33c51996ac5c9f672ae71a'),
    'web/ocean-drive/media/ibiza-home.webp': (146010, '6d5ee20e87c35d7d4018728f3d5d497b658020f7af53aa89a877626382f9d57f'),
    'web/ocean-drive/assets/asphalt-normal.webp': (270944, '7f3420c66098851fd31214f4d0042efc44f3042e4660972fb03bba6a48da0f82'),
    'web/ocean-drive/assets/asphalt.webp': (282480, '437c5ffea4dfbbf623313a2cb3ce8778a8be1bd6b47498a37c560b00472297bc'),
    'web/ocean-drive/assets/avalon.webp': (57376, 'e3162bcb7b84b6ce938719d0cb94507ea1b500a5d473fefdecdcfdade846c240'),
    'web/ocean-drive/assets/beacon-wing.webp': (21558, 'b9f22016da8068996de882083f280b968cf33f6b80d29015b09938abebad4bdf'),
    'web/ocean-drive/assets/beacon.webp': (74698, '68f59d0f4d11fed09d342575c7dc0b4342a62cf459155d83cbd599cc7ce40083'),
    'web/ocean-drive/assets/boulevard.webp': (45538, '205cfd6e96e1e869ae03315d4802ca88acf73c1f1ce51b0d09fda981bc8b14e9'),
    'web/ocean-drive/assets/human-head.glb': (9082112, 'c25985260e0421bd8b9adcdc045444e2e520c42b9c64f454132837cb58535d3e'),
    'web/ocean-drive/assets/car.glb': (2428396, '425006f7a5c8de02aa6ab4ce7b047062a10b853dfe6b0139e6786969785ef7a0'),
    'web/ocean-drive/assets/colony-night.webp': (92556, '6d870d89e54f3d59070e2d671287f37c29a1d937ea5f5e797eb5fa5c0442b146'),
    'web/ocean-drive/assets/colony.webp': (87652, '6462dcb2ca554c8fce3edaf10b04bcf21a3272557d82bc6aa3a1ea930bcfa47e'),
    'web/ocean-drive/assets/grass.webp': (270346, '2fec633908bc4dce1a06ca279c94a2e9e9d3d084f998d98c535ca2fa42c6565c'),
    'web/ocean-drive/assets/neighbor.webp': (15900, 'f0d39e548538852ac2dd67926eeed37b6b5c12463b85f0de3487ba8076eca571'),
    'web/ocean-drive/assets/palm.webp': (350294, '3d8a32bc4866579b1cd17b7655853a7fe774de39430207a8c95620737bdf545e'),
    'web/ocean-drive/assets/palm_bend.glb': (30200, 'e3f07f6ca8b232310506a6e04aa25d170081b8c5d0d5734946118191005c66da'),
    'web/ocean-drive/assets/palm_straight.glb': (30200, '23cb27df8d7ecfed07c635e4cd311859e7d2a88dec51a2ac2b4978b9d06aa7a8'),
    'web/ocean-drive/assets/paving.webp': (117316, '5fe3d14dce86bc6f555eacddb32b4d55c48793513e84080ed114148f277424ae'),
    'web/ocean-drive/assets/sand.webp': (80730, 'aeeda5eb8225a81bea09fc7ce02bf75c7c60f9ecde8382792c1397ad5263d417'),
    'web/ocean-drive/assets/shop-avalon.webp': (30120, 'ac661fb2783652ce98e5d590ca63cd72278d2f1dc77f84ec6fad178e9ae2e16b'),
    'web/ocean-drive/assets/shop-day.webp': (45084, '6dc3d7927e7378aeabcdd8ad98c7600a58eb6d18ced1e939f6397cf6fb823773'),
    'web/ocean-drive/assets/shop-night.webp': (43724, '3d6deaa991e7cca29436cd9034e6ca776a9f002486da6e5e07d76a61ae0aa4f2'),
    'web/ocean-drive/media/day.mp4': (2275881, '30750951499fb621aa028f582121db33c55fd8bed85d90b8608fa0a7233f8c1f'),
    'web/ocean-drive/media/day.webm': (1626095, 'a24c87e825062012506312686989e1a5f375025b78c1eb95fbe6e1d4a81f75d4'),
    'web/ocean-drive/media/day.webp': (115496, '850ca2d071d9b948dac985ff61e7015405ea48f848172f201380cf19155f548c'),
    'web/ocean-drive/media/night.mp4': (1515798, 'da4e250a4b16410f96853be6026e90170b44d44dbd4e909260b73965d68cbc5a'),
    'web/ocean-drive/media/night.webm': (1065934, 'fbe5a673b66b2884c6121ecb6a9949677664cd40e38903ac4a9fe90d2dfac21f'),
    'web/ocean-drive/media/night.webp': (91674, '2b918322399caa2b30e07ad5b48dcd76a46f7da23fb1705f71374d7336ba1e79'),
}
RULES = {
    'credential': re.compile(r'\b(?:gh[pousr]_|github_pat_|sk-[a-zA-Z0-9_-]{8,})[a-zA-Z0-9_\-]{16,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'),
    'literal secret': re.compile(r'''(?im)\b(?:password|client_secret|access_token|api_key)\s*[:=]\s*['"][^'"\n]{8,}['"]'''),
    'email': re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'),
    'personal identifier': re.compile(r'(?i)\b(?:AMKA|ΑΜΚΑ|ΑΦΜ|AFM|student[_ ]?id)\s*[:=]\s*\d{5,}\b'),
    'local home': re.compile(r'(?i)(?:/home/|/Users/|[A-Z]:\\Users\\)[a-z0-9_.-]+'),
}


def inspect(path, data):
    if path in OCEAN_MEDIA_PINS:
        size, digest = OCEAN_MEDIA_PINS[path]
        return [] if len(data) == size and sha256(data).hexdigest() == digest else ['Ocean Drive asset does not match the reviewed bytes']
    p = PurePosixPath(path)
    if (p.is_absolute() or '..' in p.parts or '\\' in path or not p.parts
            or any(x.lower() in DENY or x.lower().startswith('.env') for x in p.parts)
            or (path not in TOP and (p.parts[0] not in ROOTS or not (p.suffix.lower() in SUFFIX or (path.startswith(BRAND_DIR) and p.suffix.lower() in BRAND_SUFFIX | RASTER_SUFFIX))))):
        return ['path not allowed']
    raster = path.startswith(BRAND_DIR) and p.suffix.lower() in RASTER_SUFFIX
    if len(data) > 1_000_000 or (b'\0' in data and not raster):
        return ['binary or size limit']
    if raster:
        if not data.startswith((b'GIF87a', b'GIF89a')):
            return ['not a GIF']
        source = data.decode('latin-1')
        return [name for name, pattern in RULES.items() if pattern.search(source)]
    try:
        source = data.decode('utf-8')
    except UnicodeError:
        return ['not UTF-8']
    return [name for name, pattern in RULES.items() if pattern.search(source)]


def git(*args):
    return subprocess.check_output(['git', *args])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--staged', action='store_true', help='scan staged blobs, not worktree')
    modes.add_argument('--tracked', action='store_true', help='scan HEAD blobs')
    modes.add_argument('--files', nargs='+', help='scan explicit outbound worktree files')
    args = parser.parse_args(argv)
    try:
        if args.staged:
            raw = git('diff', '--cached', '--name-only', '--diff-filter=ACMRT', '-z')
            paths = [p.decode('utf-8') for p in raw.split(b'\0') if p]
        elif args.tracked:
            paths = [p.decode('utf-8') for p in git('ls-tree', '-r', '--name-only', '-z', 'HEAD').split(b'\0') if p]
        else:
            paths = args.files
        failures = 0
        for index, path in enumerate(paths, 1):
            if args.files:
                p = Path(path)
                if any(q.is_symlink() for q in (p, *p.parents)):
                    errors = ['symlink']
                else:
                    errors = inspect(path, p.read_bytes())
            else:
                mode = git('ls-files', '-s', '--', path) if args.staged else git('ls-tree', 'HEAD', '--', path)
                if not mode.startswith((b'100644 ', b'100755 ')):
                    errors = ['not a regular blob']
                else:
                    errors = inspect(path, git('show', (':' if args.staged else 'HEAD:') + path))
            if errors:
                failures += 1
                print(f'REJECT file #{index}: {", ".join(errors)}')
        print(f'Privacy scan: {len(paths)} files, {failures} rejected; manual review still required.')
        return int(bool(failures))
    except (OSError, subprocess.SubprocessError, UnicodeError):
        print('Privacy scan failed closed.')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
