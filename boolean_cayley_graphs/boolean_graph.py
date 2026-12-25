r"""
Boolean graphs
==============

The ``boolean_graph`` module defines
the ``BooleanGraph``  class,
which represents a Graph whose order is a power of 2.

AUTHORS:

- Paul Leopardi (2017-11-11): initial version

"""
#*****************************************************************************
#       Copyright (C) 2017 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from math import log

from sage.graphs.graph import Graph
from sage.matrix.constructor import matrix
from sage.rings.finite_rings.finite_field_constructor import FiniteField as GF
from sage.rings.integer import Integer

from boolean_cayley_graphs.integer_bits import base2
from boolean_cayley_graphs.linear import is_linear
from boolean_cayley_graphs.saveable import Saveable

default_algorithm = "sage"


class BooleanGraph(Graph, Saveable):
    """
    A Graph whose order is a power of 2.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.boolean_graph import BooleanGraph
        sage: g16 = BooleanGraph(16)
        sage: g16.order()
        16

    TESTS:

    ::

        sage: from boolean_cayley_graphs.boolean_graph import BooleanGraph
        sage: g16 = BooleanGraph(16)
        sage: print(g16)
        Graph on 16 vertices
    """


    def __init__(self, *args, **kwargs):
        """
        A Graph whose order is a power of 2.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_graph import BooleanGraph
            sage: g16 = BooleanGraph(8)
            sage: g16.order()
            8
        """
        super(BooleanGraph, self).__init__(*args, **kwargs)

        if not log(self.order(),2).is_integer():
            raise ValueError


    def is_linear_isomorphic(
        self, 
        other, 
        certificate=False,
        algorithm=default_algorithm):
        r"""
        Check that the two BooleanGraphs ``self`` and ``other`` are isomorphic
        and that the isomorphism is given by a GF(2) linear mapping on the
        vector space of vertices.

        INPUT:

        - ``self`` -- the current object.
        - ``other`` -- another object of class BooleanGraph.
        - ``certificate`` -- bool (default False). If true, return a GF(2) matrix
           that defines the isomorphism.
        - ``algorithm`` -- string (default ``default_algorithm``). Algorithm used
           for canonical labelling and automorphism group computation (e.g.,
           ``'sage'`` or ``'bliss'``).

        OUTPUT:

        If ``certificate`` is false, a bool value.
        If ``certificate`` is true, a tuple consisting of either (False, None)
        or (True, M), where M is a GF(2) matrix that defines the isomorphism.

        EXAMPLES:

        ::

            sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
            sage: from boolean_cayley_graphs.boolean_graph import BooleanGraph
            sage: bf1 = BooleanFunctionImproved([0,1,0,0])
            sage: cg1 = BooleanGraph(bf1.cayley_graph())
            sage: bf2 = BooleanFunctionImproved([0,0,1,0])
            sage: cg2 = BooleanGraph(bf2.cayley_graph())
            sage: cg1.is_linear_isomorphic(cg2)
            True
            sage: cg2.is_linear_isomorphic(cg1, certificate=True)
            (
                  [0 1]
            True, [1 0]
            )

        TESTS:

        Verify that non-linearly isomorphic graphs (even when graph-isomorphic)
        are rejected symmetrically with no false positives::

            sage: from sage.graphs.graph import Graph
            sage: from boolean_cayley_graphs.boolean_graph import BooleanGraph
            sage: g1 = BooleanGraph(Graph(
            ....:     [[0, 1, 2, 3], [(0, 1), (0, 2), (1, 2)]],
            ....:     format="vertices_and_edges"))
            sage: g2 = BooleanGraph(Graph(
            ....:     [[0, 1, 2, 3], [(1, 2), (1, 3), (2, 3)]],
            ....:     format="vertices_and_edges"))
            sage: g1.is_linear_isomorphic(g2)
            False
            sage: g1.is_linear_isomorphic(g2, certificate=True)
            (False, None)
            sage: g2.is_linear_isomorphic(g1)
            False

        Verify certificate validity and absence of false negatives on linearly
        isomorphic 8-vertex graphs::

            sage: def apply_mat(M, dim, i):
            ....:     v = vector(GF(2), [(i >> k) & 1 for k in range(dim)])
            ....:     w = M * v
            ....:     return sum(int(w[k]) << k for k in range(dim))
            sage: def cert_valid(ga, gb, dim, M):
            ....:     if M is None or not M.is_invertible():
            ....:         return False
            ....:     n = 1 << dim
            ....:     return all(
            ....:         ga.has_edge(u, v) == gb.has_edge(
            ....:             apply_mat(M, dim, u), apply_mat(M, dim, v))
            ....:         for u in range(n) for v in range(u + 1, n))
            sage: A = matrix(GF(2), [[1, 1, 0], [0, 1, 1], [0, 0, 1]])
            sage: edges_a = [(0, 1), (0, 5), (1, 2), (6, 7)]
            sage: edges_b = [
            ....:     (apply_mat(A, 3, u), apply_mat(A, 3, v)) for u, v in edges_a]
            sage: ga = BooleanGraph(Graph(
            ....:     [list(range(8)), edges_a], format="vertices_and_edges"))
            sage: gb = BooleanGraph(Graph(
            ....:     [list(range(8)), edges_b], format="vertices_and_edges"))
            sage: ok1, M1 = ga.is_linear_isomorphic(gb, certificate=True)
            sage: ok1, cert_valid(ga, gb, 3, M1)
            (True, True)
            sage: ok2, M2 = gb.is_linear_isomorphic(ga, certificate=True)
            sage: ok2, cert_valid(gb, ga, 3, M2)
            (True, True)
            sage: edges_x1 = [
            ....:     (0, 1), (0, 3), (1, 5), (1, 6), (1, 7),
            ....:     (2, 3), (2, 4), (2, 7), (4, 5), (4, 6), (5, 6)]
            sage: edges_x2 = [
            ....:     (apply_mat(A, 3, u), apply_mat(A, 3, v)) for u, v in edges_x1]
            sage: x1 = BooleanGraph(Graph(
            ....:     [list(range(8)), edges_x1], format="vertices_and_edges"))
            sage: x2 = BooleanGraph(Graph(
            ....:     [list(range(8)), edges_x2], format="vertices_and_edges"))
            sage: ok3, M3 = x1.is_linear_isomorphic(x2, certificate=True)
            sage: ok3, cert_valid(x1, x2, 3, M3)
            (True, True)
            sage: ok4, M4 = x2.is_linear_isomorphic(x1, certificate=True)
            sage: ok4, cert_valid(x2, x1, 3, M4)
            (True, True)

        Verify that ``algorithm`` is forwarded and edge cases are handled::

            sage: g1.is_linear_isomorphic(g1, algorithm="invalid_alg")
            Traceback (most recent call last):
            ...
            ValueError: ...
            sage: h1 = BooleanGraph(Graph(
            ....:     [list(range(8)), [(0, 1), (0, 2), (0, 3)]],
            ....:     format="vertices_and_edges"))
            sage: h2 = BooleanGraph(Graph(
            ....:     [list(range(8)), [(0, 1), (0, 2), (0, 4)]],
            ....:     format="vertices_and_edges"))
            sage: h1.is_linear_isomorphic(h2), h2.is_linear_isomorphic(h1)
            (False, False)
            sage: BooleanGraph(4).is_linear_isomorphic(
            ....:     BooleanGraph(8), certificate=True)
            (False, None)
            sage: ok0, M0 = BooleanGraph(1).is_linear_isomorphic(
            ....:     BooleanGraph(1), certificate=True)
            sage: ok0, M0.dimensions()
            (True, (0, 0))
            sage: ga.is_linear_isomorphic(gb, algorithm="bliss")  # optional - bliss
            True
            sage: from unittest.mock import patch  # optional - bliss
            sage: with patch.object(  # optional - bliss
            ....:     h1, "automorphism_group", wraps=h1.automorphism_group
            ....: ) as spy:
            ....:     res = h1.is_linear_isomorphic(h2, algorithm="bliss")
            ....:     (res, spy.call_args.kwargs.get("algorithm"))
            (False, 'bliss')
            sage: g5 = BooleanGraph(4)
            sage: g5.add_vertex(4)
            sage: g5.is_linear_isomorphic(g5, certificate=True)
            Traceback (most recent call last):
            ...
            ValueError: self must have positive power-of-two order v and vertex set range(v)
            sage: g_bad = BooleanGraph(Graph([(1, 2), (2, 3), (3, 4), (4, 1)]))
            sage: g1.is_linear_isomorphic(g_bad)
            Traceback (most recent call last):
            ...
            ValueError: other must have positive power-of-two order v and vertex set range(v)
        """
        v = int(self.order())
        if (
            v <= 0
            or (v & (v - 1)) != 0
            or set(self.vertices(sort=False)) != set(range(v))
        ):
            raise ValueError(
                "self must have positive power-of-two order v and vertex set range(v)"
            )
        other_v = int(other.order())
        if (
            other_v <= 0
            or (other_v & (other_v - 1)) != 0
            or set(other.vertices(sort=False)) != set(range(other_v))
        ):
            raise ValueError(
                "other must have positive power-of-two order v and vertex set range(v)"
            )
        if other_v != v or self.degree(0) != other.degree(0):
            return (False, None) if certificate else False

        dim = v.bit_length() - 1
        partition = [[0]] if v == 1 else [[0], list(range(1, v))]

        # Check isomorphism preserving vertex 0 via canonical labels and
        # build a 0-fixing isomorphism m0: self -> other from the certificates.
        self_canon, self_cert = self.canonical_label(
            partition=partition, algorithm=algorithm, certificate=True
        )
        other_canon, other_cert = other.canonical_label(
            partition=partition, algorithm=algorithm, certificate=True
        )
        if self_canon != other_canon:
            return (False, None) if certificate else False

        other_cert_inv = {label: y for y, label in other_cert.items()}
        m0 = [other_cert_inv[self_cert[x]] for x in range(v)]

        # Check if m0 itself is linear.
        result = is_linear(dim, m0.__getitem__, certificate)
        if certificate:
            if result[0]:
                return result
        elif result:
            return True

        # Every 0-fixing isomorphism from self to other has the form x -> m0[p(x)]
        # for p in the 0-stabilizer of Aut(self).
        stab0 = self.automorphism_group(partition=partition, algorithm=algorithm)
        for p in stab0:
            p_mapping = lambda x, p=p: m0[p(x)]
            result = is_linear(dim, p_mapping, certificate)
            if certificate:
                if result[0]:
                    return result
            elif result:
                return True

        return (False, None) if certificate else False
