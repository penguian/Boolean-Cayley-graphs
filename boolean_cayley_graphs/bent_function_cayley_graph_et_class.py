r"""
Digest-based extended-translation Cayley graph classification
=============================================================

The ``bent_function_cayley_graph_et_class`` module defines
``BentFunctionCayleyGraphETClass``, which classifies the Cayley graphs of
bent functions (and optionally their duals) within an extended translation
equivalence class using 128-bit BLAKE2b digests of canonical ``graph6`` strings
and NumPy arrays.

AUTHORS:

- Paul Leopardi (2026-12-19): initial version

EXAMPLES:

::

    sage: from boolean_cayley_graphs.bent_function import BentFunction
    sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
    ....:     BentFunctionCayleyGraphETClass)
    sage: R2.<x0,x1> = BooleanPolynomialRing(2)
    sage: f = BentFunction(x0*x1 + x1)
    sage: c = BentFunctionCayleyGraphETClass.from_function(f)
    sage: c.dim, len(c.cayley_graph_dict), c.algorithm
    (2, 2, 'sage')
    sage: sorted(c.cayley_graph_dict.values())
    ['CK', 'C~']
    sage: c.bent_cayley_graph_digest_matrix.dtype
    dtype('V16')
    sage: c.weight_class_matrix.dtype
    dtype('uint8')
"""
#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from datetime import datetime
import glob
from sys import stdout

import numpy as np
from sage.matrix.constructor import matrix
from sage.misc.persist import load

from boolean_cayley_graphs.bent_function import BentFunction
from boolean_cayley_graphs.bent_function_cayley_graph_base import (
    BentFunctionCayleyGraphBase,
    default_algorithm,
)
from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
    BentFunctionCayleyGraphClassPart,
    BentFunctionCayleyGraphClassification,
)
from boolean_cayley_graphs.graph_digest import (
    DIGEST_DTYPE,
    DIGEST_SIZE,
    ShelveGraph6Store,
    entry_to_graph6,
    record_graph6,
)
from boolean_cayley_graphs.saveable import Saveable
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = ["BentFunctionCayleyGraphETClass"]


class BentFunctionCayleyGraphETClass(BentFunctionCayleyGraphBase, Saveable):
    r"""
    Classification of the Cayley graphs within the extended translation
    equivalence class of a bent function, keyed by 128-bit BLAKE2b digests.

    Supports both complete classifications (``c_start=0``, ``c_stop=2**dim``)
    and partial row slices ``[c_start, c_stop)``.

    ATTRIBUTES:

    - ``algebraic_normal_form`` -- Sage ``BooleanPolynomial``.
    - ``cayley_graph_dict`` -- ``dict[bytes, str]`` mapping 16-byte BLAKE2b
      digests to canonical ``graph6`` strings.
    - ``bent_cayley_graph_digest_matrix`` -- NumPy array of shape ``(c_len, v)``
      and dtype ``'V16'``.
    - ``dual_cayley_graph_digest_matrix`` -- NumPy array of shape ``(c_len, v)``
      and dtype ``'V16'``, or ``None``.
    - ``weight_class_matrix`` -- NumPy ``uint8`` array of shape ``(c_len, v)``
      with entries in ``{0, 1}``.
    - ``c_start`` -- ``int``, first ``c`` index stored.
    - ``algorithm`` -- ``str | None``, canonical-labelling algorithm used
      (``None`` when converted from a legacy classification without provenance).
    """

    def __init__(
        self,
        algebraic_normal_form,
        cayley_graph_dict: dict[bytes, str],
        bent_cayley_graph_digest_matrix: np.ndarray,
        weight_class_matrix: np.ndarray,
        dual_cayley_graph_digest_matrix: np.ndarray | None = None,
        c_start: int = 0,
        algorithm: str | None = default_algorithm,
    ) -> None:
        r"""
        Construct and validate a ``BentFunctionCayleyGraphETClass``.
        """
        dim = int(algebraic_normal_form.parent().ngens())
        v = 1 << dim

        cg_dict = dict(cayley_graph_dict)
        for key, value in cg_dict.items():
            if not isinstance(key, bytes) or len(key) != DIGEST_SIZE:
                raise ValueError(
                    f"cayley_graph_dict keys must be bytes of length {DIGEST_SIZE}"
                )
            if not isinstance(value, str):
                raise ValueError("cayley_graph_dict values must be str graph6 strings")

        bent_mat = np.asarray(bent_cayley_graph_digest_matrix)
        if bent_mat.ndim != 2 or bent_mat.shape[1] != v or bent_mat.dtype != DIGEST_DTYPE:
            raise ValueError(
                f"bent_cayley_graph_digest_matrix must have shape (c_len, {v}) "
                f"and dtype {DIGEST_DTYPE}; got shape {bent_mat.shape}, dtype {bent_mat.dtype}"
            )

        wc_raw = np.asarray(weight_class_matrix)
        if wc_raw.shape != bent_mat.shape or not np.issubdtype(wc_raw.dtype, np.integer):
            raise ValueError(
                f"weight_class_matrix must be an integer array with shape {bent_mat.shape}; "
                f"got shape {wc_raw.shape}, dtype {wc_raw.dtype}"
            )
        if wc_raw.size > 0 and not np.all((wc_raw == 0) | (wc_raw == 1)):
            raise ValueError("weight_class_matrix entries must be 0 or 1")
        wc_mat = wc_raw.astype(np.uint8, copy=True)

        dual_mat: np.ndarray | None = None
        if dual_cayley_graph_digest_matrix is not None:
            dual_mat = np.asarray(dual_cayley_graph_digest_matrix)
            if dual_mat.shape != bent_mat.shape or dual_mat.dtype != DIGEST_DTYPE:
                raise ValueError(
                    f"dual_cayley_graph_digest_matrix must have shape {bent_mat.shape} "
                    f"and dtype {DIGEST_DTYPE}; got shape {dual_mat.shape}, dtype {dual_mat.dtype}"
                )

        c_start_int = int(c_start)
        c_stop = c_start_int + int(bent_mat.shape[0])
        if not (0 <= c_start_int <= c_stop <= v):
            raise ValueError(f"Invalid row range [{c_start_int}, {c_stop}) for dim={dim}")

        for elem in np.unique(bent_mat):
            if elem.tobytes() not in cg_dict:
                raise ValueError(
                    f"Digest {elem.tobytes().hex()} in bent matrix missing from cayley_graph_dict"
                )
        if dual_mat is not None:
            for elem in np.unique(dual_mat):
                if elem.tobytes() not in cg_dict:
                    raise ValueError(
                        f"Digest {elem.tobytes().hex()} in dual matrix missing from cayley_graph_dict"
                    )

        if algorithm is not None and not isinstance(algorithm, str):
            raise ValueError("algorithm must be a str or None")

        self.algebraic_normal_form = algebraic_normal_form
        self.cayley_graph_dict = cg_dict
        self.bent_cayley_graph_digest_matrix = bent_mat
        self.dual_cayley_graph_digest_matrix = dual_mat
        self.weight_class_matrix = wc_mat
        self.c_start = c_start_int
        self.algorithm = algorithm

    def _matrix_nrows(self) -> int:
        return int(self.weight_class_matrix.shape[0])

    def cayley_graph_keys(self) -> list[bytes]:
        r"""
        Return the canonical sorted list of 16-byte digest keys.
        """
        return sorted(self.cayley_graph_dict)

    def graph6_for_key(self, key: bytes) -> str:
        r"""
        Return the canonical ``graph6`` string for digest ``key``.
        """
        return self.cayley_graph_dict[key]

    def _digest_matrix_to_sage_index_matrix(self, digest_mat: np.ndarray):
        keys = self.cayley_graph_keys()
        key_to_idx = {k: i for i, k in enumerate(keys)}
        rows, cols = digest_mat.shape
        out = matrix(rows, cols)
        for r in range(rows):
            for c in range(cols):
                out[r, c] = key_to_idx[digest_mat[r, c].tobytes()]
        return out

    def bent_index_matrix(self):
        r"""
        Return a Sage integer matrix mapping each entry to its index in
        ``self.cayley_graph_keys()``.
        """
        return self._digest_matrix_to_sage_index_matrix(
            self.bent_cayley_graph_digest_matrix
        )

    def dual_index_matrix(self):
        r"""
        Return a Sage integer matrix of dual class indices in
        ``self.cayley_graph_keys()``, or ``None``.
        """
        if self.dual_cayley_graph_digest_matrix is None:
            return None
        return self._digest_matrix_to_sage_index_matrix(
            self.dual_cayley_graph_digest_matrix
        )

    def _repr_(self) -> str:
        if self.is_complete:
            return (
                f"{type(self).__name__}.from_function("
                f"BentFunction({self.algebraic_normal_form!r}))"
            )
        return (
            f"{type(self).__name__}.from_function("
            f"BentFunction({self.algebraic_normal_form!r}, "
            f"c_start={self.c_start!r}, c_stop={self.c_stop!r}))"
        )

    @classmethod
    def from_function(
        cls,
        bentf: BentFunction,
        list_dual_graphs: bool = True,
        c_start: int = 0,
        c_stop: int | None = None,
        limited_memory: bool = False,
        algorithm: str = default_algorithm,
    ) -> "BentFunctionCayleyGraphETClass":
        r"""
        Construct a classification from ``bentf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1 + x0 + x1)
            sage: c = BentFunctionCayleyGraphETClass.from_function(f)
            sage: c.is_complete
            True
            sage: c.dual_cayley_graph_digest_matrix is not None
            True
            sage: c_nodual = BentFunctionCayleyGraphETClass.from_function(
            ....:     f, list_dual_graphs=False)
            sage: c_nodual.dual_cayley_graph_digest_matrix is None
            True
        """
        timing = controls.timing

        dim = bentf.nvariables()
        v = 1 << dim
        c_start, c_stop = cls._resolve_c_bounds(v, c_start, c_stop)
        algebraic_normal_form = bentf.algebraic_normal_form()

        c_len = c_stop - c_start
        bent_mat = np.empty((c_len, v), dtype=DIGEST_DTYPE)
        dual_mat = np.empty((c_len, v), dtype=DIGEST_DTYPE) if list_dual_graphs else None
        wc_mat = np.empty((c_len, v), dtype=np.uint8)

        use_shelve = dim > 8 or (dim == 8 and limited_memory)

        def populate(store) -> None:
            prev_b = None

            def on_b(b: int) -> None:
                print(datetime.now(), b, len(store))
                stdout.flush()

            for b, c, wc, cg_g6, dg_g6 in cls._iter_extended_translates(
                bentf,
                list_dual_graphs=list_dual_graphs,
                c_start=c_start,
                c_stop=c_stop,
                algorithm=algorithm,
                progress_callback=on_b,
            ):
                if use_shelve and prev_b is not None and b != prev_b:
                    store.sync()
                prev_b = b

                row = c - c_start
                bent_mat[row, b] = np.void(record_graph6(store, cg_g6))
                wc_mat[row, b] = wc
                if list_dual_graphs and dual_mat is not None and dg_g6 is not None:
                    dual_mat[row, b] = np.void(record_graph6(store, dg_g6))

            if use_shelve and prev_b is not None:
                store.sync()

        if use_shelve:
            with ShelveGraph6Store() as shelf_store:
                populate(shelf_store)
                cg_dict = shelf_store.to_dict()
        else:
            cg_dict = {}
            populate(cg_dict)

        cls._check_sdp_design_matrix(bentf, wc_mat, c_start, c_stop)

        if timing:
            print(datetime.now())
            stdout.flush()

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            cayley_graph_dict=cg_dict,
            bent_cayley_graph_digest_matrix=bent_mat,
            dual_cayley_graph_digest_matrix=dual_mat,
            weight_class_matrix=wc_mat,
            c_start=c_start,
            algorithm=algorithm,
        )

    @classmethod
    def from_parts(
        cls,
        prefix_basename: str,
        dir: str | None = None,
    ) -> "BentFunctionCayleyGraphETClass":
        r"""
        Assemble a complete classification from saved partial ``.sobj`` files.

        Because matrix entries are content-addressed digests, row slices are
        copied directly with zero index remapping.

        EXAMPLES:

        ::

            sage: import os.path
            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1 + x0 + x1)
            sage: prefix = tmp_filename()
            sage: dname = os.path.dirname(prefix)
            sage: bname = os.path.basename(prefix)
            sage: for row in range(4):
            ....:     part = BentFunctionCayleyGraphETClass.from_function(
            ....:         f, c_start=row, c_stop=row+1)
            ....:     part.save_mangled(f"{bname}_{row}", dir=dname)
            sage: full = BentFunctionCayleyGraphETClass.from_parts(bname, dir=dname)
            sage: full == BentFunctionCayleyGraphETClass.from_function(f)
            True
            sage: for row in range(4):
            ....:     BentFunctionCayleyGraphETClass.remove_mangled(f"{bname}_{row}", dir=dname)

        TESTS:

        Test ``from_parts`` with ``list_dual_graphs=False``:

        ::

            sage: import os.path
            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1 + x0 + x1)
            sage: prefix = tmp_filename()
            sage: dname = os.path.dirname(prefix)
            sage: bname = os.path.basename(prefix)
            sage: for start, stop in [(0, 2), (2, 4)]:
            ....:     part = BentFunctionCayleyGraphETClass.from_function(
            ....:         f, list_dual_graphs=False, c_start=start, c_stop=stop)
            ....:     part.save_mangled(f"{bname}_{start}", dir=dname)
            sage: full = BentFunctionCayleyGraphETClass.from_parts(bname, dir=dname)
            sage: full == BentFunctionCayleyGraphETClass.from_function(f, list_dual_graphs=False)
            True
            sage: for start in (0, 2):
            ....:     BentFunctionCayleyGraphETClass.remove_mangled(f"{bname}_{start}", dir=dname)

        Test that ``from_parts`` rejects parts with mismatched canonical-labelling
        algorithms (``"sage"`` vs ``None``):

        ::

            sage: import os.path
            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1 + x0 + x1)
            sage: prefix = tmp_filename()
            sage: dname = os.path.dirname(prefix)
            sage: bname = os.path.basename(prefix)
            sage: part0 = BentFunctionCayleyGraphETClass.from_function(
            ....:     f, c_start=0, c_stop=2, algorithm="sage")
            sage: part1_legacy = BentFunctionCayleyGraphETClass.from_function(
            ....:     f, c_start=2, c_stop=4, algorithm="sage").to_legacy()
            sage: part1 = BentFunctionCayleyGraphETClass.from_legacy(part1_legacy)
            sage: part0.save_mangled(f"{bname}_0", dir=dname)
            sage: part1.save_mangled(f"{bname}_2", dir=dname)
            sage: BentFunctionCayleyGraphETClass.from_parts(bname, dir=dname)
            Traceback (most recent call last):
            ...
            ValueError: Inconsistent canonical-labelling algorithm ...
            sage: for start in (0, 2):
            ....:     BentFunctionCayleyGraphETClass.remove_mangled(
            ....:         f"{bname}_{start}", dir=dname)

        Test that ``from_parts`` rejects parts mixing ``"sage"`` and ``"bliss"``:

        ::

            sage: import os.path
            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R4.<x0,x1,x2,x3> = BooleanPolynomialRing(4)
            sage: f = BentFunction(x0*x1 + x2*x3)
            sage: prefix = tmp_filename()
            sage: dname = os.path.dirname(prefix)
            sage: bname = os.path.basename(prefix)
            sage: part0 = BentFunctionCayleyGraphETClass.from_function(  # optional - bliss
            ....:     f, c_start=0, c_stop=8, algorithm="sage")
            sage: part1 = BentFunctionCayleyGraphETClass.from_function(  # optional - bliss
            ....:     f, c_start=8, c_stop=16, algorithm="bliss")
            sage: part0.save_mangled(f"{bname}_0", dir=dname)  # optional - bliss
            sage: part1.save_mangled(f"{bname}_8", dir=dname)  # optional - bliss
            sage: BentFunctionCayleyGraphETClass.from_parts(bname, dir=dname)  # optional - bliss
            Traceback (most recent call last):
            ...
            ValueError: Inconsistent canonical-labelling algorithm ...
            sage: for start in (0, 8):  # optional - bliss
            ....:     BentFunctionCayleyGraphETClass.remove_mangled(
            ....:         f"{bname}_{start}", dir=dname)
        """
        mangled_prefix = cls.mangled_name(prefix_basename, dir=dir)
        file_name_list = sorted(glob.glob(mangled_prefix + "_[0-9]*.sobj"))
        if not file_name_list:
            raise FileNotFoundError(f"No part files found matching {mangled_prefix}_[0-9]*.sobj")

        first = load(file_name_list[0])
        anf = first.algebraic_normal_form
        dim = int(anf.parent().ngens())
        v = 1 << dim
        list_dual_graphs = first.dual_cayley_graph_digest_matrix is not None
        algorithm = first.algorithm

        bent_mat = np.empty((v, v), dtype=DIGEST_DTYPE)
        dual_mat = np.empty((v, v), dtype=DIGEST_DTYPE) if list_dual_graphs else None
        wc_mat = np.empty((v, v), dtype=np.uint8)
        covered = np.zeros(v, dtype=bool)
        merged_dict: dict[bytes, str] = {}

        for idx, path in enumerate(file_name_list):
            part = first if idx == 0 else load(path)
            if part.algebraic_normal_form != anf:
                raise ValueError(f"Mismatched algebraic_normal_form in {path}")
            if (part.dual_cayley_graph_digest_matrix is not None) != list_dual_graphs:
                raise ValueError(f"Inconsistent dual matrix presence in {path}")
            if part.algorithm != algorithm:
                raise ValueError(
                    f"Inconsistent canonical-labelling algorithm in {path}: "
                    f"expected {algorithm!r}, got {part.algorithm!r}"
                )

            for d, g6 in part.cayley_graph_dict.items():
                existing = merged_dict.get(d)
                if existing is not None and existing != g6:
                    raise ValueError(f"Digest collision for {d.hex()} merging {path}")
                merged_dict[d] = g6

            start = int(part.c_start)
            stop = int(part.c_stop)
            if np.any(covered[start:stop]):
                raise ValueError(f"Overlapping row range [{start}, {stop}) in {path}")
            covered[start:stop] = True
            bent_mat[start:stop, :] = part.bent_cayley_graph_digest_matrix
            if list_dual_graphs and dual_mat is not None:
                dual_mat[start:stop, :] = part.dual_cayley_graph_digest_matrix
            wc_mat[start:stop, :] = part.weight_class_matrix

        if not np.all(covered):
            missing = np.where(~covered)[0].tolist()
            raise ValueError(f"Parts do not cover all rows [0, {v}); missing {missing}")

        return cls(
            algebraic_normal_form=anf,
            cayley_graph_dict=merged_dict,
            bent_cayley_graph_digest_matrix=bent_mat,
            dual_cayley_graph_digest_matrix=dual_mat,
            weight_class_matrix=wc_mat,
            c_start=0,
            algorithm=algorithm,
        )

    @classmethod
    def from_legacy(
        cls,
        legacy_obj,
        algorithm: str | None = None,
        recanonicalize: str | None = None,
    ) -> "BentFunctionCayleyGraphETClass":
        r"""
        Convert a legacy ``BentFunctionCayleyGraphClassification`` or
        ``BentFunctionCayleyGraphClassPart`` losslessly.

        If ``recanonicalize`` is specified (``"sage"`` or ``"bliss"``), every
        stored graph is re-canonicalized with that algorithm and ``self.algorithm``
        is set to ``recanonicalize``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
            ....:     BentFunctionCayleyGraphClassification)
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1 + x1)
            sage: legacy = BentFunctionCayleyGraphClassification.from_function(f)
            sage: modern = BentFunctionCayleyGraphETClass.from_legacy(legacy)
            sage: modern.algorithm is None
            True
            sage: roundtrip = modern.to_legacy()
            sage: sorted(roundtrip.cayley_graph_class_list) == sorted(legacy.cayley_graph_class_list)
            True
            sage: recan = BentFunctionCayleyGraphETClass.from_legacy(legacy, recanonicalize="sage")
            sage: recan.algorithm
            'sage'
            sage: sorted(recan.cayley_graph_dict.values()) == sorted(legacy.cayley_graph_class_list)
            True
        """
        if not isinstance(
            legacy_obj,
            (BentFunctionCayleyGraphClassification, BentFunctionCayleyGraphClassPart),
        ):
            raise TypeError(
                f"Expected legacy BentFunctionCayleyGraph classification, got {type(legacy_obj).__name__}"
            )

        if recanonicalize is not None:
            if recanonicalize not in ("sage", "bliss"):
                raise ValueError(
                    f"recanonicalize must be 'sage', 'bliss', or None; got {recanonicalize!r}"
                )
            if algorithm is not None and algorithm != recanonicalize:
                raise ValueError(
                    f"Conflicting algorithm={algorithm!r} and recanonicalize={recanonicalize!r}"
                )
            from sage.graphs.graph import Graph

            effective_algorithm: str | None = recanonicalize
        else:
            effective_algorithm = algorithm

        cg_dict: dict[bytes, str] = {}
        idx_to_digest: list[np.void] = []
        for entry in legacy_obj.cayley_graph_class_list:
            g6 = entry_to_graph6(entry)
            if recanonicalize is not None:
                g6 = Graph(g6).canonical_label(algorithm=recanonicalize).graph6_string()
            d = record_graph6(cg_dict, g6)
            idx_to_digest.append(np.void(d))

        lookup = np.array(idx_to_digest, dtype=DIGEST_DTYPE)
        bent_idx = np.asarray(legacy_obj.bent_cayley_graph_index_matrix, dtype=np.intp)
        bent_mat = lookup[bent_idx]

        dual_raw = legacy_obj.dual_cayley_graph_index_matrix
        dual_mat = (
            None
            if dual_raw is None
            else lookup[np.asarray(dual_raw, dtype=np.intp)]
        )
        wc_mat = np.asarray(legacy_obj.weight_class_matrix, dtype=np.uint8)
        c_start = int(getattr(legacy_obj, "c_start", 0))

        return cls(
            algebraic_normal_form=legacy_obj.algebraic_normal_form,
            cayley_graph_dict=cg_dict,
            bent_cayley_graph_digest_matrix=bent_mat,
            dual_cayley_graph_digest_matrix=dual_mat,
            weight_class_matrix=wc_mat,
            c_start=c_start,
            algorithm=effective_algorithm,
        )

    def to_legacy(self):
        r"""
        Convert back to a legacy ``BentFunctionCayleyGraphClassification`` (if
        complete) or ``BentFunctionCayleyGraphClassPart`` (if partial), ordered
        canonically by sorted digest keys.
        """
        keys = self.cayley_graph_keys()
        cg_list = [self.cayley_graph_dict[k] for k in keys]
        bent_idx = self.bent_index_matrix()
        dual_idx = self.dual_index_matrix()
        wc_mat = matrix(self.weight_class_matrix)

        if self.is_complete:
            return BentFunctionCayleyGraphClassification(
                algebraic_normal_form=self.algebraic_normal_form,
                cayley_graph_class_list=cg_list,
                bent_cayley_graph_index_matrix=bent_idx,
                dual_cayley_graph_index_matrix=dual_idx,
                weight_class_matrix=wc_mat,
            )
        return BentFunctionCayleyGraphClassPart(
            algebraic_normal_form=self.algebraic_normal_form,
            cayley_graph_class_list=cg_list,
            bent_cayley_graph_index_matrix=bent_idx,
            dual_cayley_graph_index_matrix=dual_idx,
            weight_class_matrix=wc_mat,
            c_start=self.c_start,
        )

    def __eq__(self, other) -> bool:
        r"""
        Test for strict equality between ``BentFunctionCayleyGraphETClass`` objects.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: c1 = BentFunctionCayleyGraphETClass.from_function(BentFunction(x0*x1))
            sage: c2 = BentFunctionCayleyGraphETClass.from_function(BentFunction([0,0,0,1]))
            sage: c1 == c2
            True
            sage: c1 == None
            False
            sage: c1.__eq__("not a classification")
            NotImplemented
        """
        if other is None:
            return False
        if not isinstance(other, BentFunctionCayleyGraphETClass):
            return NotImplemented
        dual_equal = (
            (
                self.dual_cayley_graph_digest_matrix is None
                and other.dual_cayley_graph_digest_matrix is None
            )
            or (
                self.dual_cayley_graph_digest_matrix is not None
                and other.dual_cayley_graph_digest_matrix is not None
                and np.array_equal(
                    self.dual_cayley_graph_digest_matrix,
                    other.dual_cayley_graph_digest_matrix,
                )
            )
        )
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and self.cayley_graph_dict == other.cayley_graph_dict
            and np.array_equal(
                self.bent_cayley_graph_digest_matrix,
                other.bent_cayley_graph_digest_matrix,
            )
            and dual_equal
            and np.array_equal(self.weight_class_matrix, other.weight_class_matrix)
            and self.c_start == other.c_start
            and self.algorithm == other.algorithm
        )
