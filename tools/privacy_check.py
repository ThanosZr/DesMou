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
    'web/ocean-drive/media/nephele.webp': (329686, '5130167ed2dea7ead5ddac6a50fc6a57b0a3da2a06639790c5bb8f389903eba1'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.00': (9000000, 'eb20b72ff88e9489ebf0447228292adda3de5a9c4ca1f548319580dfb9e5c82f'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.01': (9000000, '7095c11026f06984975442edaf17f00e0f2722d93aa3a857925edf95fa0a31be'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.02': (9000000, 'c7a3550b1275cb090951064098f9775f4fc315cfd2595031121983a5fdfa4586'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.03': (9000000, '1030675987b6cf1c1c884ac015e8a628f9c39477feefe1bb06419183ffe1847e'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.04': (9000000, 'ba74091bf1f6776ebda4cb928bd69a5ebfc5a156150e1b1f886b915d1c1062d7'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.05': (9000000, 'a88413603b0165864b93ecbec4b6eb4136bb978a27eec9709cdd5ee3eaa9f699'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.06': (9000000, '6a154cf1b311296a722571b15d74d285a6a095c44d7a533a8e3729dc8436f008'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.07': (9000000, '029902bcb336b061700131a496dc1edcdefbc66123c0c94a6e35eaa534c8a52e'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.08': (9000000, '48ab54e7815075260e6b14773091ce4f184d0efe7bebd84e3b4ca15534196ccf'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.09': (9000000, 'cc61b1fd3ee560f386c7b0ba783a83dab4be6cee6f36828c27a8c8cde7ea0062'),
    'web/ocean-drive/media/Mia-Thesi-Final-1080p.mp4.10': (404723, 'e8caa6714b6d8b00243158bdaaccc45451856267ee2a45a7830272840969591a'),
    'web/ocean-drive/media/ibiza-flight.webm': (8290658, 'fc54057e7e622f3de950e41feb0882de8ffda5509bc524e84117f20b96273084'),
    'web/ocean-drive/media/ibiza-flight.mp4': (9087113, '1f99b0348366210f2ef77d3eca083c74d0a3fb05631b16c680f16a7e84e2c810'),
    'web/ocean-drive/media/music.flac': (3049797, '7ef2a6c50b3e58951aed7773bb2f8e321f33fe92feb337df0f9442549b3e1248'),
    'web/ocean-drive/media/effects.flac': (2147706, '7b5f07e57dd1d26859ace0e65115116b09eca07e008315f5908bfd42b48ed496'),
    'web/ocean-drive/media/toast.png': (2752844, '97c6fe5080e2f33f07fd6f71046fb1c21e78fde1657814c083961bd475fe3b3d'),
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
