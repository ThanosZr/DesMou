"""Owner of a loopback TCP peer (Linux), for the one-time launch claims (D080).

The session credential never appears on a command line. A launched window receives only a
one-time ticket, and on Linux the claim that exchanges it is accepted only from a socket
owned by this account. Linux lists the owner of every TCP socket in /proc/net/tcp and
/proc/net/tcp6; that is the only table read, and only addresses, ports and uids are compared.
On Windows and macOS the owner of a TCP peer is not looked up (documented limitation).
"""
import os
import socket
import struct
import sys

TABLES = ('/proc/net/tcp', '/proc/net/tcp6')


def _ipv4(host, port):
    return '%08X:%04X' % (struct.unpack('=I', socket.inet_aton(host))[0], port)


def _ipv6(host, port):
    words = struct.unpack('=4I', socket.inet_pton(socket.AF_INET6, '::ffff:' + host))
    return ''.join('%08X' % word for word in words) + ':%04X' % port


def peer_uid(client, server, tables=TABLES):
    """uid that owns the socket whose local end is `client` and remote end `server`
    (IPv4 loopback, also as an IPv4-mapped IPv6 socket), or None if no row matches."""
    for table, form in zip(tables, (_ipv4, _ipv6)):
        local, remote = form(*client), form(*server)
        try:
            rows = open(table, encoding='ascii')
        except FileNotFoundError:
            continue
        with rows:
            next(rows, None)
            for row in rows:
                cols = row.split()
                if len(cols) > 7 and cols[1] == local and cols[2] == remote:
                    return int(cols[7])
    return None


def same_user(client, server, platform=None, tables=TABLES, uid=None):
    """True when the loopback peer belongs to this account. Linux only; a failed or empty
    lookup on Linux is a refusal. Other platforms return True (owner not checked)."""
    platform = sys.platform if platform is None else platform
    if not platform.startswith('linux'):
        return True
    try:
        owner = peer_uid(client, server, tables)
    except (OSError, ValueError, UnicodeDecodeError):
        return False
    return owner is not None and owner == (os.geteuid() if uid is None else uid)
