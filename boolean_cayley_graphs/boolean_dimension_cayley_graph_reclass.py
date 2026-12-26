r"""
Reclassification of bent-function ET classes across a dimension
===============================================================

The ``boolean_dimension_cayley_graph_reclass`` module defines
``BooleanDimensionCayleyGraphReclass``, which merges digest-keyed
``BentFunctionCayleyGraphETClass`` classifications across the extended
translation classes of a single Boolean dimension without rewriting any
digest matrices.

AUTHORS:

- Paul Leopardi (2026-12-25): initial version
"""
#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

import copy

import numpy as np
from sage.matrix.constructor import matrix
from sage.structure.sage_object import SageObject

from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
    BentFunctionCayleyGraphETClass,
)
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = ["BooleanDimensionCayleyGraphReclass"]


class BooleanDimensionCayleyGraphReclass(SageObject):
    r"""
    Reclassify a sequence of ``BentFunctionCayleyGraphETClass`` objects across
    a single Boolean dimension into one shared digest dictionary.

    Each entry in ``self.reclassification_table`` is a 5-row Sage integer
    matrix indexed by local class index ``i``:

    - Row 0: global index in ``self.cayley_graph_keys``.
    - Row 1: local index ``i`` in ``c[n].cayley_graph_keys()``.
    - Row 2: bent-function count for local index ``i``.
    - Row 3: dual local index ``j`` at the first representative of class ``i``.
    - Row 4: dual count for local index ``j``.

    Because digest matrices are content-addressed, replacing each copied
    entry's ``cayley_graph_dict`` with the merged global dictionary yields
    global indices from ``bent_index_matrix()`` and ``dual_index_matrix()``
    with zero matrix rewriting.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.bent_function import BentFunction
        sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
        ....:     BentFunctionCayleyGraphETClass)
        sage: from boolean_cayley_graphs.boolean_dimension_cayley_graph_reclass import (
        ....:     BooleanDimensionCayleyGraphReclass)
        sage: R2.<x0,x1> = BooleanPolynomialRing(2)
        sage: c2_1 = BentFunctionCayleyGraphETClass.from_function(BentFunction(x0*x1))
        sage: c2_2 = BentFunctionCayleyGraphETClass.from_function(BentFunction(x0*x1 + x0))
        sage: r = BooleanDimensionCayleyGraphReclass([None, c2_1, c2_2])
        sage: r.dim, len(r.cayley_graph_keys)
        (2, 2)
        sage: r.reclassification_table[1]
        [ 0  1]
        [ 0  1]
        [ 4 12]
        [ 0  1]
        [ 4 12]
        sage: bm = r.classification_list[1].bent_index_matrix()
        sage: sorted(set(bm.list())) == list(r.reclassification_table[1].row(0))
        True

    TESTS:

    Verify ``save_matrix_plots`` writes the expected plot files::

        sage: import os, tempfile
        sage: with tempfile.TemporaryDirectory() as td:
        ....:     r.save_matrix_plots(prefix=os.path.join(td, "re"))
        ....:     sorted(os.listdir(td))
        ['re2_1_bent_cayley_graph_index_matrix.png',
         're2_1_dual_cayley_graph_index_matrix.png',
         're2_1_weight_class_matrix.png',
         're2_2_bent_cayley_graph_index_matrix.png',
         're2_2_dual_cayley_graph_index_matrix.png',
         're2_2_weight_class_matrix.png']

    Verify input validation error handling::

        sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
        ....:     BentFunctionCayleyGraphClassification)
        sage: leg = BentFunctionCayleyGraphClassification.from_function(BentFunction(x0*x1))
        sage: BooleanDimensionCayleyGraphReclass([leg])
        Traceback (most recent call last):
        ...
        TypeError: Expected BentFunctionCayleyGraphETClass or None ...
        sage: R4.<y0,y1,y2,y3> = BooleanPolynomialRing(4)
        sage: c4 = BentFunctionCayleyGraphETClass.from_function(BentFunction(y0*y1 + y2*y3))
        sage: BooleanDimensionCayleyGraphReclass([c2_1, c4])
        Traceback (most recent call last):
        ...
        ValueError: Mismatched dimension ...
        sage: c2_bliss = BentFunctionCayleyGraphETClass(
        ....:     algebraic_normal_form=c2_1.algebraic_normal_form,
        ....:     cayley_graph_dict=c2_1.cayley_graph_dict,
        ....:     bent_cayley_graph_digest_matrix=c2_1.bent_cayley_graph_digest_matrix,
        ....:     dual_cayley_graph_digest_matrix=c2_1.dual_cayley_graph_digest_matrix,
        ....:     weight_class_matrix=c2_1.weight_class_matrix,
        ....:     c_start=c2_1.c_start,
        ....:     algorithm="bliss",
        ....: )
        sage: BooleanDimensionCayleyGraphReclass([c2_1, c2_bliss])
        Traceback (most recent call last):
        ...
        ValueError: Inconsistent canonical-labelling algorithms: ...
        sage: c2_nodual = BentFunctionCayleyGraphETClass.from_function(
        ....:     BentFunction(x0*x1), list_dual_graphs=False)
        sage: BooleanDimensionCayleyGraphReclass([c2_nodual])
        Traceback (most recent call last):
        ...
        ValueError: Classification 0 has no dual_cayley_graph_digest_matrix
        sage: bad_dict = dict(c2_1.cayley_graph_dict)
        sage: k0 = next(iter(bad_dict))
        sage: bad_dict[k0] = "XX"
        sage: c2_bad = BentFunctionCayleyGraphETClass(
        ....:     algebraic_normal_form=c2_1.algebraic_normal_form,
        ....:     cayley_graph_dict=bad_dict,
        ....:     bent_cayley_graph_digest_matrix=c2_1.bent_cayley_graph_digest_matrix,
        ....:     dual_cayley_graph_digest_matrix=c2_1.dual_cayley_graph_digest_matrix,
        ....:     weight_class_matrix=c2_1.weight_class_matrix,
        ....:     c_start=c2_1.c_start,
        ....:     algorithm=c2_1.algorithm,
        ....: )
        sage: BooleanDimensionCayleyGraphReclass([c2_1, c2_bad])
        Traceback (most recent call last):
        ...
        ValueError: Digest collision for ...
    """

    def __init__(self, cc) -> None:
        r"""
        Validate, merge, and tabulate a sequence of
        ``BentFunctionCayleyGraphETClass`` classifications.
        """
        verbose = controls.verbose

        self.classification_list = copy.deepcopy(cc)
        c = self.classification_list
        self.dim = 0
        algorithms: set[str] = set()
        global_dict: dict[bytes, str] = {}

        for n, item in enumerate(c):
            if item is None:
                continue
            if not isinstance(item, BentFunctionCayleyGraphETClass):
                raise TypeError(
                    f"Expected BentFunctionCayleyGraphETClass or None at index {n}, "
                    f"got {type(item).__name__}"
                )
            if self.dim == 0:
                self.dim = item.dim
            elif item.dim != self.dim:
                raise ValueError(
                    f"Mismatched dimension at index {n}: "
                    f"expected {self.dim}, got {item.dim}"
                )
            if item.algorithm is not None:
                algorithms.add(item.algorithm)
            for digest, g6 in item.cayley_graph_dict.items():
                existing = global_dict.get(digest)
                if existing is not None and existing != g6:
                    raise ValueError(
                        f"Digest collision for {digest.hex()} in classification {n}"
                    )
                global_dict[digest] = g6

        if len(algorithms) > 1:
            raise ValueError(
                f"Inconsistent canonical-labelling algorithms: {sorted(algorithms)}"
            )

        global_keys = sorted(global_dict)
        global_key_to_idx = {d: i for i, d in enumerate(global_keys)}

        self.cayley_graph_dict = global_dict
        self.cayley_graph_keys = global_keys
        self.cayley_graph_class_list = [global_dict[d] for d in global_keys]
        self.reclassification_table = [None] * len(c)

        for n, item in enumerate(c):
            if item is None:
                continue
            if verbose:
                print(n, ":")

            dual_mat = item.dual_index_matrix()
            if dual_mat is None:
                raise ValueError(
                    f"Classification {n} has no dual_cayley_graph_digest_matrix"
                )

            local_keys = item.cayley_graph_keys()
            cg_index_matrix = np.asarray(item.bent_index_matrix())
            dg_index_matrix = np.asarray(dual_mat)
            cb_index_list = item.first_matrix_index_list()
            table = matrix(5, len(local_keys))

            c_class_counts = np.histogram(
                cg_index_matrix, list(range(len(local_keys) + 1))
            )[0]
            d_class_counts = np.histogram(
                dg_index_matrix, list(range(len(local_keys) + 1))
            )[0]

            for i in range(len(local_keys)):
                cb_index = cb_index_list[i]
                if cb_index is None:
                    raise ValueError(
                        f"Local class {i} in classification {n} has no "
                        "bent-function representative"
                    )
                c_index, b_index = cb_index
                assert cg_index_matrix[c_index, b_index] == i
                j = int(dg_index_matrix[c_index, b_index])
                table[0, i] = global_key_to_idx[local_keys[i]]
                table[1, i] = i
                table[2, i] = int(c_class_counts[i])
                table[3, i] = j
                table[4, i] = int(d_class_counts[j])

            self.reclassification_table[n] = table
            item.cayley_graph_dict = dict(global_dict)

            if verbose:
                print(table)

    def save_matrix_plots(self, prefix: str = "re", cmap: str = "gist_stern") -> None:
        r"""
        Save reclassified matrix plots for every non-``None`` entry.
        """
        for n, item in enumerate(self.classification_list):
            if item is not None:
                item.save_matrix_plots(f"{prefix}{self.dim}_{n}", cmap=cmap)
