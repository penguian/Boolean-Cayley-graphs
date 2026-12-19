r"""
Convert legacy classification ``.sobj`` files to the new ETClass formats
========================================================================

The ``convert_sobj`` module provides library functions and a CLI to load
legacy ``.sobj`` files (``BentFunctionCayleyGraphClassification``,
``BentFunctionCayleyGraphClassPart``,
``BooleanFunctionExtendedTranslateClassification``, and
``BooleanFunctionExtendedTranslateClassPart``), convert them to
``BentFunctionCayleyGraphETClass`` or ``BooleanFunctionETClass``, save the
new ``Saveable``-mangled ``.sobj`` files, and verify lossless round-trip
equivalence.

AUTHORS:

- Paul Leopardi (2026-12-19): initial version

EXAMPLES:

::

    sage: import os
    sage: from boolean_cayley_graphs.bent_function import BentFunction
    sage: from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
    ....:     BentFunctionCayleyGraphClassification)
    sage: from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
    ....:     BentFunctionCayleyGraphETClass)
    sage: from boolean_cayley_graphs.convert_sobj import convert_sobj_file
    sage: R2.<x0,x1> = BooleanPolynomialRing(2)
    sage: d = tmp_dir()
    sage: legacy = BentFunctionCayleyGraphClassification.from_function(BentFunction(x0*x1))
    sage: legacy.save_mangled("test_p2", dir=d)
    sage: in_path = BentFunctionCayleyGraphClassification.mangled_name("test_p2.sobj", dir=d)
    sage: out_path = convert_sobj_file(in_path, output_dir=d, verify=True)
    sage: os.path.basename(out_path)
    'BentFunctionCayleyGraphETClass__test_p2.sobj'
    sage: reloaded = BentFunctionCayleyGraphETClass.load_mangled("test_p2", dir=d)
    sage: reloaded.algorithm is None
    True
    sage: out_path2 = convert_sobj_file(in_path, output_dir=d, overwrite=True, verify=True, recanonicalize="sage")
    sage: BentFunctionCayleyGraphETClass.load_mangled("test_p2", dir=d).algorithm
    'sage'
"""
#*****************************************************************************
#       Copyright (C) 2026 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

import argparse
import glob
import os
import os.path

import numpy as np
from sage.misc.persist import load

from boolean_cayley_graphs.bent_function_cayley_graph_classification import (
    BentFunctionCayleyGraphClassPart,
    BentFunctionCayleyGraphClassification,
)
from boolean_cayley_graphs.bent_function_cayley_graph_et_class import (
    BentFunctionCayleyGraphETClass,
)
from boolean_cayley_graphs.boolean_function_et_class import BooleanFunctionETClass
from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
    BooleanFunctionExtendedTranslateClassPart,
    BooleanFunctionExtendedTranslateClassification,
)
from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
from boolean_cayley_graphs.graph_digest import entry_to_graph6
from boolean_cayley_graphs.saveable import register_legacy_unpickle_overrides

__all__ = [
    "convert_legacy_object",
    "verify_conversion",
    "convert_sobj_file",
    "convert_sobj_directory",
    "main",
]

_NEW_CLASS_PREFIXES = (
    "BentFunctionCayleyGraphETClass__",
    "BooleanFunctionETClass__",
)


def convert_legacy_object(
    obj,
    algorithm: str | None = None,
    recanonicalize: str | None = None,
):
    r"""
    Convert a legacy classification object to its new ``*ETClass`` counterpart.
    """
    if isinstance(
        obj,
        (BentFunctionCayleyGraphClassification, BentFunctionCayleyGraphClassPart),
    ):
        return BentFunctionCayleyGraphETClass.from_legacy(
            obj, algorithm=algorithm, recanonicalize=recanonicalize
        )
    if isinstance(
        obj,
        (
            BooleanFunctionExtendedTranslateClassification,
            BooleanFunctionExtendedTranslateClassPart,
        ),
    ):
        return BooleanFunctionETClass.from_legacy(obj)
    raise TypeError(f"Unsupported object type for conversion: {type(obj).__name__}")


def verify_conversion(
    legacy_obj,
    new_obj,
    recanonicalize: str | None = None,
) -> None:
    r"""
    Verify cell-by-cell equivalence between ``legacy_obj`` and ``new_obj``.

    Raises ``ValueError`` if any attribute or cell differs.
    """
    if legacy_obj.algebraic_normal_form != new_obj.algebraic_normal_form:
        raise ValueError("algebraic_normal_form mismatch")

    legacy_c_start = int(getattr(legacy_obj, "c_start", 0))
    if legacy_c_start != new_obj.c_start:
        raise ValueError(f"c_start mismatch: {legacy_c_start} != {new_obj.c_start}")

    if isinstance(new_obj, BentFunctionCayleyGraphETClass):
        legacy_wc = np.asarray(legacy_obj.weight_class_matrix, dtype=np.uint8)
        if not np.array_equal(legacy_wc, new_obj.weight_class_matrix):
            raise ValueError("weight_class_matrix mismatch")

        if recanonicalize is not None:
            if new_obj.algorithm != recanonicalize:
                raise ValueError(
                    f"algorithm mismatch: expected {recanonicalize!r}, got {new_obj.algorithm!r}"
                )
            from sage.graphs.graph import Graph

            legacy_g6_list = [
                Graph(entry_to_graph6(entry))
                .canonical_label(algorithm=recanonicalize)
                .graph6_string()
                for entry in legacy_obj.cayley_graph_class_list
            ]
        else:
            legacy_g6_list = [
                entry_to_graph6(entry) for entry in legacy_obj.cayley_graph_class_list
            ]
        if set(legacy_g6_list) != set(new_obj.cayley_graph_dict.values()):
            raise ValueError("Distinct graph6 sets do not match")

        rows, cols = legacy_wc.shape
        legacy_bent = legacy_obj.bent_cayley_graph_index_matrix
        for r in range(rows):
            for c in range(cols):
                expected = legacy_g6_list[int(legacy_bent[r, c])]
                actual = new_obj.cayley_graph_dict[
                    new_obj.bent_cayley_graph_digest_matrix[r, c].tobytes()
                ]
                if expected != actual:
                    raise ValueError(f"Bent graph6 mismatch at ({r}, {c})")

        legacy_dual = legacy_obj.dual_cayley_graph_index_matrix
        new_dual = new_obj.dual_cayley_graph_digest_matrix
        if (legacy_dual is None) != (new_dual is None):
            raise ValueError("Dual matrix presence mismatch")
        if legacy_dual is not None and new_dual is not None:
            for r in range(rows):
                for c in range(cols):
                    expected = legacy_g6_list[int(legacy_dual[r, c])]
                    actual = new_obj.cayley_graph_dict[new_dual[r, c].tobytes()]
                    if expected != actual:
                        raise ValueError(f"Dual graph6 mismatch at ({r}, {c})")
        return

    if isinstance(new_obj, BooleanFunctionETClass):
        if legacy_obj.num_boolean_functions != new_obj.num_boolean_functions:
            raise ValueError("num_boolean_functions mismatch")
        if legacy_obj.num_general_linear_classes != new_obj.num_general_linear_classes:
            raise ValueError("num_general_linear_classes mismatch")

        rows, cols = new_obj.boolean_function_matrix.shape
        legacy_bf_bufs = [
            bf.tt_buffer()
            if hasattr(bf, "tt_buffer")
            else BooleanFunctionImproved(bf).tt_buffer()
            for bf in legacy_obj.boolean_function_list
        ]
        legacy_bf_mat = legacy_obj.boolean_function_index_matrix
        for r in range(rows):
            for c in range(cols):
                expected = legacy_bf_bufs[int(legacy_bf_mat[r, c])]
                actual = new_obj.boolean_function_matrix[r, c].tobytes()
                if expected != actual:
                    raise ValueError(f"Boolean function tt_buffer mismatch at ({r}, {c})")

        legacy_gl_mat = np.asarray(legacy_obj.general_linear_class_index_matrix)
        if not np.array_equal(legacy_gl_mat, new_obj.general_linear_class_index_matrix):
            raise ValueError("general_linear_class_index_matrix mismatch")

        legacy_gl_bufs = [
            bf.tt_buffer()
            if hasattr(bf, "tt_buffer")
            else BooleanFunctionImproved(bf).tt_buffer()
            for bf in legacy_obj.general_linear_class_list
        ]
        if legacy_gl_bufs != new_obj.general_linear_class_list:
            raise ValueError("general_linear_class_list representative mismatch")
        return

    raise TypeError(f"Unsupported converted type: {type(new_obj).__name__}")


def _extract_mangled_suffix(input_path: str) -> str:
    basename = os.path.basename(input_path)
    if "__" not in basename or not basename.endswith(".sobj"):
        raise ValueError(
            f"Expected filename of form <ClassName>__<name>.sobj, got {basename!r}"
        )
    _, rest = basename.split("__", 1)
    return rest[:-5]


def convert_sobj_file(
    input_path: str,
    output_dir: str | None = None,
    overwrite: bool = False,
    verify: bool = True,
    algorithm: str | None = None,
    recanonicalize: str | None = None,
) -> str:
    r"""
    Load a legacy ``.sobj`` file, convert it, save it with the new class prefix,
    and optionally reload and verify round-trip equivalence.
    """
    name = _extract_mangled_suffix(input_path)
    out_dir = os.path.dirname(os.path.abspath(input_path)) if output_dir is None else output_dir
    os.makedirs(out_dir, exist_ok=True)

    register_legacy_unpickle_overrides()
    legacy_obj = load(input_path)
    new_obj = convert_legacy_object(
        legacy_obj, algorithm=algorithm, recanonicalize=recanonicalize
    )
    out_path = new_obj.__class__.mangled_name(name + ".sobj", dir=out_dir)

    if os.path.exists(out_path) and not overwrite:
        raise FileExistsError(f"Output file already exists: {out_path}")

    new_obj.save_mangled(name, dir=out_dir)

    if verify:
        reloaded = new_obj.__class__.load_mangled(name, dir=out_dir)
        if reloaded != new_obj:
            raise ValueError(f"Reloaded object does not equal saved object: {out_path}")
        verify_conversion(legacy_obj, reloaded, recanonicalize=recanonicalize)

    return out_path


def convert_sobj_directory(
    input_dir: str,
    output_dir: str | None = None,
    pattern: str = "*__*.sobj",
    overwrite: bool = False,
    verify: bool = True,
    algorithm: str | None = None,
    recanonicalize: str | None = None,
) -> list[str]:
    r"""
    Convert all legacy ``.sobj`` files matching ``pattern`` in ``input_dir``.

    Files already using ``BentFunctionCayleyGraphETClass__`` or
    ``BooleanFunctionETClass__`` prefixes are skipped.

    EXAMPLES:

    ::

        sage: import os
        sage: from boolean_cayley_graphs.boolean_function_improved import BooleanFunctionImproved
        sage: from boolean_cayley_graphs.boolean_function_extended_translate_classification import (
        ....:     BooleanFunctionExtendedTranslateClassification)
        sage: from boolean_cayley_graphs.convert_sobj import convert_sobj_directory
        sage: R2.<x0,x1> = BooleanPolynomialRing(2)
        sage: d = tmp_dir()
        sage: legacy = BooleanFunctionExtendedTranslateClassification.from_function(
        ....:     BooleanFunctionImproved(x0*x1))
        sage: legacy.save_mangled("test_bf", dir=d)
        sage: paths = convert_sobj_directory(d, output_dir=d, verify=True)
        sage: [os.path.basename(p) for p in paths]
        ['BooleanFunctionETClass__test_bf.sobj']
    """
    out_dir = input_dir if output_dir is None else output_dir
    written: list[str] = []
    for path in sorted(glob.glob(os.path.join(input_dir, pattern))):
        basename = os.path.basename(path)
        if basename.startswith(_NEW_CLASS_PREFIXES):
            continue
        written.append(
            convert_sobj_file(
                path,
                output_dir=out_dir,
                overwrite=overwrite,
                verify=verify,
                algorithm=algorithm,
                recanonicalize=recanonicalize,
            )
        )
    return written


def main(argv: list[str] | None = None) -> int:
    r"""
    Command-line entry point for converting legacy ``.sobj`` files.
    """
    parser = argparse.ArgumentParser(
        description="Convert legacy Boolean-Cayley-graphs .sobj files to *ETClass formats."
    )
    parser.add_argument("input_path", help="Legacy .sobj file or directory containing .sobj files.")
    parser.add_argument("-o", "--output-dir", default=None, help="Output directory (defaults to input directory).")
    parser.add_argument("--pattern", default="*__*.sobj", help="Glob pattern when input_path is a directory.")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing output files.")
    parser.add_argument("--no-verify", action="store_true", help="Skip reload and cell-by-cell verification.")
    parser.add_argument("--algorithm", default=None, help="Optional algorithm provenance for converted Cayley graph classes.")
    parser.add_argument(
        "--recanonicalize",
        choices=("sage", "bliss"),
        default=None,
        help="Re-canonicalize legacy Cayley graphs with the given algorithm and persist provenance.",
    )
    args = parser.parse_args(argv)

    verify = not args.no_verify
    if os.path.isdir(args.input_path):
        written = convert_sobj_directory(
            args.input_path,
            output_dir=args.output_dir,
            pattern=args.pattern,
            overwrite=args.overwrite,
            verify=verify,
            algorithm=args.algorithm,
            recanonicalize=args.recanonicalize,
        )
        for out_path in written:
            print(out_path)
    else:
        out_path = convert_sobj_file(
            args.input_path,
            output_dir=args.output_dir,
            overwrite=args.overwrite,
            verify=verify,
            algorithm=args.algorithm,
            recanonicalize=args.recanonicalize,
        )
        print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
