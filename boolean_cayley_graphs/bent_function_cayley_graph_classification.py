r"""
Classification of bent functions by their Cayley graphs
=======================================================

The ``bent_function_cayley_graph_classification`` module defines:

 * the ``BentFunctionCayleyGraphClassification`` class;
   which represents the classification of the Cayley graphs
   within the extended translation class of a bent function; and
 * the ``BentFunctionCayleyGraphClassPart`` class,
   which represents part of a Cayley graph classification.

AUTHORS:

- Paul Leopardi (2016-08-02): initial version
- Paul Leopardi (2026-12-19): extract ``BentFunctionCayleyGraphBase`` and
  inherit ``Saveable`` directly on both classes

EXAMPLES:

::

    The classification of the bent function defined by the polynomial x2 + x1*x2.

    sage: from boolean_cayley_graphs.bent_function import BentFunction
    sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
    sage: R2.<x1,x2> = BooleanPolynomialRing(2)
    sage: p = x2+x1*x2
    sage: f = BentFunction(p)
    sage: c = BentFunctionCGC.from_function(f)
    sage: dict(sorted(c.__dict__.items()))
    {'algebraic_normal_form': x0*x1 + x1,
     'bent_cayley_graph_index_matrix': [0 0 1 0]
     [1 0 0 0]
     [0 0 0 1]
     [0 1 0 0],
     'cayley_graph_class_list': ['CK', 'C~'],
     'dual_cayley_graph_index_matrix': [0 0 1 0]
     [1 0 0 0]
     [0 0 0 1]
     [0 1 0 0],
     'weight_class_matrix': [0 0 1 0]
     [1 0 0 0]
     [0 0 0 1]
     [0 1 0 0]}

REFERENCES:

The extended translation equivalence class and the extended Cayley equivalence class
of a bent function are defined by Leopardi [Leo2017]_.
"""
#*****************************************************************************
#       Copyright (C) 2016-2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

import csv
from datetime import datetime
import glob
from sys import stdout

from sage.matrix.constructor import matrix
from sage.misc.persist import load

from boolean_cayley_graphs.bent_function import BentFunction
from boolean_cayley_graphs.bent_function_cayley_graph_base import (
    BentFunctionCayleyGraphBase,
    default_algorithm,
)
from boolean_cayley_graphs.containers import BijectiveList, ShelveBijectiveList
from boolean_cayley_graphs.saveable import Saveable
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = [
    "default_algorithm",
    "BentFunctionCayleyGraphClassPart",
    "BentFunctionCayleyGraphClassification",
]


class BentFunctionCayleyGraphClassPart(BentFunctionCayleyGraphBase, Saveable):
    r"""
    Partial classification of the Cayley graphs within the
    extended translation equivalence class of a bent function.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.bent_function import BentFunction
        sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCP
        sage: R2.<x1,x2> = BooleanPolynomialRing(2)
        sage: p = x1+x2+x1*x2
        sage: f = BentFunction(p)
        sage: c1 = BentFunctionCGCP.from_function(f, c_stop=1)
        sage: print(c1)
        BentFunctionCayleyGraphClassPart.from_function(BentFunction(x0*x1 + x0 + x1, c_start=0, c_stop=1))
        sage: latex(c1)
        \text{\texttt{BentFunctionCayleyGraphClassPart.from{\char`\_}function(BentFunction(x0*x1{ }+{ }x0{ }+{ }x1,{ }c{\char`\_}start=0,{ }c{\char`\_}stop=1))}}
    """

    def __init__(self, *args, **kwargs):
        r"""
        Constructor from an object or from class attributes.

        INPUT:

        - ``algebraic_normal_form`` -- a polynomial of the type
          returned by ``BooleanFunction.algebraic_normal_form()``,
          representing the ``BentFunction`` whose classification this is.
        - ``cayley_graph_class_list`` -- a list of ``graph6_string`` strings
          corresponding to the complete set of non-isomorphic Cayley graphs of
          the bent functions within the extended translation equivalence class
          of the ``BentFunction`` represented by ``algebraic_normal_form``,
          and their duals, if ``dual_cayley_graph_index_matrix`` is not ``None``.
        - ``bent_cayley_graph_index_matrix`` -- a ``Matrix`` of integers,
          which are indices into ``cayley_graph_class_list``.
        - ``dual_cayley_graph_index_matrix`` -- a ``Matrix`` of integers or
          ``None``.
        - ``weight_class_matrix`` -- a ``Matrix`` of integers with value 0 or 1.
        - ``c_start`` -- an integer representing the Boolean vector
          corresponding to the first row of each matrix.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCP
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c1 = BentFunctionCGCP.from_function(f, c_stop=1)
            sage: c2 = BentFunctionCGCP(c1)
            sage: print(c1 == c2)
            True
        """
        if args:
            sobj = args[0]
            self.algebraic_normal_form = sobj.algebraic_normal_form
            self.cayley_graph_class_list = sobj.cayley_graph_class_list
            self.bent_cayley_graph_index_matrix = sobj.bent_cayley_graph_index_matrix
            self.dual_cayley_graph_index_matrix = sobj.dual_cayley_graph_index_matrix
            self.weight_class_matrix = sobj.weight_class_matrix
            self.c_start = sobj.c_start
        else:
            self.algebraic_normal_form = kwargs.pop("algebraic_normal_form")
            self.cayley_graph_class_list = kwargs.pop("cayley_graph_class_list")
            self.bent_cayley_graph_index_matrix = kwargs.pop(
                "bent_cayley_graph_index_matrix"
            )
            self.dual_cayley_graph_index_matrix = kwargs.pop(
                "dual_cayley_graph_index_matrix", None
            )
            self.weight_class_matrix = kwargs.pop("weight_class_matrix")
            self.c_start = kwargs.pop("c_start")

    def _matrix_nrows(self) -> int:
        return int(self.weight_class_matrix.nrows())

    def cayley_graph_keys(self) -> list[int]:
        return list(range(len(self.cayley_graph_class_list)))

    def graph6_for_key(self, key: int) -> str:
        return self.cayley_graph_class_list[key]

    def bent_index_matrix(self):
        return self.bent_cayley_graph_index_matrix

    def dual_index_matrix(self):
        return self.dual_cayley_graph_index_matrix

    def _repr_(self) -> str:
        r"""
        Sage string representation.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCP
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c1 = BentFunctionCGCP.from_function(f, c_stop=1)
            sage: print(c1)
            BentFunctionCayleyGraphClassPart.from_function(BentFunction(x0*x1 + x0 + x1, c_start=0, c_stop=1))
        """
        c_stop = self.c_start + self.weight_class_matrix.nrows()
        return (
            type(self).__name__
            + ".from_function(BentFunction("
            + repr(self.algebraic_normal_form)
            + ", c_start="
            + repr(self.c_start)
            + ", c_stop="
            + repr(c_stop)
            + "))"
        )

    @classmethod
    def from_function(
        cls,
        bentf,
        list_dual_graphs: bool = True,
        c_start: int = 0,
        c_stop: int | None = None,
        limited_memory: bool = False,
        algorithm: str = default_algorithm,
    ):
        r"""
        Constructor from the ``BentFunction`` ``bentf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCPart
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c1 = BentFunctionCGCPart.from_function(f,c_start=2,c_stop=4)
            sage: dict(sorted(c1.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
            'bent_cayley_graph_index_matrix': [0 1 0 0]
            [0 0 0 1],
            'c_start': 2,
            'cayley_graph_class_list': ['CK', 'C~'],
            'dual_cayley_graph_index_matrix': [0 1 0 0]
            [0 0 0 1],
            'weight_class_matrix': [0 1 0 0]
            [0 0 0 1]}

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCPart
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c2 = BentFunctionCGCPart.from_function(f,list_dual_graphs=False,c_start=0,c_stop=2)
            sage: dict(sorted(c2.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
            'bent_cayley_graph_index_matrix': [0 1 1 1]
            [1 1 0 1],
            'c_start': 0,
            'cayley_graph_class_list': ['C~', 'CK'],
            'dual_cayley_graph_index_matrix': None,
            'weight_class_matrix': [1 0 0 0]
            [0 0 1 0]}
        """
        timing = controls.timing

        dim = bentf.nvariables()
        v = 1 << dim
        c_start, c_stop = cls._resolve_c_bounds(v, c_start, c_stop)
        algebraic_normal_form = bentf.algebraic_normal_form()

        cayley_graph_class_bijection = (
            ShelveBijectiveList()
            if dim > 8 or (dim == 8 and limited_memory)
            else BijectiveList()
        )

        c_len = c_stop - c_start
        bent_cayley_graph_index_matrix = matrix(c_len, v)
        dual_cayley_graph_index_matrix = matrix(c_len, v) if list_dual_graphs else None
        weight_class_matrix = matrix(c_len, v)

        prev_b = None

        def on_b(b: int) -> None:
            print(datetime.now(), b, end=" ")
            print(len(cayley_graph_class_bijection))
            stdout.flush()

        for b, c, wc, cg_g6, dg_g6 in cls._iter_extended_translates(
            bentf,
            list_dual_graphs=list_dual_graphs,
            c_start=c_start,
            c_stop=c_stop,
            algorithm=algorithm,
            progress_callback=on_b,
        ):
            if prev_b is not None and b != prev_b:
                cayley_graph_class_bijection.sync()
            prev_b = b

            row = c - c_start
            bent_cayley_graph_index_matrix[row, b] = (
                cayley_graph_class_bijection.index_append(cg_g6)
            )
            weight_class_matrix[row, b] = wc
            if list_dual_graphs:
                dual_cayley_graph_index_matrix[row, b] = (
                    cayley_graph_class_bijection.index_append(dg_g6)
                )

        if prev_b is not None:
            cayley_graph_class_bijection.sync()

        cayley_graph_class_list = cayley_graph_class_bijection.get_list()
        cayley_graph_class_bijection.close_dict()
        cayley_graph_class_bijection.remove_dict()

        cls._check_sdp_design_matrix(bentf, weight_class_matrix, c_start, c_stop)

        if timing:
            print(datetime.now())
            stdout.flush()

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            cayley_graph_class_list=cayley_graph_class_list,
            bent_cayley_graph_index_matrix=bent_cayley_graph_index_matrix,
            dual_cayley_graph_index_matrix=dual_cayley_graph_index_matrix,
            weight_class_matrix=weight_class_matrix,
            c_start=c_start,
        )

    def __eq__(self, other):
        r"""
        Test for strict equality between partial classifications.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCP
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: p = x0*x1
            sage: f1 = BentFunction(p)
            sage: c1 = BentFunctionCGCP.from_function(f1, c_stop=1)
            sage: f2 = BentFunction([0,0,0,1])
            sage: c2 = BentFunctionCGCP.from_function(f2, c_stop=1)
            sage: print(c2.algebraic_normal_form)
            x0*x1
            sage: print(c1 == c2)
            True
        """
        if other is None:
            return False
        if not isinstance(other, BentFunctionCayleyGraphClassPart):
            return NotImplemented
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and self.cayley_graph_class_list == other.cayley_graph_class_list
            and self.bent_cayley_graph_index_matrix
            == other.bent_cayley_graph_index_matrix
            and self.dual_cayley_graph_index_matrix
            == other.dual_cayley_graph_index_matrix
            and self.weight_class_matrix == other.weight_class_matrix
            and self.c_start == other.c_start
        )


class BentFunctionCayleyGraphClassification(BentFunctionCayleyGraphBase, Saveable):
    r"""
    Classification of the Cayley graphs within the
    extended translation equivalence class of a bent function.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.bent_function import BentFunction
        sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
        sage: R2.<x1,x2> = BooleanPolynomialRing(2)
        sage: p = x1+x2+x1*x2
        sage: f = BentFunction(p)
        sage: c1 = BentFunctionCGC.from_function(f)
        sage: print(c1)
        BentFunctionCayleyGraphClassification.from_function(BentFunction(x0*x1 + x0 + x1))
        sage: latex(c1)
        \text{\texttt{BentFunctionCayleyGraphClassification.from{\char`\_}function(BentFunction(x0*x1{ }+{ }x0{ }+{ }x1))}}
    """

    bent_function_csv_suffix = "_bent_function.csv"
    cg_class_list_csv_suffix = "_cg_class_list.csv"
    matrices_csv_suffix = "_matrices.csv"

    def __init__(self, *args, **kwargs):
        r"""
        Constructor from an object or from class attributes.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c1 = BentFunctionCGC.from_function(f)
            sage: c2 = BentFunctionCGC(c1)
            sage: print(c1 == c2)
            True
        """
        if args:
            sobj = args[0]
            self.algebraic_normal_form = sobj.algebraic_normal_form
            self.cayley_graph_class_list = sobj.cayley_graph_class_list
            self.bent_cayley_graph_index_matrix = sobj.bent_cayley_graph_index_matrix
            self.dual_cayley_graph_index_matrix = sobj.dual_cayley_graph_index_matrix
            self.weight_class_matrix = sobj.weight_class_matrix
        else:
            self.algebraic_normal_form = kwargs.pop("algebraic_normal_form")
            self.cayley_graph_class_list = kwargs.pop("cayley_graph_class_list")
            self.bent_cayley_graph_index_matrix = kwargs.pop(
                "bent_cayley_graph_index_matrix"
            )
            self.dual_cayley_graph_index_matrix = kwargs.pop(
                "dual_cayley_graph_index_matrix", None
            )
            self.weight_class_matrix = kwargs.pop("weight_class_matrix")

    def _matrix_nrows(self) -> int:
        return int(self.weight_class_matrix.nrows())

    def cayley_graph_keys(self) -> list[int]:
        return list(range(len(self.cayley_graph_class_list)))

    def graph6_for_key(self, key: int) -> str:
        return self.cayley_graph_class_list[key]

    def bent_index_matrix(self):
        return self.bent_cayley_graph_index_matrix

    def dual_index_matrix(self):
        return self.dual_cayley_graph_index_matrix

    def _repr_(self) -> str:
        r"""
        Sage string representation.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c1 = BentFunctionCGC.from_function(f)
            sage: print(c1)
            BentFunctionCayleyGraphClassification.from_function(BentFunction(x0*x1 + x0 + x1))
        """
        return (
            type(self).__name__
            + ".from_function(BentFunction("
            + repr(self.algebraic_normal_form)
            + "))"
        )

    @classmethod
    def cg_class_list_from_csv(cls, file_name: str) -> list[str]:
        """
        Read a Cayley graph class list from a CSV file.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([1,0,1,1])
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: csv_name = tmp_filename(ext=".csv")
            sage: c2.save_cg_class_list_as_csv(csv_name)
            sage: cgcl_saved = BentFunctionCGC.cg_class_list_from_csv(csv_name)
            sage: print(cgcl_saved == c2.cayley_graph_class_list)
            True
            sage: os.remove(csv_name)
        """
        cg_list = []
        with open(file_name) as csv_file:
            reader = csv.DictReader(csv_file)
            for row in reader:
                cg_list.append(row["canonical_label"])
        return cg_list

    @classmethod
    def matrices_from_csv(cls, dim: int, file_name: str):
        r"""
        Read three matrices from a CSV file.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([1,1,0,1])
            sage: dim = bf2.nvariables()
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: csv_name = tmp_filename(ext=".csv")
            sage: c2.save_matrices_as_csv(csv_name)
            sage: (ci_matrix,di_matrix,wc_matrix) = BentFunctionCGC.matrices_from_csv(dim, csv_name)
            sage: print(c2.bent_cayley_graph_index_matrix == ci_matrix)
            True
            sage: print(c2.dual_cayley_graph_index_matrix == di_matrix)
            True
            sage: print(c2.weight_class_matrix == wc_matrix)
            True
            sage: os.remove(csv_name)

        TESTS:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf = BentFunction([1,1,0,1])
            sage: dim = bf.nvariables()
            sage: c = BentFunctionCGC.from_function(bf, list_dual_graphs=False)
            sage: csv_name = tmp_filename(ext=".csv")
            sage: c.save_matrices_as_csv(csv_name)
            sage: (ci_matrix,di_matrix,wc_matrix) = BentFunctionCGC.matrices_from_csv(dim, csv_name)
            sage: print(c.bent_cayley_graph_index_matrix == ci_matrix)
            True
            sage: print(c.dual_cayley_graph_index_matrix == di_matrix)
            True
            sage: print(c.weight_class_matrix == wc_matrix)
            True
            sage: os.remove(csv_name)
        """
        v = 2 ** dim
        with open(file_name) as csv_file:
            reader = csv.DictReader(csv_file)
            fieldnames = reader.fieldnames
            ci_matrix = matrix(v, v)
            wc_matrix = matrix(v, v)
            di_matrix = (
                matrix(v, v) if "dual_cayley_graph_index" in fieldnames else None
            )
            for row in reader:
                c = int(row["c"])
                b = int(row["b"])
                ci_matrix[c, b] = row["bent_cayley_graph_index"]
                wc_matrix[c, b] = row["weight_class"]
                if "dual_cayley_graph_index" in fieldnames:
                    di_matrix[c, b] = row["dual_cayley_graph_index"]

        return (ci_matrix, di_matrix, wc_matrix)

    @classmethod
    def from_csv(cls, file_name_prefix: str):
        r"""
        Constructor from three CSV files.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([1,1,0,1])
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: prefix = tmp_filename()
            sage: c2.save_as_csv(prefix)
            sage: c2_saved = BentFunctionCGC.from_csv(prefix)
            sage: print(c2 == c2_saved)
            True
            sage: os.remove(prefix + BentFunctionCGC.bent_function_csv_suffix)
            sage: os.remove(prefix + BentFunctionCGC.cg_class_list_csv_suffix)
            sage: os.remove(prefix + BentFunctionCGC.matrices_csv_suffix)
        """
        bentf = BentFunction.from_csv(file_name_prefix + cls.bent_function_csv_suffix)
        algebraic_normal_form = bentf.algebraic_normal_form()
        cayley_graph_class_list = cls.cg_class_list_from_csv(
            file_name_prefix + cls.cg_class_list_csv_suffix
        )
        dim = bentf.nvariables()
        (
            bent_cayley_graph_index_matrix,
            dual_cayley_graph_index_matrix,
            weight_class_matrix,
        ) = cls.matrices_from_csv(dim, file_name_prefix + cls.matrices_csv_suffix)

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            cayley_graph_class_list=cayley_graph_class_list,
            bent_cayley_graph_index_matrix=bent_cayley_graph_index_matrix,
            dual_cayley_graph_index_matrix=dual_cayley_graph_index_matrix,
            weight_class_matrix=weight_class_matrix,
        )

    @classmethod
    def from_function(
        cls,
        bentf,
        list_dual_graphs: bool = True,
        limited_memory: bool = False,
        algorithm: str = default_algorithm,
    ):
        r"""
        Constructor from the ``BentFunction`` ``bentf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c3 = BentFunctionCGC.from_function(f)
            sage: dict(sorted(c3.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
            'bent_cayley_graph_index_matrix': [0 1 1 1]
            [1 1 0 1]
            [1 0 1 1]
            [1 1 1 0],
            'cayley_graph_class_list': ['C~', 'CK'],
            'dual_cayley_graph_index_matrix': [0 1 1 1]
            [1 1 0 1]
            [1 0 1 1]
            [1 1 1 0],
            'weight_class_matrix': [1 0 0 0]
            [0 0 1 0]
            [0 1 0 0]
            [0 0 0 1]}

        TESTS:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c4 = BentFunctionCGC.from_function(f,list_dual_graphs=False)
            sage: dict(sorted(c4.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
            'bent_cayley_graph_index_matrix': [0 1 1 1]
            [1 1 0 1]
            [1 0 1 1]
            [1 1 1 0],
            'cayley_graph_class_list': ['C~', 'CK'],
            'dual_cayley_graph_index_matrix': None,
            'weight_class_matrix': [1 0 0 0]
            [0 0 1 0]
            [0 1 0 0]
            [0 0 0 1]}
        """
        cp = BentFunctionCayleyGraphClassPart.from_function(
            bentf,
            list_dual_graphs=list_dual_graphs,
            limited_memory=limited_memory,
            algorithm=algorithm,
        )
        return cls(cp)

    @classmethod
    def from_parts(
        cls,
        prefix_basename: str,
        dir: str | None = None,
        limited_memory: bool = False,
    ):
        """
        Constructor from saved class parts.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassPart as BentFunctionCGCPart
            sage: import os.path
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: prefix = tmp_filename()
            sage: prefix_dirname = os.path.dirname(prefix)
            sage: prefix_basename = os.path.basename(prefix)
            sage: for row in range(4):
            ....:     c = BentFunctionCGCPart.from_function(f, c_start=row,c_stop=row+1)
            ....:     part_prefix = prefix_basename + "_" + str(row)
            ....:     c.save_mangled(part_prefix, dir=prefix_dirname)
            sage: cl1 = BentFunctionCGC.from_parts(prefix_basename, dir=prefix_dirname)
            sage: cl1.report(report_on_matrix_details=True)
            Algebraic normal form of Boolean function: x0*x1 + x0 + x1
            Function is bent.
            <BLANKLINE>
            Weight class matrix:
            [1 0 0 0]
            [0 0 1 0]
            [0 1 0 0]
            [0 0 0 1]
            <BLANKLINE>
            SDP design incidence structure t-design parameters: (True, (1, 4, 1, 1))
            <BLANKLINE>
            Classification of Cayley graphs and classification of Cayley graphs of duals are the same:
            <BLANKLINE>
            There are 2 extended Cayley classes in the extended translation class.
            <BLANKLINE>
            Matrix of indices of Cayley graphs:
            [0 1 1 1]
            [1 1 0 1]
            [1 0 1 1]
            [1 1 1 0]
            sage: for row in range(4):
            ....:     part_prefix = prefix_basename + "_" + str(row)
            ....:     BentFunctionCGCPart.remove_mangled(part_prefix, dir=prefix_dirname)
        """
        mangled_part_prefix = BentFunctionCayleyGraphClassPart.mangled_name(
            prefix_basename, dir=dir
        )
        file_name_list = sorted(glob.glob(mangled_part_prefix + "_[0-9]*.sobj"))

        part = load(file_name_list[0])
        algebraic_normal_form = part.algebraic_normal_form
        bentf = BentFunction(algebraic_normal_form)
        dim = bentf.nvariables()
        v = 1 << dim

        if part.bent_cayley_graph_index_matrix.ncols() != v:
            raise ValueError("Part column count does not match 2 ** dim")

        cayley_graph_class_bijection = (
            ShelveBijectiveList()
            if dim > 8 or (dim == 8 and limited_memory)
            else BijectiveList()
        )

        bent_cayley_graph_index_matrix = matrix(v, v)
        list_dual_graphs = part.dual_cayley_graph_index_matrix is not None
        dual_cayley_graph_index_matrix = matrix(v, v) if list_dual_graphs else None
        weight_class_matrix = matrix(v, v)

        for part_nbr, part_path in enumerate(file_name_list):
            if part_nbr > 0:
                part = load(part_path)
            whole_cg_index = {}
            for part_cg_index, g6 in enumerate(part.cayley_graph_class_list):
                whole_cg_index[part_cg_index] = (
                    cayley_graph_class_bijection.index_append(g6)
                )
            c_len = part.bent_cayley_graph_index_matrix.nrows()
            for part_c in range(c_len):
                c = part.c_start + part_c
                for b in range(v):
                    bent_cayley_graph_index_matrix[c, b] = whole_cg_index[
                        part.bent_cayley_graph_index_matrix[part_c, b]
                    ]
                    if list_dual_graphs:
                        dual_cayley_graph_index_matrix[c, b] = whole_cg_index[
                            part.dual_cayley_graph_index_matrix[part_c, b]
                        ]
                    weight_class_matrix[c, b] = part.weight_class_matrix[part_c, b]

        cayley_graph_class_list = cayley_graph_class_bijection.get_list()
        cayley_graph_class_bijection.close_dict()
        cayley_graph_class_bijection.remove_dict()

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            cayley_graph_class_list=cayley_graph_class_list,
            bent_cayley_graph_index_matrix=bent_cayley_graph_index_matrix,
            dual_cayley_graph_index_matrix=dual_cayley_graph_index_matrix,
            weight_class_matrix=weight_class_matrix,
        )

    def __eq__(self, other):
        r"""
        Test for strict equality between classifications.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: p = x0*x1
            sage: f1 = BentFunction(p)
            sage: c1 = BentFunctionCGC.from_function(f1)
            sage: f2 = BentFunction([0,0,0,1])
            sage: c2 = BentFunctionCGC.from_function(f2)
            sage: print(c2.algebraic_normal_form)
            x0*x1
            sage: print(c1 == c2)
            True
        """
        if other is None:
            return False
        if not isinstance(other, BentFunctionCayleyGraphClassification):
            return NotImplemented
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and self.cayley_graph_class_list == other.cayley_graph_class_list
            and self.bent_cayley_graph_index_matrix
            == other.bent_cayley_graph_index_matrix
            and self.dual_cayley_graph_index_matrix
            == other.dual_cayley_graph_index_matrix
            and self.weight_class_matrix == other.weight_class_matrix
        )

    def save_cg_class_list_as_csv(self, file_name: str) -> None:
        """
        Save the Cayley graph class list to a CSV file.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([1,0,1,1])
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: csv_name = tmp_filename(ext=".csv")
            sage: c2.save_cg_class_list_as_csv(csv_name)
            sage: cgcl_saved = BentFunctionCGC.cg_class_list_from_csv(csv_name)
            sage: print(cgcl_saved == c2.cayley_graph_class_list)
            True
            sage: os.remove(csv_name)
        """
        cg_list = self.cayley_graph_class_list
        fieldnames = ["cayley_graph_index", "canonical_label"]
        with open(file_name, "w") as cg_class_file:
            writer = csv.DictWriter(cg_class_file, fieldnames=fieldnames)
            writer.writeheader()
            for n, g6 in enumerate(cg_list):
                writer.writerow({"cayley_graph_index": n, "canonical_label": g6})

    def save_matrices_as_csv(self, file_name: str) -> None:
        """
        Save ``bent_cayley_graph_index_matrix``, ``dual_cayley_graph_index_matrix``,
        and ``weight_class_matrix`` to a CSV file.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([0,1,1,1])
            sage: dim = bf2.nvariables()
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: csv_name = tmp_filename(ext=".csv")
            sage: c2.save_matrices_as_csv(csv_name)
            sage: (ci_matrix,di_matrix,wc_matrix) = BentFunctionCGC.matrices_from_csv(dim, csv_name)
            sage: print(c2.bent_cayley_graph_index_matrix == ci_matrix)
            True
            sage: print(c2.dual_cayley_graph_index_matrix == di_matrix)
            True
            sage: print(c2.weight_class_matrix == wc_matrix)
            True
            sage: os.remove(csv_name)
        """
        bentf = BentFunction(self.algebraic_normal_form)
        dim = bentf.nvariables()
        v = 2 ** dim

        ci_matrix = self.bent_cayley_graph_index_matrix
        di_matrix = self.dual_cayley_graph_index_matrix
        wc_matrix = self.weight_class_matrix

        fieldnames = ["b", "c", "bent_cayley_graph_index", "weight_class"]
        if di_matrix is not None:
            fieldnames.append("dual_cayley_graph_index")
        with open(file_name, "w") as matrix_file:
            writer = csv.DictWriter(matrix_file, fieldnames=fieldnames)
            writer.writeheader()
            for c in range(v):
                for b in range(v):
                    row_dict = {
                        "b": b,
                        "c": c,
                        "bent_cayley_graph_index": ci_matrix[c, b],
                        "weight_class": wc_matrix[c, b],
                    }
                    if di_matrix is not None:
                        row_dict["dual_cayley_graph_index"] = di_matrix[c, b]
                    writer.writerow(row_dict)

    def save_as_csv(self, file_name_prefix: str) -> None:
        """
        Save the classification as three CSV files with a common prefix.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification as BentFunctionCGC
            sage: import os
            sage: bf2 = BentFunction([0,0,0,1])
            sage: c2 = BentFunctionCGC.from_function(bf2)
            sage: prefix = tmp_filename()
            sage: c2.save_as_csv(prefix)
            sage: c2_saved = BentFunctionCGC.from_csv(prefix)
            sage: print(c2 == c2_saved)
            True
            sage: os.remove(prefix + BentFunctionCGC.bent_function_csv_suffix)
            sage: os.remove(prefix + BentFunctionCGC.cg_class_list_csv_suffix)
            sage: os.remove(prefix + BentFunctionCGC.matrices_csv_suffix)
        """
        cls = type(self)
        bentf = BentFunction(self.algebraic_normal_form)
        bentf.save_as_csv(file_name_prefix + cls.bent_function_csv_suffix)
        self.save_cg_class_list_as_csv(file_name_prefix + cls.cg_class_list_csv_suffix)
        self.save_matrices_as_csv(file_name_prefix + cls.matrices_csv_suffix)
