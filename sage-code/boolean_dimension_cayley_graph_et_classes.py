#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from boolean_cayley_graphs.bent_function import BentFunction
from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
    BentFunctionCayleyGraphETClass,
)
from boolean_cayley_graphs.boolean_dimension_cayley_graph_reclass import (
    BooleanDimensionCayleyGraphReclass,
)
import boolean_cayley_graphs.cayley_graph_controls as controls

load("bent_function_extended_affine_representative_polynomials.sage")


def save_boolean_dimension_cayley_graph_et_classes(
    dim,
    start=1,
    stop=None,
    dir=None):
    r"""
    Compute and save ``BentFunctionCayleyGraphETClass`` classifications for
    representative bent functions in dimension ``dim``.
    """
    verbose = controls.verbose

    p = bent_function_extended_affine_representative_polynomials(dim)
    c = [None] * len(p)
    if stop is None:
        stop = len(p)
    for n in range(start, stop):
        if verbose:
            print('Function', n, ':')
        f = BentFunction(p[n])
        c[n] = BentFunctionCayleyGraphETClass.from_function(f)
        name_n = f'p{dim}_{n}'
        c[n].save_mangled(name_n, dir=dir)
        if verbose:
            c[n].report()
    return c


def load_boolean_dimension_cayley_graph_et_classes(
    dim,
    start=1,
    stop=None,
    dir=None):
    r"""
    Load saved ``BentFunctionCayleyGraphETClass`` classifications for
    representative bent functions in dimension ``dim``.
    """
    verbose = controls.verbose

    p = bent_function_extended_affine_representative_polynomials(dim)
    c = [None] * len(p)
    if stop is None:
        stop = len(p)
    for n in range(start, stop):
        if verbose:
            print('Function', n, ':')
        name_n = f'p{dim}_{n}'
        c[n] = BentFunctionCayleyGraphETClass.load_mangled(
            name_n,
            dir=dir)
        if verbose:
            c[n].report()
    return c
