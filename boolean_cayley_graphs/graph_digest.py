r"""
Content-addressed digests for canonical graph6 strings
======================================================

The ``graph_digest`` module defines helpers for computing fixed-size 128-bit
BLAKE2b digests of canonical ``graph6`` strings and storing ``graph6`` strings
keyed by those digests in memory or on disk via ``shelve``.

AUTHORS:

- Paul Leopardi (2026-12-19): initial version

EXAMPLES:

::

    sage: from boolean_cayley_graphs.graph_digest import (
    ....:     DIGEST_SIZE, graph6_digest, record_graph6)
    sage: d = graph6_digest("CK")
    sage: len(d) == DIGEST_SIZE
    True
    sage: store = {}
    sage: record_graph6(store, "CK") == d
    True
    sage: store[d]
    'CK'
"""
#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from collections.abc import Iterator, MutableMapping
import hashlib
import os
import shelve

import numpy as np
from sage.misc.temporary_file import tmp_filename

__all__ = [
    "DIGEST_SIZE",
    "DIGEST_DTYPE",
    "entry_to_graph6",
    "graph6_digest",
    "record_graph6",
    "ShelveGraph6Store",
]

DIGEST_SIZE: int = 16
DIGEST_DTYPE: np.dtype = np.dtype(f"V{DIGEST_SIZE}")


def entry_to_graph6(entry) -> str:
    r"""
    Normalize a legacy ``cayley_graph_class_list`` entry to a ``graph6`` string.

    Older ``.sobj`` files (such as ``psf_*.sobj``) store Sage ``Graph`` objects
    instead of ``graph6`` ASCII strings. Calling ``str()`` on a ``Graph`` would
    silently yield ``"Graph on N vertices"``, so this helper explicitly checks
    for ``str`` or ``graph6_string()``.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.graph_digest import entry_to_graph6
        sage: entry_to_graph6("CK")
        'CK'
        sage: entry_to_graph6(graphs.CompleteGraph(4))
        'C~'
        sage: entry_to_graph6(123)
        Traceback (most recent call last):
        ...
        TypeError: Expected graph6 str or Graph with graph6_string(), got Integer
    """
    if isinstance(entry, str):
        return entry
    if hasattr(entry, "graph6_string"):
        return entry.graph6_string()
    raise TypeError(
        f"Expected graph6 str or Graph with graph6_string(), got {type(entry).__name__}"
    )


def graph6_digest(g6: str) -> bytes:
    r"""
    Return the 128-bit BLAKE2b digest of a ``graph6`` ASCII string.

    INPUT:

    - ``g6`` -- string: a ``graph6`` encoding of a graph.

    OUTPUT:

    A ``bytes`` object of length ``DIGEST_SIZE`` (16 bytes).

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.graph_digest import (
        ....:     DIGEST_SIZE, graph6_digest)
        sage: d = graph6_digest("C~")
        sage: isinstance(d, bytes)
        True
        sage: len(d)
        16
        sage: d == graph6_digest("C~")
        True
        sage: d != graph6_digest("CK")
        True
    """
    return hashlib.blake2b(g6.encode("ascii"), digest_size=DIGEST_SIZE).digest()


def record_graph6(store: MutableMapping[bytes, str], g6: str) -> bytes:
    r"""
    Insert a ``graph6`` string into ``store`` keyed by its BLAKE2b digest.

    If the digest is already present in ``store``, verify that the stored
    string equals ``g6``; raise ``ValueError`` on a digest collision.

    INPUT:

    - ``store`` -- a ``MutableMapping[bytes, str]`` mapping digests to
      ``graph6`` strings.
    - ``g6`` -- string: a ``graph6`` encoding of a graph.

    OUTPUT:

    The 16-byte ``bytes`` digest key for ``g6``.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.graph_digest import (
        ....:     graph6_digest, record_graph6)
        sage: store = {}
        sage: d1 = record_graph6(store, "CK")
        sage: d2 = record_graph6(store, "CK")
        sage: d1 == d2 == graph6_digest("CK")
        True
        sage: len(store)
        1

    TESTS:

    Verify collision detection:

    ::

        sage: from boolean_cayley_graphs.graph_digest import (
        ....:     graph6_digest, record_graph6)
        sage: store = {graph6_digest("CK"): "C~"}
        sage: record_graph6(store, "CK")
        Traceback (most recent call last):
        ...
        ValueError: Digest collision for ...
    """
    digest = graph6_digest(g6)
    existing = store.get(digest)
    if existing is not None:
        if existing != g6:
            raise ValueError(f"Digest collision for {digest.hex()}")
        return digest
    store[digest] = g6
    return digest


class ShelveGraph6Store(MutableMapping[bytes, str]):
    r"""
    Context-managed ``shelve`` mapping from 16-byte digests to ``graph6`` strings.

    Keys are validated as 16-byte ``bytes`` objects and stored in ``shelve``
    as 32-character lowercase hexadecimal strings.

    EXAMPLES:

    ::

        sage: import glob
        sage: from boolean_cayley_graphs.graph_digest import (
        ....:     graph6_digest, record_graph6, ShelveGraph6Store)
        sage: with ShelveGraph6Store() as store:
        ....:     fname = store.filename
        ....:     d1 = record_graph6(store, "CK")
        ....:     d2 = record_graph6(store, "C~")
        ....:     (len(store), store[d1], d2 in store, sorted(store) == sorted([d1, d2]))
        (2, 'CK', True, True)
        sage: glob.glob(fname + "*")
        []

    TESTS:

    Verify that ``close()`` with an explicit ``filename`` and
    ``delete_on_close=True`` removes only the shelf files and does not delete
    unrelated sibling files sharing the same prefix, and handles glob
    metacharacters in ``filename`` safely:

    ::

        sage: import os, tempfile
        sage: from boolean_cayley_graphs.graph_digest import (
        ....:     record_graph6, ShelveGraph6Store)
        sage: with tempfile.TemporaryDirectory() as td:
        ....:     base = os.path.join(td, "store")
        ....:     sibling = os.path.join(td, "store_keep.txt")
        ....:     with open(sibling, "w") as fh:
        ....:         _ = fh.write("keep")
        ....:     with ShelveGraph6Store(filename=base, delete_on_close=True) as store:
        ....:         _ = record_graph6(store, "CK")
        ....:     sorted(os.listdir(td))
        ['store_keep.txt']
        sage: with tempfile.TemporaryDirectory() as td:
        ....:     meta = os.path.join(td, "store[1]")
        ....:     other = os.path.join(td, "store1")
        ....:     with open(other, "w") as fh:
        ....:         _ = fh.write("keep")
        ....:     with ShelveGraph6Store(filename=meta, delete_on_close=True) as store:
        ....:         _ = record_graph6(store, "CK")
        ....:     sorted(os.listdir(td))
        ['store1']
    """

    _BACKEND_SUFFIXES: dict[str, tuple[str, ...]] = {
        "dbm.sqlite3": ("", "-wal", "-shm", "-journal"),
        "dbm.gnu": ("",),
        "_gdbm": ("",),
        "dbm.ndbm": ("", ".db", ".dir", ".pag"),
        "_dbm": ("", ".db", ".dir", ".pag"),
        "dbm.dumb": ("", ".dat", ".dir", ".bak"),
    }
    _FALLBACK_SUFFIXES: tuple[str, ...] = (
        "", ".db", ".dat", ".dir", ".bak", ".pag", ".lck", "-shm", "-wal", "-journal",
    )

    def __init__(
        self,
        filename: str | None = None,
        delete_on_close: bool | None = None,
    ) -> None:
        r"""
        Open a ``shelve``-backed digest-to-``graph6`` store.

        INPUT:

        - ``filename`` -- string or ``None`` (default: ``None``). If ``None``,
          create a temporary file via ``tmp_filename``.
        - ``delete_on_close`` -- boolean or ``None`` (default: ``None``).
          If ``None``, delete files on ``close()`` when a temporary file was
          created, and keep them when an explicit ``filename`` was supplied.
        """
        if filename is None:
            self.filename = tmp_filename(ext=".g6store")
            self.delete_on_close = True if delete_on_close is None else bool(delete_on_close)
            flag = "n"
        else:
            self.filename = filename
            self.delete_on_close = False if delete_on_close is None else bool(delete_on_close)
            flag = "c"
        self._shelf = shelve.open(self.filename, flag=flag)
        self._backend_module = type(self._shelf.dict).__module__
        self._closed = False

    @staticmethod
    def _encode_key(key: bytes) -> str:
        if not isinstance(key, bytes) or len(key) != DIGEST_SIZE:
            raise TypeError(f"Digest key must be bytes of length {DIGEST_SIZE}")
        return key.hex()

    def _require_open(self) -> None:
        if self._closed:
            raise ValueError("ShelveGraph6Store is closed")

    def __getitem__(self, key: bytes) -> str:
        self._require_open()
        return self._shelf[self._encode_key(key)]

    def __setitem__(self, key: bytes, value: str) -> None:
        self._require_open()
        self._shelf[self._encode_key(key)] = value

    def __delitem__(self, key: bytes) -> None:
        self._require_open()
        del self._shelf[self._encode_key(key)]

    def __iter__(self) -> Iterator[bytes]:
        self._require_open()
        for hex_key in self._shelf:
            yield bytes.fromhex(hex_key)

    def __len__(self) -> int:
        self._require_open()
        return len(self._shelf)

    def sync(self) -> None:
        r"""
        Flush pending writes to disk.
        """
        self._require_open()
        self._shelf.sync()

    def to_dict(self) -> dict[bytes, str]:
        r"""
        Return an in-memory ``dict`` copy of all stored entries.
        """
        self._require_open()
        return {bytes.fromhex(hex_key): g6 for hex_key, g6 in self._shelf.items()}

    def close(self) -> None:
        r"""
        Close the underlying ``shelve`` database and remove temp files if configured.
        """
        if self._closed:
            return
        self._shelf.close()
        self._closed = True
        if self.delete_on_close:
            suffixes = self._BACKEND_SUFFIXES.get(
                self._backend_module, self._FALLBACK_SUFFIXES
            )
            for suffix in suffixes:
                file_name = self.filename + suffix
                if os.path.isfile(file_name):
                    os.remove(file_name)

    def __enter__(self) -> "ShelveGraph6Store":
        self._require_open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
