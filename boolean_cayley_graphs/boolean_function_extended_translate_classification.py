r"""
Classification of boolean functions within an extended translation class
========================================================================

The ``boolean_function_extended_translate_classification`` module defines:

 * the ``BooleanFunctionExtendedTranslateClassification`` class;
   which represents the classification of the general linear classes
   within the extended translation class of a boolean function; and
 * the ``BooleanFunctionExtendedTranslateClassPart`` class,
   which represents part of an extended translate classification.

AUTHORS:

- Paul Leopardi (2023-01-26): initial version
- Paul Leopardi (2026-12-19): extract ``BooleanFunctionETBase`` and inherit
  ``Saveable`` directly on both classes

EXAMPLES:

::

    The classification of the boolean function defined by the polynomial x2 + x1*x2.

    sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
    sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
    ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
    sage: R2.<x1,x2> = BooleanPolynomialRing(2)
    sage: p = x2+x1*x2
    sage: f = BooleanFunctionImproved(p)
    sage: c = BooleanFunctionETC.from_function(f)
    sage: dict(sorted(c.__dict__.items()))
    {'algebraic_normal_form': x0*x1 + x1,
     'boolean_function_index_matrix': [0 2 1 3]
     [1 3 0 2]
     [2 0 3 1]
     [3 1 2 0],
     'boolean_function_list': [Boolean function with 2 variables,
      Boolean function with 2 variables,
      Boolean function with 2 variables,
      Boolean function with 2 variables],
     'general_linear_class_index_matrix': [0 0 1 0]
     [1 0 0 0]
     [0 0 0 1]
     [0 1 0 0],
     'general_linear_class_list': [Boolean function with 2 variables,
      Boolean function with 2 variables]}

REFERENCES:

The extended translation equivalence class and the general linear equivalence class
of a boolean function are defined by Leopardi [Leo2017]_.
"""
#*****************************************************************************
#       Copyright (C) 2016-2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from datetime import datetime
from sys import stdout

from sage.matrix.constructor import matrix

from boolean_cayley_graphs.boolean_function_et_base import (
    BooleanFunctionETBase,
    _GLClassifier,
)
from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
from boolean_cayley_graphs.containers import BijectiveList, List, ShelveBijectiveList
from boolean_cayley_graphs.saveable import Saveable
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = [
    "default_algorithm",
    "BooleanFunctionExtendedTranslateClassPart",
    "BooleanFunctionExtendedTranslateClassification",
]

default_algorithm = "sage"


class BooleanFunctionExtendedTranslateClassPart(BooleanFunctionETBase, Saveable):
    r"""
    Partial classification of the general linear classes within the
    extended translation equivalence class of a boolean function.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
        sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
        ....:     BooleanFunctionExtendedTranslateClassPart as BooleanFunctionETCPart)
        sage: R2.<x1,x2> = BooleanPolynomialRing(2)
        sage: p = x1+x2+x1*x2
        sage: f = BooleanFunctionImproved(p)
        sage: c1 = BooleanFunctionETCPart.from_function(f, c_stop=1)
        sage: print(c1)
        BooleanFunctionExtendedTranslateClassPart.from_function(BooleanFunctionImproved(x0*x1 + x0 + x1, c_start=0, c_stop=1))
        sage: latex(c1)
        \text{\texttt{BooleanFunctionExtendedTranslateClassPart.from{\char`\_}function(BooleanFunctionImproved(x0*x1{ }+{ }x0{ }+{ }x1,{ }c{\char`\_}start=0,{ }c{\char`\_}stop=1))}}
    """

    def __init__(self, *args, **kwargs):
        r"""
        Constructor from an object or from class attributes.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassPart as BooleanFunctionETCPart)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETCPart.from_function(f, c_stop=1)
            sage: c2 = BooleanFunctionETCPart(c1)
            sage: print(c1 == c2)
            True
        """
        if args:
            sobj = args[0]
            self.algebraic_normal_form = sobj.algebraic_normal_form
            self.boolean_function_index_matrix = sobj.boolean_function_index_matrix
            self.boolean_function_list = sobj.boolean_function_list
            self.general_linear_class_index_matrix = sobj.general_linear_class_index_matrix
            self.general_linear_class_list = sobj.general_linear_class_list
            self.c_start = sobj.c_start
        else:
            self.algebraic_normal_form = kwargs.pop("algebraic_normal_form")
            self.boolean_function_index_matrix = kwargs.pop(
                "boolean_function_index_matrix"
            )
            self.boolean_function_list = kwargs.pop("boolean_function_list")
            self.general_linear_class_index_matrix = kwargs.pop(
                "general_linear_class_index_matrix"
            )
            self.general_linear_class_list = kwargs.pop("general_linear_class_list")
            self.c_start = kwargs.pop("c_start")

    def _matrix_nrows(self) -> int:
        return int(self.boolean_function_index_matrix.nrows())

    def distinct_boolean_function_buffers(self) -> list[bytes]:
        return [
            bf.tt_buffer()
            if hasattr(bf, "tt_buffer")
            else BooleanFunctionImproved(bf).tt_buffer()
            for bf in self.boolean_function_list
        ]

    def boolean_function_at(self, c: int, b: int):
        idx = self.boolean_function_index_matrix[c - self.c_start, b]
        return self.boolean_function_list[idx]

    def boolean_function_plot_matrix(self):
        return self.boolean_function_index_matrix

    def general_linear_class_rep(self, idx: int):
        return self.general_linear_class_list[idx]

    def _repr_(self) -> str:
        r"""
        Sage string representation.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassPart as BooleanFunctionETCPart)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETCPart.from_function(f, c_stop=1)
            sage: print(c1)
            BooleanFunctionExtendedTranslateClassPart.from_function(BooleanFunctionImproved(x0*x1 + x0 + x1, c_start=0, c_stop=1))
        """
        c_stop = self.c_start + self.boolean_function_index_matrix.nrows()
        return (
            type(self).__name__
            + ".from_function(BooleanFunctionImproved("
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
        boolf,
        c_start: int = 0,
        c_stop: int | None = None,
        limited_memory: bool = False,
    ):
        r"""
        Constructor from the ``BooleanFunction`` ``boolf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassPart as BooleanFunctionETCPart)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETCPart.from_function(f,c_start=2,c_stop=4)
            sage: dict(sorted(c1.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
             'boolean_function_index_matrix': [0 2 1 3]
             [1 3 0 2],
             'boolean_function_list': [Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables],
             'c_start': 2,
             'general_linear_class_index_matrix': [0 1 0 0]
             [0 0 0 1],
             'general_linear_class_list': [Boolean function with 2 variables,
              Boolean function with 2 variables]}
        """
        timing = controls.timing

        dim = boolf.nvariables()
        v = 1 << dim
        c_start, c_stop = cls._resolve_c_bounds(v, c_start, c_stop)
        algebraic_normal_form = boolf.algebraic_normal_form()

        use_shelve = dim > 8 or (dim == 8 and limited_memory)
        boolean_function_bijection = (
            ShelveBijectiveList() if use_shelve else BijectiveList()
        )

        c_len = c_stop - c_start
        boolean_function_index_matrix = matrix(c_len, v)
        general_linear_class_index_matrix = matrix(c_len, v)
        classifier = _GLClassifier()

        prev_b = None

        def on_b(b: int) -> None:
            print(datetime.now(), b, end=" ")
            print(len(boolean_function_bijection.get_list()))
            stdout.flush()

        for b, c, bf_tt, tt_buf in cls._iter_zero_translates(
            boolf,
            c_start=c_start,
            c_stop=c_stop,
            progress_callback=on_b,
        ):
            if prev_b is not None and b != prev_b:
                boolean_function_bijection.sync()
            prev_b = b

            row = c - c_start
            boolean_function_index_matrix[row, b] = (
                boolean_function_bijection.index_append(bf_tt)
            )
            general_linear_class_index_matrix[row, b] = classifier.classify(
                bf_tt, tt_buf
            )

        if prev_b is not None:
            boolean_function_bijection.sync()

        boolean_function_list = boolean_function_bijection.get_list()
        boolean_function_bijection.close_dict()
        boolean_function_bijection.remove_dict()
        general_linear_class_list = List(classifier.rep_objects)

        if timing:
            print(datetime.now())
            stdout.flush()

        return cls(
            algebraic_normal_form=algebraic_normal_form,
            boolean_function_index_matrix=boolean_function_index_matrix,
            boolean_function_list=boolean_function_list,
            general_linear_class_index_matrix=general_linear_class_index_matrix,
            general_linear_class_list=general_linear_class_list,
            c_start=c_start,
        )

    def __eq__(self, other):
        r"""
        Test for strict equality between partial classifications.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassPart as BooleanFunctionETCPart)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: p = x0*x1
            sage: f1 = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETCPart.from_function(f1, c_stop=1)
            sage: f2 = BooleanFunctionImproved([0,0,0,1])
            sage: c2 = BooleanFunctionETCPart.from_function(f2, c_stop=1)
            sage: print(c2.algebraic_normal_form)
            x0*x1
            sage: print(c1 == c2)
            True
        """
        if other is None:
            return False
        if not isinstance(other, BooleanFunctionExtendedTranslateClassPart):
            return NotImplemented
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and self.boolean_function_list == other.boolean_function_list
            and self.boolean_function_index_matrix
            == other.boolean_function_index_matrix
            and self.general_linear_class_list == other.general_linear_class_list
            and self.general_linear_class_index_matrix
            == other.general_linear_class_index_matrix
            and self.c_start == other.c_start
        )


class BooleanFunctionExtendedTranslateClassification(BooleanFunctionETBase, Saveable):
    r"""
    Classification of the general linear classes within the
    extended translation equivalence class of a boolean function.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
        sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
        ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
        sage: R2.<x1,x2> = BooleanPolynomialRing(2)
        sage: p = x1+x2+x1*x2
        sage: f = BooleanFunctionImproved(p)
        sage: c1 = BooleanFunctionETC.from_function(f)
        sage: print(c1)
        BooleanFunctionExtendedTranslateClassification.from_function(BooleanFunctionImproved(x0*x1 + x0 + x1))
        sage: latex(c1)
        \text{\texttt{BooleanFunctionExtendedTranslateClassification.from{\char`\_}function(BooleanFunctionImproved(x0*x1{ }+{ }x0{ }+{ }x1))}}
    """

    bent_function_csv_suffix = "_bent_function.csv"
    cg_class_list_csv_suffix = "_cg_class_list.csv"
    matrices_csv_suffix = "_matrices.csv"

    def __init__(self, *args, **kwargs):
        r"""
        Constructor from an object or from class attributes.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETC.from_function(f)
            sage: c2 = BooleanFunctionETC(c1)
            sage: print(c1 == c2)
            True
        """
        if args:
            sobj = args[0]
            self.algebraic_normal_form = sobj.algebraic_normal_form
            self.boolean_function_index_matrix = sobj.boolean_function_index_matrix
            self.boolean_function_list = sobj.boolean_function_list
            self.general_linear_class_index_matrix = sobj.general_linear_class_index_matrix
            self.general_linear_class_list = sobj.general_linear_class_list
        else:
            self.algebraic_normal_form = kwargs.pop("algebraic_normal_form")
            self.boolean_function_index_matrix = kwargs.pop(
                "boolean_function_index_matrix"
            )
            self.boolean_function_list = kwargs.pop("boolean_function_list")
            self.general_linear_class_index_matrix = kwargs.pop(
                "general_linear_class_index_matrix"
            )
            self.general_linear_class_list = kwargs.pop("general_linear_class_list")

    def _matrix_nrows(self) -> int:
        return int(self.boolean_function_index_matrix.nrows())

    def distinct_boolean_function_buffers(self) -> list[bytes]:
        return [
            bf.tt_buffer()
            if hasattr(bf, "tt_buffer")
            else BooleanFunctionImproved(bf).tt_buffer()
            for bf in self.boolean_function_list
        ]

    def boolean_function_at(self, c: int, b: int):
        idx = self.boolean_function_index_matrix[c, b]
        return self.boolean_function_list[idx]

    def boolean_function_plot_matrix(self):
        return self.boolean_function_index_matrix

    def general_linear_class_rep(self, idx: int):
        return self.general_linear_class_list[idx]

    def _repr_(self) -> str:
        r"""
        Sage string representation.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETC.from_function(f)
            sage: print(c1)
            BooleanFunctionExtendedTranslateClassification.from_function(BooleanFunctionImproved(x0*x1 + x0 + x1))
        """
        return (
            type(self).__name__
            + ".from_function(BooleanFunctionImproved("
            + repr(self.algebraic_normal_form)
            + "))"
        )

    @classmethod
    def from_function(
        cls,
        boolf,
        list_dual_graphs: bool = True,
        limited_memory: bool = False,
    ):
        r"""
        Constructor from the ``BooleanFunctionImproved`` ``boolf``.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c3 = BooleanFunctionETC.from_function(f)
            sage: dict(sorted(c3.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
             'boolean_function_index_matrix': [0 2 1 3]
             [1 3 0 2]
             [2 0 3 1]
             [3 1 2 0],
             'boolean_function_list': [Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables],
             'general_linear_class_index_matrix': [0 1 1 1]
             [1 1 0 1]
             [1 0 1 1]
             [1 1 1 0],
             'general_linear_class_list': [Boolean function with 2 variables,
              Boolean function with 2 variables]}

        TESTS:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BooleanFunctionImproved(p)
            sage: c4 = BooleanFunctionETC.from_function(f,list_dual_graphs=False)
            sage: dict(sorted(c4.__dict__.items()))
            {'algebraic_normal_form': x0*x1 + x0 + x1,
             'boolean_function_index_matrix': [0 2 1 3]
             [1 3 0 2]
             [2 0 3 1]
             [3 1 2 0],
             'boolean_function_list': [Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables,
              Boolean function with 2 variables],
             'general_linear_class_index_matrix': [0 1 1 1]
             [1 1 0 1]
             [1 0 1 1]
             [1 1 1 0],
             'general_linear_class_list': [Boolean function with 2 variables,
              Boolean function with 2 variables]}
        """
        cp = BooleanFunctionExtendedTranslateClassPart.from_function(
            boolf, limited_memory=limited_memory
        )
        return cls(cp)

    def __eq__(self, other):
        r"""
        Test for strict equality between classifications.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
            ....:     BooleanFunctionExtendedTranslateClassification as BooleanFunctionETC)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: p = x0*x1
            sage: f1 = BooleanFunctionImproved(p)
            sage: c1 = BooleanFunctionETC.from_function(f1)
            sage: f2 = BooleanFunctionImproved([0,0,0,1])
            sage: c2 = BooleanFunctionETC.from_function(f2)
            sage: print(c2.algebraic_normal_form)
            x0*x1
            sage: print(c1 == c2)
            True
        """
        if other is None:
            return False
        if not isinstance(other, BooleanFunctionExtendedTranslateClassification):
            return NotImplemented
        return (
            self.algebraic_normal_form == other.algebraic_normal_form
            and self.boolean_function_index_matrix
            == other.boolean_function_index_matrix
            and self.boolean_function_list == other.boolean_function_list
            and self.general_linear_class_index_matrix
            == other.general_linear_class_index_matrix
            and self.general_linear_class_list == other.general_linear_class_list
        )
