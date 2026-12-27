"""Content-keyed cache of the bundle's embedding vectors, so an export embeds only new text.

Embedding was 93% of the production export (1,196 of 1,285 process-seconds over 14 sites,
measured 2026-12-27) and nearly all of it repeated work: a deploy re-encoded ~12,000 passages of
which, most days, none had changed since the deploy before.

**The key is the text plus everything that turns it into a vector** — the model and its pinned
revision, and the versions of the two libraries that tokenize and pool it. A hit is therefore the
vector this export would have computed. Bump any of those and every key misses, which is the
correct (slow, once) outcome; there is no invalidation to remember.

**One file per site per feed**, rewritten to hold exactly the vectors that export used. That is
what lets the web build's concurrent site exports share nothing and lock nothing, and what keeps
the cache the size of the corpus rather than the size of its history. A file whose contents would
not change is left untouched, so CI can tell "nothing new" from the bytes (``pages.yml``).

It is an accelerator and never an input: a missing, truncated or foreign file is a miss, and a
failed write costs the next export time, not this one its feed.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from watermark.logging import get_logger

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

log = get_logger(__name__)

_KEY_BYTES = hashlib.sha256().digest_size


def vector_key(fingerprint: str, text: str) -> bytes:
    """The cache key of ``text`` under the encoder ``fingerprint`` identifies."""
    return hashlib.sha256(f"{fingerprint}\0{text}".encode()).digest()


def _load(path: Path) -> dict[bytes, NDArray[np.float32]]:
    """The vectors in ``path``, or nothing if it is absent or not a cache file we wrote."""
    import numpy as np

    if not path.exists():
        return {}
    try:
        with np.load(path, allow_pickle=False) as data:
            keys, vectors = data["keys"], data["vectors"]
        if (
            keys.dtype != np.uint8
            or vectors.dtype != np.float32
            or vectors.ndim != 2
            or keys.shape != (len(vectors), _KEY_BYTES)
        ):
            raise ValueError(f"unexpected layout: keys {keys.shape}, vectors {vectors.shape}")
    except Exception as exc:  # any unreadable cache is a miss, never a failed export
        log.warning("vector_cache.unreadable", path=str(path), error=str(exc))
        return {}
    return {k.tobytes(): v for k, v in zip(keys, vectors, strict=True)}


def _store(path: Path, entries: dict[bytes, NDArray[np.float32]]) -> None:
    """Replace ``path`` with ``entries`` atomically, in key order so equal contents are equal bytes."""
    import numpy as np

    order = sorted(entries)
    keys = np.frombuffer(b"".join(order), dtype=np.uint8).reshape(len(order), _KEY_BYTES)
    vectors = np.stack([entries[k] for k in order])
    tmp: str | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}-")
        with os.fdopen(fd, "wb") as f:
            np.savez(f, keys=keys, vectors=vectors)
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("vector_cache.unwritable", path=str(path), error=str(exc))
        if tmp is not None:
            Path(tmp).unlink(missing_ok=True)


def encode_cached(
    texts: list[str],
    encode: Callable[[list[str]], Any],
    *,
    fingerprint: str,
    path: Path,
) -> list[NDArray[np.float32]]:
    """One vector per text, in order, calling ``encode`` once and only for text not in ``path``.

    ``encode`` is not called at all when everything hits, so a fully cached export never loads
    the model. ``path`` is left holding exactly the vectors returned here.
    """
    import numpy as np

    keys = [vector_key(fingerprint, t) for t in texts]
    cached = _load(path)
    missing = {k: t for k, t in zip(keys, texts, strict=True) if k not in cached}

    known = dict(cached)
    if missing:
        fresh = np.asarray(encode(list(missing.values())), dtype=np.float32)
        known.update(zip(missing, fresh, strict=True))

    used = {k: known[k] for k in keys}
    if used and used.keys() != cached.keys():
        _store(path, used)
    log.info("vector_cache.used", path=str(path), texts=len(texts), encoded=len(missing))
    return [used[k] for k in keys]
