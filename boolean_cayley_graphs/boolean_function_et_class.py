r"""
NumPy-backed extended-translation classification of Boolean functions
===================================================================

The ``boolean_function_et_class`` module defines ``BooleanFunctionETClass``,
which stores exact ``tt_buffer`` bytes directly in a fixed-width NumPy void
array (``V{nbytes}``) alongside a local integer index matrix into a list of
general linear equivalence class representative ``tt_buffer`` values.

AUTHORS:

- Paul Leopardi (2026-12-19): initial version

EXAMPLES:

::

    sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
    sage: from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
    sage: R2.<x0,x1> = BooleanPolynomialRing(2)
    sage: f = BooleanFunctionImproved(x0*x1 + x1)
    sage: c = BooleanFunctionETClass.from_function(f)
    sage: c.dim, c.num_boolean_functions, c.num_general_linear_classes
    (2, 4, 2)
    sage: c.boolean_function_matrix.dtype
    dtype('V1')
    sage: c.general_linear_class_index_matrix.dtype
    dtype('uint16')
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

from boolean_cayley_graphs.boolean_function_et_base import (
    BooleanFunctionETBase,
    _GLClassifier,
)
from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
    BooleanFunctionExtendedTranslateClassPart,
    BooleanFunctionExtendedTranslateClassification,
)
from boolean_cayley_graphs.boolean_function_general_linear_class import (
    BooleanFunctionGeneralLinearClass,
)
from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
from boolean_cayley_graphs.containers import List
from boolean_cayley_graphs.saveable import Saveable
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = ["BooleanFunctionETClass"]


class BooleanFunctionETClass(BooleanFunctionETBase, Saveable):
    r"""
    Extended-translation classification of a Boolean function using raw
    ``tt_buffer`` byte matrices and local general linear class indices.

    Supports both complete classifications (``c_start=0``, ``c_stop=2**dim``)
    and partial row slices ``[c_start, c_stop)``.

    ATTRIBUTES:

    - ``algebraic_normal_form`` -- Sage ``BooleanPolynomial``.
    - ``boolean_function_matrix`` -- NumPy array of shape ``(c_len, v)`` and
      dtype ``'V{nbytes}'`` containing exact ``tt_buffer`` bytes.
    - ``general_linear_class_list`` -- ``list[bytes]`` of representative
      ``tt_buffer`` byte strings.
    - ``general_linear_class_index_matrix`` -- integer NumPy array
      (``uint16`` or ``int32``) of shape ``(c_len, v)`` indexing into
      ``general_linear_class_list``.
    - ``c_start`` -- ``int``, first ``c`` index stored.
    """

    def __init__(
        self,
        algebraic_normal_form,
        boolean_function_matrix: np.ndarray,
        general_linear_class_list: list[bytes],
        general_linear_class_index_matrix: np.ndarray,
        c_start: int = 0,
    ) -> None:
        r"""
        Construct and validate a ``BooleanFunctionETClass``.
        """
        dim = int(algebraic_normal_form.parent().ngens())
        v = 1 << dim
        expected_bf_dtype = self._tt_dtype(dim)
        expected_nbytes = expected_bf_dtype.itemsize

        bf_mat = np.asarray(boolean_function_matrix)
        if bf_mat.ndim != 2 or bf_mat.shape[1] != v or bf_mat.dtype != expected_bf_dtype:
            raise ValueError(
                f"boolean_function_matrix must have shape (c_len, {v}) "
                f"and dtype {expected_bf_dtype}; got shape {bf_mat.shape}, dtype {bf_mat.dtype}"
            )

        gl_list = list(general_linear_class_list)
        for buf in gl_list:
            if not isinstance(buf, bytes) or len(buf) != expected_nbytes:
                raise ValueError(
                    f"general_linear_class_list entries must be bytes of length {expected_nbytes}"
                )

        gl_idx = np.asarray(general_linear_class_index_matrix)
        if gl_idx.shape != bf_mat.shape or not np.issubdtype(gl_idx.dtype, np.integer):
            raise ValueError(
                f"general_linear_class_index_matrix must be an integer array with shape "
                f"{bf_mat.shape}; got shape {gl_idx.shape}, dtype {gl_idx.dtype}"
            )
        if gl_idx.size > 0 and (int(gl_idx.min()) < 0 or int(gl_idx.max()) >= len(gl_list)):
            raise ValueError("general_linear_class_index_matrix contains out-of-range indices")

        c_start_int = int(c_start)
        c_stop = c_start_int + int(bf_mat.shape[0])
        if not (0 <= c_start_int <= c_stop <= v):
            raise ValueError(f"Invalid row range [{c_start_int}, {c_stop}) for dim={dim}")

        idx_dtype = np.uint16 if len(gl_list) <= 65535 else np.int32
        self.algebraic_normal_form = algebraic_normal_form
        self.boolean_function_matrix = bf_mat
        self.general_linear_class_list = gl_list
        self.general_linear_class_index_matrix = gl_idx.astype(idx_dtype, copy=True)
        self.c_start = c_start_int

    def _matrix_nrows(self) -> int:
        return int(self.boolean_function_matrix.shape[0])

    def distinct_boolean_function_buffers(self) -> list[bytes]:
        r"""
        Return sorted unique ``tt_buffer`` byte strings in ``boolean_function_matrix``.
        """
        return [elem.tobytes() for elem in np.unique(self.boolean_function_matrix)]

    def boolean_function_at(self, c: int, b: int) -> BooleanFunctionImproved:
        r"""
        Return the ``BooleanFunctionImproved`` at grid position ``(c, b)``.
        """
        buf = self.boolean_function_matrix[c - self.c_start, b].tobytes()
        return BooleanFunctionImproved.from_tt_buffer(self.dim, buf)

    def boolean_function_plot_matrix(self):
        r"""
        Return a Sage integer matrix of sorted distinct-function indices for plotting.
        """
        _, inv = np.unique(self.boolean_function_matrix, return_inverse=True)
        return matrix(inv.reshape(self.boolean_function_matrix.shape))

    def general_linear_class_rep(self, idx: int) -> BooleanFunctionGeneralLinearClass:
        r"""
        Return the representative ``BooleanFunctionGeneralLinearClass`` for ``idx``.
        """
        return BooleanFunctionGeneralLinearClass.from_tt_buffer(
            self.dim, self.general_linear_class_list[idx]
        )

    def _repr_(self) -> str:
        if self.is_complete:
            return (
                f"{type(self).__name__}.from_function("
                f"BooleanFunctionImproved({self.algebraic_normal_form!r}))"
            )
        return (
            f"{type(self).__name__}.from_function("
            f"BooleanFunctionImproved({self.algebraic_normal_form!r}, "
            f"c_start={self.c_start!r}, c_stop={self.c_stop!r}))"
        )

    @classmethod
    def _canonicalize_gl_classes(
        cls,
        bf_mat: np.ndarray,
        gl_list: list[bytes],
        gl_idx: np.ndarray,
    ) -> tuple[list[bytes], np.ndarray]:
        r"""
        Replace each GL representative by the minimum ``tt_buffer`` in its class
        and sort classes by representative bytes.
        """
        if not gl_list:
            return gl_list, gl_idx

        class_entries: list[tuple[bytes, int]] = []
        for old_idx in range(len(gl_list)):
            members = bf_mat[gl_idx == old_idx]
            rep_buf = (
                min(elem.tobytes() for elem in members)
                if members.size > 0
                else gl_list[old_idx]
            )
            class_entries.append((rep_buf, old_idx))

        class_entries.sort(key=lambda pair: pair[0])
        new_gl_list = [buf for buf, _ in class_entries]
        remap = np.empty(len(gl_list), dtype=gl_idx.dtype)
        for new_idx, (_, old_idx) in enumerate(class_entries):
            remap[old_idx] = new_idx
        return new_gl_list, remap[gl_idx]

    @classmethod
    def from_function(
        cls,
        boolf: BooleanFunctionImproved,
        c_start: int = 0,
        c_stop: int | None = None,
        canonicalize_gl: bool = False,
    ) -> "BooleanFunctionETClass":
        r"""
        Construct a ``BooleanFunctionETClass`` from ``boolf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BooleanFunctionImproved(x0*x1 + x0 + x1)
            sage: c = BooleanFunctionETClass.from_function(f)
            sage: c.num_boolean_functions, c.num_general_linear_classes
            (4, 2)
            sage: c_can = BooleanFunctionETClass.from_function(f, canonicalize_gl=True)
            sage: c_can.general_linear_class_list == sorted(c_can.general_linear_class_list)
            True
        """
        timing = controls.timing

        dim = boolf.nvariables()
        v = 1 << dim
        c_start, c_stop = cls._resolve_c_bounds(v, c_start, c_stop)
        algebraic_normal_form = boolf.algebraic_normal_form()

        c_len = c_stop - c_start
        bf_dtype = cls._tt_dtype(dim)
        bf_mat = np.empty((c_len, v), dtype=bf_dtype)
        gl_idx_list = np.empty((c_len, v), dtype=np.int32)
        classifier = _GLClassifier()

        def on_b(b: int) -> None:
            print(datetime.now(), b, len(classifier.rep_buffers))
            stdout.flush()

        for b, c, bf_tt, tt_buf in cls._iter_zero_translates(
            boolf,
            c_start=c_start,
            c_stop=c_stop,
            progress_callback=on_b,
        ):
            row = c - c_start
            bf_mat[row, b] = np.void(tt_buf)
            gl_idx_list[row, b] = classifier.classify(bf_tt, tt_buf)

        gl_list = classifier.rep_buffers
        idx_dtype = np.uint16 if len(gl_list) <= 65535 else np.int32
        gl_idx = gl_idx_list.astype(idx_dtype, copy=False)

        if canonicalize_gl:
            gl_list, gl_idx = cls._canonicalize_gl_classes(bf_mat, gl_list, gl_idx)

        if timing:
            print(datetime.now())
            stdout.flush()

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            boolean_function_matrix=bf_mat,
            general_linear_class_list=gl_list,
            general_linear_class_index_matrix=gl_idx,
            c_start=c_start,
        )

    @classmethod
    def from_parts(
        cls,
        prefix_basename: str,
        dir: str | None = None,
        canonicalize_gl: bool = False,
    ) -> "BooleanFunctionETClass":
        r"""
        Assemble a complete classification from saved partial ``.sobj`` files.

        Row slices of ``boolean_function_matrix`` are copied directly with zero
        re-indexing; only the small ``general_linear_class_list`` representative
        lists are merged across parts.

        EXAMPLES:

        ::

            sage: import os.path
            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BooleanFunctionImproved(x0*x1 + x0 + x1)
            sage: prefix = tmp_filename()
            sage: dname = os.path.dirname(prefix)
            sage: bname = os.path.basename(prefix)
            sage: for start, stop in [(0, 2), (2, 4)]:
            ....:     part = BooleanFunctionETClass.from_function(
            ....:         f, c_start=start, c_stop=stop)
            ....:     part.save_mangled(f"{bname}_{start}", dir=dname)
            sage: full = BooleanFunctionETClass.from_parts(bname, dir=dname, canonicalize_gl=True)
            sage: ref = BooleanFunctionETClass.from_function(f, canonicalize_gl=True)
            sage: full == ref
            True
            sage: for start in (0, 2):
            ....:     BooleanFunctionETClass.remove_mangled(f"{bname}_{start}", dir=dname)
        """
        mangled_prefix = cls.mangled_name(prefix_basename, dir=dir)
        file_name_list = sorted(glob.glob(mangled_prefix + "_[0-9]*.sobj"))
        if not file_name_list:
            raise FileNotFoundError(f"No part files found matching {mangled_prefix}_[0-9]*.sobj")

        first = load(file_name_list[0])
        anf = first.algebraic_normal_form
        dim = int(anf.parent().ngens())
        v = 1 << dim
        bf_dtype = cls._tt_dtype(dim)

        bf_mat = np.empty((v, v), dtype=bf_dtype)
        gl_idx_full = np.empty((v, v), dtype=np.int32)
        covered = np.zeros(v, dtype=bool)
        classifier = _GLClassifier()

        for idx, path in enumerate(file_name_list):
            part = first if idx == 0 else load(path)
            if part.algebraic_normal_form != anf:
                raise ValueError(f"Mismatched algebraic_normal_form in {path}")

            start = int(part.c_start)
            stop = int(part.c_stop)
            if np.any(covered[start:stop]):
                raise ValueError(f"Overlapping row range [{start}, {stop}) in {path}")
            covered[start:stop] = True

            bf_mat[start:stop, :] = part.boolean_function_matrix
            remap = np.empty(len(part.general_linear_class_list), dtype=np.int32)
            for p_idx, rep_buf in enumerate(part.general_linear_class_list):
                bf_rep = BooleanFunctionImproved.from_tt_buffer(dim, rep_buf)
                remap[p_idx] = classifier.classify(bf_rep, rep_buf)
            gl_idx_full[start:stop, :] = remap[part.general_linear_class_index_matrix]

        if not np.all(covered):
            missing = np.where(~covered)[0].tolist()
            raise ValueError(f"Parts do not cover all rows [0, {v}); missing {missing}")

        gl_list = classifier.rep_buffers
        idx_dtype = np.uint16 if len(gl_list) <= 65535 else np.int32
        gl_idx = gl_idx_full.astype(idx_dtype, copy=False)

        if canonicalize_gl:
            gl_list, gl_idx = cls._canonicalize_gl_classes(bf_mat, gl_list, gl_idx)

        return cls(
            algebraic_normal_form=anf,
            boolean_function_matrix=bf_mat,
            general_linear_class_list=gl_list,
            general_linear_class_index_matrix=gl_idx,
            c_start=0,
        )

    @classmethod
    def from_legacy(cls, legacy_obj) -> "BooleanFunctionETClass":
        r"""
        Convert a legacy ``BooleanFunctionExtendedTranslateClassification`` or
        ``BooleanFunctionExtendedTranslateClassPart`` losslessly.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification)
            sage: from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BooleanFunctionImproved(x0*x1 + x1)
            sage: legacy = BooleanFunctionExtendedTranslateClassification.from_function(f)
            sage: modern = BooleanFunctionETClass.from_legacy(legacy)
            sage: modern.to_legacy() == legacy
            True
        """
        if not isinstance(
            legacy_obj,
            (
                BooleanFunctionExtendedTranslateClassification,
                BooleanFunctionExtendedTranslateClassPart,
            ),
        ):
            raise TypeError(
                f"Expected legacy BooleanFunctionExtendedTranslate classification, "
                f"got {type(legacy_obj).__name__}"
            )

        anf = legacy_obj.algebraic_normal_form
        dim = int(anf.parent().ngens())
        bf_dtype = cls._tt_dtype(dim)

        bf_lookup = np.array(
            [
                np.void(
                    bf.tt_buffer()
                    if hasattr(bf, "tt_buffer")
                    else BooleanFunctionImproved(bf).tt_buffer()
                )
                for bf in legacy_obj.boolean_function_list
            ],
            dtype=bf_dtype,
        )
        bf_idx = np.asarray(legacy_obj.boolean_function_index_matrix, dtype=np.intp)
        bf_mat = bf_lookup[bf_idx]

        gl_list = [
            bf.tt_buffer()
            if hasattr(bf, "tt_buffer")
            else BooleanFunctionImproved(bf).tt_buffer()
            for bf in legacy_obj.general_linear_class_list
        ]
        idx_dtype = np.uint16 if len(gl_list) <= 65535 else np.int32
        gl_idx = np.asarray(legacy_obj.general_linear_class_index_matrix, dtype=idx_dtype)
        c_start = int(getattr(legacy_obj, "c_start", 0))

        return cls(
            algebraic_normal_form=anf,
            boolean_function_matrix=bf_mat,
            general_linear_class_list=gl_list,
            general_linear_class_index_matrix=gl_idx,
            c_start=c_start,
        )

    def to_legacy(self):
        r"""
        Convert back to a legacy ``BooleanFunctionExtendedTranslateClassification``
        (if complete) or ``BooleanFunctionExtendedTranslateClassPart`` (if partial).
        """
        rows, cols = self.boolean_function_matrix.shape
        dim = self.dim
        bf_to_idx: dict[bytes, int] = {}
        bf_list: list[BooleanFunctionImproved] = []
        bf_idx_mat = matrix(rows, cols)

        for c in range(cols):
            for r in range(rows):
                buf = self.boolean_function_matrix[r, c].tobytes()
                idx = bf_to_idx.get(buf)
                if idx is None:
                    idx = len(bf_list)
                    bf_to_idx[buf] = idx
                    bf_list.append(BooleanFunctionImproved.from_tt_buffer(dim, buf))
                bf_idx_mat[r, c] = idx

        gl_list = List(
            BooleanFunctionGeneralLinearClass.from_tt_buffer(dim, buf)
            for buf in self.general_linear_class_list
        )
        gl_idx_mat = matrix(self.general_linear_class_index_matrix)

        if self.is_complete:
            return BooleanFunctionExtendedTranslateClassification(
                algebraic_normal_form=self.algebraic_normal_form,
                boolean_function_index_matrix=bf_idx_mat,
                boolean_function_list=bf_list,
                general_linear_class_index_matrix=gl_idx_mat,
                general_linear_class_list=gl_list,
            )
        return BooleanFunctionExtendedTranslateClassPart(
            algebraic_normal_form=self.algebraic_normal_form,
            boolean_function_index_matrix=bf_idx_mat,
            boolean_function_list=bf_list,
            general_linear_class_index_matrix=gl_idx_mat,
            general_linear_class_list=gl_list,
            c_start=self.c_start,
        )

    def __eq__(self, other) -> bool:
        r"""
        Test for strict equality between ``BooleanFunctionETClass`` objects.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: c1 = BooleanFunctionETClass.from_function(BooleanFunctionImproved(x0*x1))
            sage: c2 = BooleanFunctionETClass.from_function(BooleanFunctionImproved([0,0,0,1]))
            sage: c1 == c2
            True
            sage: c1 == None
            False
            sage: c1.__eq__("not a classification")
            NotImplemented
        """
        if other is None:
            return False
        if not isinstance(other, BooleanFunctionETClass):
            return NotImplemented
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and np.array_equal(
                self.boolean_function_matrix, other.boolean_function_matrix
            )
            and self.general_linear_class_list == other.general_linear_class_list
            and np.array_equal(
                self.general_linear_class_index_matrix,
                other.general_linear_class_index_matrix,
            )
            and self.c_start == other.c_start
        )
