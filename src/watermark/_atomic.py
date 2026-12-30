"""File locking and atomic replacement for shared on-disk state."""

from __future__ import annotations

import fcntl
import os
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def locked(path: Path) -> Iterator[None]:
    """Serialize writers on a stable sibling lock file, even when the target is replaced.

    Keep the lock file in place so waiting and arriving writers lock the same inode.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_name(path.name + ".lock").open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def replace_atomic(dst: Path, fill: Callable[[Path], object]) -> None:
    """Write ``dst`` through a sibling temp file and ``os.replace`` it into place.

    ``fill(tmp_path)`` writes the content. An interruption leaves the old ``dst`` (or none),
    never a partial file a later run would take for a complete one.
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dst.parent, prefix=f"{dst.name}.", suffix=".part")
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        fill(tmp)
        os.replace(tmp, dst)
    finally:
        tmp.unlink(missing_ok=True)
