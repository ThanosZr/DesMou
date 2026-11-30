"""Certificate authorities for HTTPS in a packaged build (T014-A).

A source checkout uses the OpenSSL of its own Python, set up by that Python's installer. A
packaged build carries the OpenSSL of the build machine, and that OpenSSL's default
certificate places may not exist on the person's computer: another Linux distribution keeps
its CA bundle elsewhere, and a Mac without the build machine's Python or Homebrew has none
of them. Then, and only in a packaged build, DesMou points OpenSSL (SSL_CERT_FILE) at the
system's own roots: on Linux the first CA bundle found in the distributions' usual places, on
macOS the system roots exported from the system keychain by /usr/bin/security. On Windows,
Python reads the system certificate store itself. Nothing is downloaded and DesMou adds no
certificate of its own; a SSL_CERT_FILE or SSL_CERT_DIR the person set is left as it is.
"""
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import time

LINUX_BUNDLES = ('/etc/ssl/certs/ca-certificates.crt',                 # Debian, Ubuntu, Arch, Gentoo
                 '/etc/pki/tls/certs/ca-bundle.crt',                    # Fedora, RHEL
                 '/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem',   # Fedora, RHEL (extracted)
                 '/etc/ssl/ca-bundle.pem',                              # openSUSE
                 '/etc/ssl/cert.pem')                                   # Alpine, Void
SECURITY = '/usr/bin/security'
MAC_ROOTS = '/System/Library/Keychains/SystemRootCertificates.keychain'
MAX_PEM = 4 * 1024 * 1024
BEGIN = b'-----BEGIN CERTIFICATE-----'


def default_usable(context=None, paths=None, isdir=os.path.isdir, listdir=os.listdir):
    """Whether OpenSSL's defaults already give certificate authorities. A default file that
    exists (`get_default_verify_paths` names it only then) or a non-empty default directory is
    enough, without loading anything; otherwise a default context is made and its loaded roots
    counted (OPT-048: loading the roots only to count them cost ~150 ms on Windows)."""
    paths = paths or ssl.get_default_verify_paths()
    try:
        if paths.cafile or (paths.capath and isdir(paths.capath) and listdir(paths.capath)):
            return True
    except OSError:
        pass
    context = context or ssl.create_default_context()
    return context.cert_store_stats()['x509_ca'] > 0


def macos_roots(run=subprocess.run):
    """PEM of the macOS system roots, read from the system keychain (no prompt, no network)."""
    result = run([SECURITY, 'find-certificate', '-a', '-p', MAC_ROOTS], capture_output=True, timeout=20)
    data = result.stdout
    if result.returncode or not data.startswith(BEGIN) or len(data) > MAX_PEM:
        raise OSError('system roots unavailable')
    return data


def candidate(platform, exists=os.path.isfile, export=macos_roots):
    """('file', path) on Linux, ('keychain', pem bytes) on macOS, or None."""
    if platform.startswith('linux'):
        for path in LINUX_BUNDLES:
            if exists(path):
                return 'file', path
        return None
    if platform == 'darwin':
        try:
            return 'keychain', export()
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def write_pem(directory, data):
    """Replace <directory>/system-roots.pem atomically; returns its path."""
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = directory / 'system-roots.pem'
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def loaded(path):
    """Number of certificate authorities a context gets from `path` alone (0 if unreadable)."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    try:
        context.load_verify_locations(cafile=str(path))
    except (OSError, ssl.SSLError):
        return 0
    return context.cert_store_stats()['x509_ca']


def ensure(cache_dir, platform, env=os.environ, usable=default_usable, find=candidate):
    """Point SSL_CERT_FILE at the system's roots when OpenSSL's defaults give none.

    Called by the launcher of a packaged build only. Returns a redacted note
    ({'source': ..., 'ca_certs': n, 'ms': t}) or None when nothing was changed."""
    if env.get('SSL_CERT_FILE') or env.get('SSL_CERT_DIR'):
        return None
    start = time.perf_counter()
    if usable():
        return None
    found = find(platform)
    if found is None:
        return {'source': None, 'ca_certs': 0, 'ms': round((time.perf_counter()-start)*1000, 1)}
    kind, value = found
    path = value if kind == 'file' else str(write_pem(Path(cache_dir) / 'tls', value))
    count = loaded(path)
    if count:
        env['SSL_CERT_FILE'] = path
    return {'source': kind, 'ca_certs': count, 'ms': round((time.perf_counter()-start)*1000, 1)}
