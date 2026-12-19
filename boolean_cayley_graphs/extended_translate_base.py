r"""
Shared base class for extended-translation classifications
========================================================

The ``extended_translate_base`` module defines ``ExtendedTranslateBase``,
a lightweight root base class providing shared grid metadata and row-bound
validation for extended-translation classification classes.

AUTHORS:

- Paul Leopardi (2026-12-19): initial version

EXAMPLES:

::

    sage: from boolean_cayley_graphs.extended_translate_base import (
    ....:     ExtendedTranslateBase)
    sage: ExtendedTranslateBase._resolve_c_bounds(16, 2, 8)
    (2, 8)
    sage: ExtendedTranslateBase._resolve_c_bounds(16, 0, None)
    (0, 16)
"""
#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

from sage.structure.sage_object import SageObject

__all__ = ["ExtendedTranslateBase"]


class ExtendedTranslateBase(SageObject):
    r"""
    Base class providing shared extended-translation grid properties.

    Concrete subclasses define ``algebraic_normal_form`` and implement
    ``_matrix_nrows()``. Full-class legacy subclasses rely on the class
    attribute default ``c_start = 0`` so their instance ``__dict__`` stays
    unchanged.
    """

    c_start: int = 0

    @property
    def dim(self) -> int:
        r"""
        Number of Boolean variables in ``self.algebraic_normal_form``.
        """
        return int(self.algebraic_normal_form.parent().ngens())

    @property
    def v(self) -> int:
        r"""
        Size of the domain :math:`\mathbb{F}_2^{\mathrm{dim}}`, equal to ``2 ** dim``.
        """
        return 1 << self.dim

    def _matrix_nrows(self) -> int:
        r"""
        Number of rows stored in the classification matrices.
        """
        raise NotImplementedError("Subclasses must implement _matrix_nrows()")

    @property
    def c_stop(self) -> int:
        r"""
        Exclusive upper bound of the stored ``c`` range.
        """
        return int(self.c_start) + self._matrix_nrows()

    @property
    def is_complete(self) -> bool:
        r"""
        Return ``True`` if this classification covers the full ``[0, v)`` range.
        """
        return int(self.c_start) == 0 and self.c_stop == self.v

    @staticmethod
    def _resolve_c_bounds(
        v: int,
        c_start: int = 0,
        c_stop: int | None = None,
    ) -> tuple[int, int]:
        r"""
        Validate and normalize a ``[c_start, c_stop)`` row range for domain size ``v``.

        INPUT:

        - ``v`` -- integer: domain size ``2 ** dim``.
        - ``c_start`` -- integer (default: ``0``).
        - ``c_stop`` -- integer or ``None`` (default: ``None``, meaning ``v``).

        OUTPUT:

        A validated ``(c_start, c_stop)`` pair of Python ``int`` values.

        TESTS:

        ::

            sage: from boolean_cayley_graphs.extended_translate_base import (
            ....:     ExtendedTranslateBase)
            sage: ExtendedTranslateBase._resolve_c_bounds(4, 1, 10)
            (1, 4)
            sage: ExtendedTranslateBase._resolve_c_bounds(4, 3, 2)
            Traceback (most recent call last):
            ...
            ValueError: Invalid c range [3, 2) for v=4
        """
        start = int(c_start)
        stop = int(v) if c_stop is None else min(int(c_stop), int(v))
        if not (0 <= start <= stop <= int(v)):
            raise ValueError(f"Invalid c range [{start}, {stop}) for v={v}")
        return (start, stop)
