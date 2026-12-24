r"""
Shared base class for bent-function Cayley graph classifications
================================================================

The ``bent_function_cayley_graph_base`` module defines
``BentFunctionCayleyGraphBase``, which centralizes extended-translate
enumeration, reporting, LaTeX table generation, and matrix plotting for both
the legacy ``BentFunctionCayleyGraphClassification`` classes and the
digest-based ``BentFunctionCayleyGraphETClass`` class.

AUTHORS:

- Paul Leopardi (2026-12-19): extracted from
  ``bent_function_cayley_graph_classification``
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
from datetime import datetime
from sys import stdout

import numpy as np
from numpy import argwhere, array
from sage.combinat.designs.incidence_structures import IncidenceStructure
from sage.functions.log import log
from sage.graphs.graph import Graph
from sage.graphs.strongly_regular_db import strongly_regular_from_two_weight_code
from sage.matrix.constructor import matrix
from sage.misc.latex import latex
from sage.plot.matrix_plot import matrix_plot
from sage.rings.integer import Integer

from boolean_cayley_graphs.bent_function import BentFunction
from boolean_cayley_graphs.binary_projective_two_weight_codes import (
    binary_projective_two_weight_27_6_12,
    binary_projective_two_weight_35_6_16,
)
from boolean_cayley_graphs.boolean_cayley_graph import boolean_cayley_graph
from boolean_cayley_graphs.boolean_linear_code import (
    linear_code_from_code_gens,
    print_latex_code_parameters,
)
from boolean_cayley_graphs.boolean_linear_code_graph import boolean_linear_code_graph
from boolean_cayley_graphs.extended_translate_base import ExtendedTranslateBase
from boolean_cayley_graphs.strongly_regular_graph import StronglyRegularGraph
from boolean_cayley_graphs.weight_class import weight_class
import boolean_cayley_graphs.cayley_graph_controls as controls

__all__ = ["default_algorithm", "BentFunctionCayleyGraphBase"]

default_algorithm = "sage"


class BentFunctionCayleyGraphBase(ExtendedTranslateBase):
    r"""
    Abstract base class for Cayley graph classifications of bent functions.

    Concrete subclasses inherit ``Saveable`` directly (when saveable) and
    implement the adapter hooks:

    - ``_matrix_nrows()``
    - ``cayley_graph_keys()``
    - ``graph6_for_key(key)``
    - ``bent_index_matrix()``
    - ``dual_index_matrix()``

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.bent_function import BentFunction
        sage: from boolean_cayley_graphs.bent_function_cayley_graph_base import (
        ....:     BentFunctionCayleyGraphBase)
        sage: R2.<x0,x1> = BooleanPolynomialRing(2)
        sage: f = BentFunction(x0*x1)
        sage: rows = list(BentFunctionCayleyGraphBase._iter_extended_translates(
        ....:     f, list_dual_graphs=False, c_start=0, c_stop=1))
        sage: len(rows)
        4
        sage: rows[0][:3]
        (0, 0, 0)
    """

    def cayley_graph_keys(self):
        r"""
        Return an ordered sequence of class keys.
        """
        raise NotImplementedError("Subclasses must implement cayley_graph_keys()")

    def graph6_for_key(self, key) -> str:
        r"""
        Return the canonical ``graph6`` string corresponding to ``key``.
        """
        raise NotImplementedError("Subclasses must implement graph6_for_key()")

    def bent_index_matrix(self):
        r"""
        Return a Sage integer matrix of indices ``0..k-1`` into ``cayley_graph_keys()``.
        """
        raise NotImplementedError("Subclasses must implement bent_index_matrix()")

    def dual_index_matrix(self):
        r"""
        Return a Sage integer matrix of dual indices into ``cayley_graph_keys()``,
        or ``None`` if dual graphs were not recorded.
        """
        raise NotImplementedError("Subclasses must implement dual_index_matrix()")

    @staticmethod
    def _iter_extended_translates(
        bentf: BentFunction,
        list_dual_graphs: bool = True,
        c_start: int = 0,
        c_stop: int | None = None,
        algorithm: str = default_algorithm,
        progress_callback: Callable[[int], None] | None = None,
    ) -> Iterator[tuple[int, int, int, str, str | None]]:
        r"""
        Yield ``(b, c, weight_class, cg_graph6, dg_graph6)`` over extended translates.

        Handles ``controls.checking`` assertions and ``controls.timing`` progress
        callbacks in one shared place for both legacy and digest-based classes.
        """
        checking = controls.checking
        timing = controls.timing

        dim = bentf.nvariables()
        v = 1 << dim
        c_start, c_stop = ExtendedTranslateBase._resolve_c_bounds(v, c_start, c_stop)

        f = bentf.extended_translate()
        for b in range(v):
            if timing and progress_callback is not None:
                progress_callback(b)

            fb = f(b)
            for c in range(c_start, c_stop):
                fbc = bentf.extended_translate(b, c, fb)
                cg = boolean_cayley_graph(dim, fbc).canonical_label(algorithm=algorithm)
                cg_g6 = cg.graph6_string()

                weight = sum(fbc(x) for x in range(v))
                wc = weight_class(v, weight)

                if checking and wc != 0 and wc != 1:
                    raise ValueError("Weight class is " + str(wc))

                dg_g6: str | None = None
                if list_dual_graphs:
                    bentfbc = BentFunction([fbc(x) for x in range(v)])
                    dual_fbc = bentfbc.walsh_hadamard_dual().extended_translate(d=wc)
                    dg = boolean_cayley_graph(dim, dual_fbc).canonical_label(algorithm=algorithm)
                    dg_g6 = dg.graph6_string()

                    if checking and dim > 2:
                        blcg = boolean_linear_code_graph(dim, fbc)
                        lg = (
                            blcg.canonical_label(algorithm=algorithm)
                            if wc == 0
                            else blcg.complement().canonical_label(algorithm=algorithm)
                        )
                        if lg != dg:
                            raise ValueError(
                                "Cayley graph of dual does not match"
                                + "graph from linear code at "
                                + str(b)
                                + ","
                                + str(c)
                            )
                yield (b, c, wc, cg_g6, dg_g6)

    @staticmethod
    def _check_sdp_design_matrix(
        bentf: BentFunction,
        weight_class_matrix,
        c_start: int,
        c_stop: int,
    ) -> None:
        r"""
        Verify ``weight_class_matrix`` against ``bentf.sdp_design_matrix()`` when checking.
        """
        v = 1 << bentf.nvariables()
        if controls.checking and c_start == 0 and c_stop == v:
            wc_mat = matrix(weight_class_matrix)
            sdp_design_matrix = bentf.sdp_design_matrix()
            if wc_mat != sdp_design_matrix:
                raise ValueError(
                    "weight_class_matrix != sdp_design_matrix"
                    + "\n"
                    + str(wc_mat)
                    + "\n"
                    + str(sdp_design_matrix)
                )

    def first_matrix_index_list(self) -> list[tuple[int, int] | None]:
        r"""
        Obtain a representative bent function corresponding to each extended Cayley class.

        OUTPUT:

        A list of tuples ``(i_n, j_n)`` of plain Python ``int`` values, each of
        which is the first index into ``self.bent_index_matrix()`` containing
        the entry ``n``, or ``None`` if entry ``n`` does not occur.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
            ....:     BentFunctionCayleyGraphClassification as BentFunctionCGC)
            sage: R2.<x1,x2> = BooleanPolynomialRing(2)
            sage: p = x1+x2+x1*x2
            sage: f = BentFunction(p)
            sage: c = BentFunctionCGC.from_function(f)
            sage: c.first_matrix_index_list()
            [(0, 0), (0, 1)]
        """
        tot_cayley_graph_classes = len(self.cayley_graph_keys())
        ci_matrix = self.bent_index_matrix()

        ci_array = array(ci_matrix)
        ci_where = [
            argwhere(ci_array == index)
            for index in range(tot_cayley_graph_classes)
        ]
        cb_list: list[tuple[int, int] | None] = [
            (
                None
                if ci_where[index].shape[0] == 0
                else (int(ci_where[index][0, 0]), int(ci_where[index][0, 1]))
            )
            for index in range(tot_cayley_graph_classes)
        ]
        return cb_list

    def report(
        self,
        report_on_matrix_details: bool = False,
        report_on_graph_details: bool = False,
    ) -> None:
        r"""
        Print a report on the classification.

        INPUT:

        - ``report_on_matrix_details`` -- boolean (default: ``False``).
          If ``True``, print each matrix.
        - ``report_on_graph_details`` -- boolean (default: ``False``).
          If ``True``, produce a detailed report for each Cayley graph.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
            ....:     BentFunctionCayleyGraphClassification as BentFunctionCGC)
            sage: R4.<x0,x1,x2,x3> = BooleanPolynomialRing(4)
            sage: p = x0+x0*x1+x2*x3
            sage: f = BentFunction(p)
            sage: c = BentFunctionCGC.from_function(f)
            sage: c.report()
            Algebraic normal form of Boolean function: x0*x1 + x0 + x2*x3
            Function is bent.
            <BLANKLINE>
            <BLANKLINE>
            SDP design incidence structure t-design parameters: (True, (2, 16, 6, 2))
            <BLANKLINE>
            Classification of Cayley graphs and classification of Cayley graphs of duals are the same:
            <BLANKLINE>
            There are 2 extended Cayley classes in the extended translation class.

        TESTS:

        Verify that ``report(report_on_graph_details=True)`` reports
        representatives matching each stored Cayley graph class when
        ``c_start > 0``, including when dual indices differ from bent
        indices::

            sage: import contextlib, io, re
            sage: import numpy as np
            sage: from boolean_cayley_graphs.bent_function import BentFunction
            sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
            ....:     BentFunctionCayleyGraphETClass)
            sage: from boolean_cayley_graphs.boolean_cayley_graph import (
            ....:     boolean_cayley_graph)
            sage: R2.<x0,x1> = BooleanPolynomialRing(2)
            sage: f = BentFunction(x0*x1)
            sage: part = BentFunctionCayleyGraphETClass.from_function(
            ....:     f, c_start=1, c_stop=2)
            sage: buf = io.StringIO()
            sage: with contextlib.redirect_stdout(buf):
            ....:     part.report(report_on_graph_details=True)
            sage: anfs = re.findall(
            ....:     r"Algebraic normal form of representative: (.+)",
            ....:     buf.getvalue())
            sage: keys = part.cayley_graph_keys()
            sage: [
            ....:     boolean_cayley_graph(2, BentFunction(R2(s)))
            ....:     .canonical_label(algorithm="sage").graph6_string()
            ....:     for s in anfs
            ....: ] == [part.graph6_for_key(k) for k in keys]
            True
            sage: dual_swapped = np.roll(
            ....:     part.bent_cayley_graph_digest_matrix, 1, axis=1)
            sage: part_diff_dual = BentFunctionCayleyGraphETClass(
            ....:     algebraic_normal_form=part.algebraic_normal_form,
            ....:     cayley_graph_dict=part.cayley_graph_dict,
            ....:     bent_cayley_graph_digest_matrix=part.bent_cayley_graph_digest_matrix,
            ....:     weight_class_matrix=part.weight_class_matrix,
            ....:     dual_cayley_graph_digest_matrix=dual_swapped,
            ....:     c_start=part.c_start,
            ....:     algorithm=part.algorithm,
            ....: )
            sage: buf = io.StringIO()
            sage: with contextlib.redirect_stdout(buf):
            ....:     part_diff_dual.report(report_on_graph_details=True)
            sage: anfs_dual = re.findall(
            ....:     r"Algebraic normal form of representative: (.+)",
            ....:     buf.getvalue())
            sage: [
            ....:     boolean_cayley_graph(2, BentFunction(R2(s)))
            ....:     .canonical_label(algorithm="sage").graph6_string()
            ....:     for s in anfs_dual
            ....: ] == [part_diff_dual.graph6_for_key(k) for k in keys]
            True
        """
        def graph_and_linear_code_report(
            bentf,
            report_on_matrix_details,
            report_on_graph_details,
            cayley_graph_class_list,
            pair_c_b_list,
            bent_cayley_graph_index_matrix,
            dual_cayley_graph_index_matrix=None,
        ):
            def print_compare(verb, a, b):
                print((verb + " the same." if a == b else a), end=" ")

            verbose = controls.verbose

            nbr_bent_cayley_graph_classes = len(
                np.unique(bent_cayley_graph_index_matrix)
            )
            print("")
            print("There are", nbr_bent_cayley_graph_classes, end=" ")
            print("extended Cayley classes in the extended translation class.")

            tot_cayley_graph_classes = len(cayley_graph_class_list)

            if dual_cayley_graph_index_matrix is not None:
                nbr_dual_cayley_graph_classes = len(
                    np.unique(dual_cayley_graph_index_matrix)
                )
                print("There are", nbr_dual_cayley_graph_classes, end=" ")
                print("extended Cayley classes of dual bent functions", end=" ")
                print("in the extended translation class,")
                print("and", tot_cayley_graph_classes, end=" ")
                print("extended Cayley classes in the union of the two.")

            if report_on_matrix_details:
                print("")
                print("Matrix of indices of Cayley graphs:")
                print(bent_cayley_graph_index_matrix)

                if dual_cayley_graph_index_matrix is not None:
                    print("Matrix of indices of Cayley graphs", end=" ")
                    print("of dual bent functions:")
                    print(dual_cayley_graph_index_matrix)

            if not report_on_graph_details:
                return

            print("")
            print("For each extended Cayley class in the extended translation class:")
            print("Clique polynomial, strongly regular parameters,", end=" ")
            print("rank, and order of a representative graph; and")
            print("linear code and generator matrix for a representative bent function:")

            for index in range(tot_cayley_graph_classes):
                print("")
                print("EC class", index, ":")
                c_b = pair_c_b_list[index]
                if c_b is None:
                    print("No such representative graph.")
                else:
                    row = Integer(c_b[0])
                    c = Integer(self.c_start) + row
                    b = Integer(c_b[1])
                    fb = f(b)
                    fbc = bentf.extended_translate(b, c, fb)
                    bent_fbc = BentFunction([fbc(x) for x in range(v)])
                    p = bent_fbc.algebraic_normal_form()
                    print("Algebraic normal form of representative:", p)
                    g = Graph(cayley_graph_class_list[index])
                    s = StronglyRegularGraph(g)
                    print("Clique polynomial:", end=" ")
                    print(s.stored_clique_polynomial)
                    print("Strongly regular parameters:", end=" ")
                    print(s.strongly_regular_parameters)
                    print("Rank:", s.rank, end=" ")
                    print("Order:", s.group_order)

                    if dual_cayley_graph_index_matrix is not None:
                        dual_index = dual_cayley_graph_index_matrix[row, b]
                        if dual_index != index:
                            print("Cayley graph of dual of representative differs:")
                            print("Index is", dual_index)
                            dual_g = Graph(cayley_graph_class_list[dual_index])
                            dual_s = StronglyRegularGraph(dual_g)
                            print("Clique polynomial", end=" ")
                            print_compare(
                                "is",
                                dual_s.stored_clique_polynomial,
                                s.stored_clique_polynomial,
                            )
                            print("")
                            print("Strongly regular parameters", end=" ")
                            print_compare(
                                "are",
                                dual_s.strongly_regular_parameters,
                                s.strongly_regular_parameters,
                            )
                            print("")
                            print("Rank", end=" ")
                            print_compare("is", dual_s.rank, s.rank)
                            print("Order", end=" ")
                            print_compare("is", dual_s.group_order, s.group_order)
                            print("")
                            if verbose:
                                if log(s.group_order, Integer(2)).is_integer():
                                    print("Order is a power of 2.")
                                else:
                                    print("")
                                    print("Automorphism group", end=" ")
                                    dual_a = dual_s.automorphism_group
                                    print(
                                        (
                                            "is"
                                            if dual_a.is_isomorphic(s.automorphism_group)
                                            else "is not"
                                        ),
                                        end=" ",
                                    )
                                    print("isomorphic.")

                    print("")
                    print("Linear code from representative:")
                    lc = bent_fbc.linear_code()
                    print(lc)
                    print("Generator matrix:")
                    print(lc.generator_matrix().echelon_form())
                    print("Linear code", end=" ")
                    print("is" if lc.is_projective() else "is not", end=" ")
                    print("projective.")
                    print("Weight distribution:", end=" ")
                    wd = lc.weight_distribution()
                    print(dict((w, wd[w]) for w in range(len(wd)) if wd[w] > 0))

        p = self.algebraic_normal_form
        print("Algebraic normal form of Boolean function:", p)
        bentf = BentFunction(p)
        f = bentf.extended_translate()

        dim = bentf.nvariables()
        v = 2 ** dim

        print("Function", ("is" if bentf.is_bent() else "is not"), "bent.")
        print("")
        D = matrix(self.weight_class_matrix)
        if report_on_matrix_details:
            print("Weight class matrix:")
            print(D)

        print("")
        print("SDP design incidence structure t-design parameters:", end=" ")
        I = IncidenceStructure(D)
        print(I.is_t_design(return_parameters=True))

        keys = self.cayley_graph_keys()
        cg_list = [self.graph6_for_key(k) for k in keys]
        ci_matrix = self.bent_index_matrix()
        di_matrix = self.dual_index_matrix()
        cb_list = self.first_matrix_index_list()

        print("")
        if di_matrix is None:
            print("Classification of Cayley graphs:")

            graph_and_linear_code_report(
                bentf,
                report_on_matrix_details,
                report_on_graph_details,
                cg_list,
                cb_list,
                ci_matrix,
            )
        else:
            print("Classification of Cayley graphs and", end=" ")
            print("classification of Cayley graphs of duals", end=" ")
            if ci_matrix == di_matrix:
                print("are the same:")

                graph_and_linear_code_report(
                    bentf,
                    report_on_matrix_details,
                    report_on_graph_details,
                    cg_list,
                    cb_list,
                    ci_matrix,
                )
            else:
                print("differ in matrices of indexes:")

                graph_and_linear_code_report(
                    bentf,
                    report_on_matrix_details,
                    report_on_graph_details,
                    cg_list,
                    cb_list,
                    ci_matrix,
                    di_matrix,
                )

    def print_latex_table_of_cayley_classes(
        self,
        width: int = 40,
        rows_per_table: int = 6,
    ) -> None:
        r"""
        Print a table of Cayley classes in LaTeX format.

        INPUT:

        - ``width`` -- integer (default: ``40``): the table width.
        - ``rows_per_table`` -- integer (default: ``6``): the number of rows
          before starting a new table.
        """
        def print_latex_header():
            print("\\small{}")
            print("\\begin{align*}")
            print("\\def\\arraystretch{1.2}")
            print("\\begin{array}{|cccl|}")
            print("\\hline")
            print("\\text{Class} &")
            print("\\text{Parameters} &")
            print("\\text{2-rank} &")
            print("\\text{Clique polynomial}")
            print("\\\\")
            print("\\hline")

        def print_latex_footer():
            print("\\hline")
            print("\\end{array}")
            print("\\end{align*}")

        print_latex_header()
        cg_list = [self.graph6_for_key(k) for k in self.cayley_graph_keys()]
        for n, g6 in enumerate(cg_list):
            if n > 0 and n % rows_per_table == 0:
                print_latex_footer()
                print("\\newpage")
                print_latex_header()

            print(n, "&")
            g = Graph(g6)
            srg = StronglyRegularGraph(g)
            print(srg.strongly_regular_parameters, "&")
            print(srg.rank, "&")
            cp = srg.stored_clique_polynomial
            print("\\begin{array}{l}")
            lf = latex(cp)
            cut = 0
            while cut >= 0 and len(lf) > width:
                cut = lf.rfind("+", 0, width)
                if cut > 0:
                    print(lf[:cut])
                if cut >= 0 and cut < len(lf):
                    print("\\,+")
                    print("\\\\")
                lf = lf[cut + 1 :]
            print(lf)
            print("\\end{array}")
            print("\\\\")

        print_latex_footer()

    def print_latex_table_of_tonchev_graphs(
        self,
        width: int = 40,
        algorithm: str = default_algorithm,
    ) -> None:
        r"""
        Print a table comparing Cayley graphs with graphs from Tonchev's codes.

        INPUT:

        - ``width`` -- integer (default: ``40``): the table width.
        - ``algorithm`` -- string (default: ``default_algorithm``):
          algorithm used for canonical labelling.

        .. NOTE::

            The comparison displayed in this table really only makes sense for
            bent functions in 6 dimensions.
        """
        print("\\begin{align*}")
        print("\\def\\arraystretch{1.2}")
        print("\\begin{array}{|ccl|}")
        print("\\hline")
        print("\\text{Class} &")
        print("\\text{Parameters} &")
        print("\\text{Reference}")
        print("\\\\")
        print("\\hline")

        tw_155 = binary_projective_two_weight_27_6_12()
        lc_155 = [linear_code_from_code_gens(tw) for tw in tw_155]
        sr_155 = [
            strongly_regular_from_two_weight_code(lc)
            .canonical_label(algorithm=algorithm)
            .graph6_string()
            for lc in lc_155
        ]

        tw_156 = binary_projective_two_weight_35_6_16()
        lc_156 = [linear_code_from_code_gens(tw) for tw in tw_156]
        sr_156 = [
            strongly_regular_from_two_weight_code(lc)
            .complement()
            .canonical_label(algorithm=algorithm)
            .graph6_string()
            for lc in lc_156
        ]

        cg_list = [self.graph6_for_key(k) for k in self.cayley_graph_keys()]
        for n, cg in enumerate(cg_list):
            for k, sr in enumerate(sr_155):
                if cg == sr:
                    print(n, "&", end=" ")
                    print_latex_code_parameters(lc_155[k])
                    print("& \\text{Table 1.155", end=" ")
                    print(k + 1, end=" ")
                    print("}")
                    print("\\\\")
            for k, sr in enumerate(sr_156):
                if cg == sr:
                    print(n, "&", end=" ")
                    print_latex_code_parameters(lc_156[k])
                    print("& \\text{Table 1.156", end=" ")
                    print(k + 1, end=" ")
                    print("(complement)}")
                    print("\\\\")

        print("\\hline")
        print("\\end{array}")
        print("\\end{align*}")

    def save_matrix_plots(
        self,
        figure_name: str,
        cmap: str = "gist_stern",
    ) -> None:
        r"""
        Plot the matrix attributes to figure files.

        Saves ``<figure_name>_bent_cayley_graph_index_matrix.png``,
        ``<figure_name>_dual_cayley_graph_index_matrix.png`` (when dual graphs
        are present), and ``<figure_name>_weight_class_matrix.png``.
        """
        matrices = [
            ("bent_cayley_graph_index_matrix", self.bent_index_matrix()),
            ("dual_cayley_graph_index_matrix", self.dual_index_matrix()),
            ("weight_class_matrix", matrix(self.weight_class_matrix)),
        ]
        for name, mat in matrices:
            if mat is None:
                continue
            graphic = matrix_plot(mat, cmap=cmap)
            graphic.save(figure_name + "_" + name + ".png")
