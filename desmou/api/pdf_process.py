"""Cooperative supervision of disposable raster subprocesses."""
import select
import socket
import subprocess
import time
import tempfile
from contextlib import nullcontext


class RenderCancelled(OSError):
    """The request ended before the raster could be delivered."""


class RenderTimeout(OSError):
    """The child exceeded its wall-clock deadline and was killed."""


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


def supervise(command, data, output, env, cancelled, timeout=12, buffered_input=False, errors=None):
    """Bound wall time and reap the child before releasing its admission slot.

    `errors` is a parent-owned file for the child's stderr (diagnostic mode only); by
    default the child's stderr is discarded."""
    if cancelled():
        raise RenderCancelled('PDF request cancelled')
    deadline = time.monotonic() + timeout
    # Avoid blocking Windows pipe writes for large PDF inputs.
    with (tempfile.TemporaryFile() if buffered_input else nullcontext()) as source:
        if source is not None:
            source.write(data)
            source.seek(0)
        if cancelled():
            raise RenderCancelled('PDF request cancelled')
        with subprocess.Popen(command, stdin=source if source is not None else subprocess.PIPE,
                              stdout=output, stderr=subprocess.DEVNULL if errors is None else errors,
                              env=env) as child:
            pending = None if source is not None else data
            try:
                while True:
                    if cancelled():
                        raise RenderCancelled('PDF request cancelled')
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise RenderTimeout('PDF renderer timed out')
                    try:
                        # Short bounded waits reduce cancellation and completion quantization
                        # without adding a permanent polling thread or weakening isolation.
                        child.communicate(input=pending, timeout=min(.015, remaining))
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
