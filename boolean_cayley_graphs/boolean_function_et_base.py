r"""
Shared base class for Boolean function extended-translation classifications
=========================================================================

The ``boolean_function_et_base`` module defines ``BooleanFunctionETBase``
and the Cayley-digest-bucketed ``_GLClassifier`` helper shared by both
the legacy ``BooleanFunctionExtendedTranslateClassification`` classes and
the NumPy-backed ``BooleanFunctionETClass`` class.

AUTHORS:

- Paul Leopardi (2026-12-19): extracted from
  ``boolean_function_extended_translate_classification``
"""
#*****************************************************************************
#       Copyright (C) 2016-2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from collections.abc import Callable, Iterator

import numpy as np
from sage.plot.matrix_plot import matrix_plot

from boolean_cayley_graphs.boolean_function_general_linear_class import (
    BooleanFunctionGeneralLinearClass,
)
from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
from boolean_cayley_graphs.extended_translate_base import ExtendedTranslateBase
from boolean_cayley_graphs.graph_digest import graph6_digest
from boolean_cayley_graphs.matrix_plot import matrix_plot_with_colorbar
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = ["BooleanFunctionETBase", "_GLClassifier"]


class _GLClassifier:
    r"""
    Incremental general linear equivalence classifier.

    Memoizes exact ``tt_buffer`` lookups and buckets general linear class
    representatives by the 128-bit BLAKE2b digest of their canonical Cayley
    graph ``graph6`` string. This preserves discovery order while avoiding
    redundant ``is_linear_equivalent()`` calls.
    """

    def __init__(self) -> None:
        self._tt_to_gl_idx: dict[bytes, int] = {}
        self.rep_objects: list[BooleanFunctionGeneralLinearClass] = []
        self.rep_buffers: list[bytes] = []
        self._buckets: dict[bytes, list[tuple[int, BooleanFunctionGeneralLinearClass]]] = {}

    def classify(
        self,
        bf_tt: BooleanFunctionImproved,
        tt_buf: bytes,
    ) -> int:
        r"""
        Return the general linear class index of ``bf_tt``, appending if new.
        """
        cached = self._tt_to_gl_idx.get(tt_buf)
        if cached is not None:
            return cached

        cg_g6 = bf_tt.cayley_graph().canonical_label().graph6_string()
        cg_digest = graph6_digest(cg_g6)
        bf_gl = BooleanFunctionGeneralLinearClass(bf_tt)

        for idx, rep in self._buckets.get(cg_digest, ()):
            if bf_gl == rep:
                self._tt_to_gl_idx[tt_buf] = idx
                return idx

        idx = len(self.rep_objects)
        self.rep_objects.append(bf_gl)
        self.rep_buffers.append(tt_buf)
        self._buckets.setdefault(cg_digest, []).append((idx, bf_gl))
        self._tt_to_gl_idx[tt_buf] = idx
        return idx


class BooleanFunctionETBase(ExtendedTranslateBase):
    r"""
    Abstract base class for extended-translation classifications of Boolean functions.

    Concrete subclasses inherit ``Saveable`` directly (when saveable) and
    implement the adapter hooks:

    - ``_matrix_nrows()``
    - ``distinct_boolean_function_buffers()``
    - ``boolean_function_at(c, b)``
    - ``boolean_function_plot_matrix()``
    - ``general_linear_class_rep(idx)``

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
        sage: from boolean_cayley_graphs.boolean_function_et_base import BooleanFunctionETBase
        sage: BooleanFunctionETBase._tt_nbytes(2), BooleanFunctionETBase._tt_dtype(6)
        (1, dtype('V8'))
        sage: R2.<x0,x1> = BooleanPolynomialRing(2)
        sage: f = BooleanFunctionImproved(x0*x1)
        sage: rows = list(BooleanFunctionETBase._iter_zero_translates(f, c_start=0, c_stop=1))
        sage: len(rows)
        4
    """

    @staticmethod
    def _tt_nbytes(dim: int) -> int:
        r"""
        Byte length of ``tt_buffer()`` for a Boolean function in ``dim`` variables.
        """
        return max(1, (1 << int(dim)) >> 3)

    @staticmethod
    def _tt_dtype(dim: int) -> np.dtype:
        r"""
        Fixed-width NumPy void dtype storing raw ``tt_buffer()`` bytes.
        """
        return np.dtype(f"V{BooleanFunctionETBase._tt_nbytes(dim)}")

    @staticmethod
    def _iter_zero_translates(
        boolf: BooleanFunctionImproved,
        c_start: int = 0,
        c_stop: int | None = None,
        progress_callback: Callable[[int], None] | None = None,
    ) -> Iterator[tuple[int, int, BooleanFunctionImproved, bytes]]:
        r"""
        Yield ``(b, c, bf_tt, tt_buf)`` over zero translates of ``boolf``.
        """
        timing = controls.timing
        dim = boolf.nvariables()
        v = 1 << dim
        c_start, c_stop = ExtendedTranslateBase._resolve_c_bounds(v, c_start, c_stop)

        for b in range(v):
            if timing and progress_callback is not None:
                progress_callback(b)
            for c in range(c_start, c_stop):
                f = boolf.zero_translate(b, c)
                tt = tuple(f(x) for x in range(v))
                bf_tt = BooleanFunctionImproved(tt)
                yield (b, c, bf_tt, bf_tt.tt_buffer())

    def distinct_boolean_function_buffers(self) -> list[bytes]:
        r"""
        Return the distinct ``tt_buffer`` byte strings stored in this classification.
        """
        raise NotImplementedError(
            "Subclasses must implement distinct_boolean_function_buffers()"
        )

    def boolean_function_at(self, c: int, b: int) -> BooleanFunctionImproved:
        r"""
        Return the ``BooleanFunctionImproved`` at grid position ``(c, b)``.
        """
        raise NotImplementedError("Subclasses must implement boolean_function_at()")

    def boolean_function_plot_matrix(self):
        r"""
        Return a Sage integer matrix suitable for plotting distinct Boolean functions.
        """
        raise NotImplementedError(
            "Subclasses must implement boolean_function_plot_matrix()"
        )

    def general_linear_class_rep(self, idx: int) -> BooleanFunctionGeneralLinearClass:
        r"""
        Return the representative ``BooleanFunctionGeneralLinearClass`` for index ``idx``.
        """
        raise NotImplementedError(
            "Subclasses must implement general_linear_class_rep()"
        )

    @property
    def num_boolean_functions(self) -> int:
        r"""
        Number of distinct Boolean functions recorded in this classification.
        """
        return len(self.distinct_boolean_function_buffers())

    @property
    def num_general_linear_classes(self) -> int:
        r"""
        Number of general linear equivalence classes recorded.
        """
        return len(self.general_linear_class_list)

    def plot_boolean_function_matrix(self, cmap: str = "gist_stern", colorbar: bool = True):
        r"""
        Plot the matrix of distinct Boolean functions.
        """
        mat = self.boolean_function_plot_matrix()
        if colorbar:
            return matrix_plot_with_colorbar(mat, cmap=cmap)
        return matrix_plot(mat, cmap=cmap)

    def plot_general_linear_class_matrix(
        self,
        cmap: str = "gist_stern",
        colorbar: bool = True,
    ):
        r"""
        Plot the matrix of general linear equivalence class indices.
        """
        from sage.matrix.constructor import matrix

        mat = matrix(self.general_linear_class_index_matrix)
        if colorbar:
            return matrix_plot_with_colorbar(mat, cmap=cmap)
        return matrix_plot(mat, cmap=cmap)

    def report(self) -> None:
        r"""
        Print a concise summary of the extended-translation classification.
        """
        print("Algebraic normal form of Boolean function:", self.algebraic_normal_form)
        print("Number of variables:", self.dim)
        if not self.is_complete:
            print(f"Row range: [{self.c_start}, {self.c_stop})")
        print(
            "Number of Boolean functions in the extended translation class is",
            self.num_boolean_functions,
        )
        print(
            "Number of general linear equivalence classes in the extended translation class is",
            self.num_general_linear_classes,
        )
