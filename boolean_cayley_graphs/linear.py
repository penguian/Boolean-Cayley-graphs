r"""
Tests for GF(2) linear algebra
==============================

The ``linear`` module defines functions that
test for linearity of functions defined on
GF(2) vector spaces.

AUTHORS:

- Paul Leopardi (2023-01-16): initial version

"""
#*****************************************************************************
#       Copyright (C) 2016-2023 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************


from sage.matrix.constructor import Matrix
from sage.rings.finite_rings.finite_field_constructor import FiniteField as GF
from sage.rings.integer import Integer
from boolean_cayley_graphs.integer_bits import base2

encoding = "UTF-8"


def is_linear(dim, perm, certificate=False):
    r"""
    Check if a permutation on `range(2**dim)` is linear on `GF(2)**dim`.

    INPUT:

    - ``dim`` -- the dimension of the GF(2) linear space.
    - ``perm`` -- a function from `range(2**dim)` to iself, usually a permutation.
    - ``certificate`` -- bool (default False). If true, return the GF(2) matrix
       that corresponds to the permutation.

    OUTPUT:

    If ``certificate`` is false, a bool value.
    If ``certificate`` is true, a tuple consisting of either (False, None)
    or (True, M), where M is a GF(2) matrix that corresponds to the permutation.

    EXAMPLES:

    ::

        sage: from boolean_cayley_graphs.linear import is_linear
        sage: dim = 2
        sage: perm1 = lambda x: x*3 % 4
        sage: is_linear(dim, perm1)
        True
        sage: is_linear(dim, perm1, certificate=True)
        (
              [1 0]
        True, [1 1]
        )
        sage: perm2 = lambda x: (x+1) % 4
        sage: is_linear(dim, perm2)
        False
        sage: is_linear(dim, perm2, certificate=True)
        (False, None)

    TESTS:

    ::

        sage: from boolean_cayley_graphs.linear import is_linear
        sage: is_linear(1, lambda x: x, certificate=True)
        (True, [1])
        sage: is_linear(1, lambda x: x ^^ 1, certificate=True)
        (False, None)
        sage: cols = [3, 6, 4]
        sage: def lin3(x):
        ....:     return ((cols[0] if x & 1 else 0)
        ....:             ^^ (cols[1] if x & 2 else 0)
        ....:             ^^ (cols[2] if x & 4 else 0))
        sage: ok, M = is_linear(3, lin3, certificate=True)
        sage: ok and M.is_invertible()
        True
        sage: M
        [1 0 0]
        [1 1 0]
        [0 1 1]
        sage: is_linear(3, lambda x: 7 if x == 6 else (6 if x == 7 else lin3(x)), certificate=True)
        (False, None)
    """
    v = 1 << dim

    # If perm(0) != 0 then perm cannot be linear.
    if perm(0) != 0:
        return (False, None) if certificate else False

    # Record images of the standard basis vectors 1 << a.
    basis_imgs = [int(perm(1 << a)) for a in range(dim)]

    # Verify linearity on all remaining vectors via the LSB XOR recurrence.
    if dim > 1:
        expected = [0] * v
        for a in range(dim):
            expected[1 << a] = basis_imgs[a]
        for x in range(1, v):
            lsb = x & -x
            if x == lsb:
                continue
            exp_x = expected[x ^ lsb] ^ basis_imgs[lsb.bit_length() - 1]
            expected[x] = exp_x
            if int(perm(x)) != exp_x:
                return (False, None) if certificate else False

    if certificate:
        perm_m = Matrix(GF(2), [base2(dim, Integer(y)) for y in basis_imgs])
        return (True, perm_m.transpose())
    return True
