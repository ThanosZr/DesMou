"""Cooperative supervision of disposable raster subprocesses."""
import select
import socket
import subprocess
import time


class RenderCancelled(OSError):
    """The request ended before the raster could be delivered."""


def disconnected(connection):
    """Inspect a loopback HTTP connection without consuming any request bytes."""
    try:
        readable, _, exceptional = select.select([connection], [], [connection], 0)
        if exceptional:
            return True
        return bool(readable and not connection.recv(1, socket.MSG_PEEK))
    except (BlockingIOError, TimeoutError):
        return False
    except (OSError, ValueError):
        return True


def supervise(command, data, output, env, cancelled, timeout=12):
    """Bound wall time and reap the child before releasing its admission slot."""
    if cancelled():
        raise RenderCancelled('PDF request cancelled')
    deadline = time.monotonic() + timeout
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=output,
                          stderr=subprocess.DEVNULL, env=env) as child:
        pending = data
        try:
            while True:
                if cancelled():
                    raise RenderCancelled('PDF request cancelled')
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise OSError('PDF renderer timed out')
                try:
                    child.communicate(input=pending, timeout=min(.05, remaining))
                except subprocess.TimeoutExpired:
                    pending = None
                    continue
                if cancelled():
                    raise RenderCancelled('PDF request cancelled')
                return child.returncode
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()
