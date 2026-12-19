#*****************************************************************************
#       Copyright (C) 2016 Paul Leopardi paul.leopardi@gmail.com
#
#  Distributed under the terms of the GNU General Public License (GPL)
#  as published by the Free Software Foundation; either version 2 of
#  the License, or (at your option) any later version.
#                  http://www.gnu.org/licenses/
#*****************************************************************************

import copy
import numpy as np


from boolean_cayley_graphs.bent_function import BentFunction
from boolean_cayley_graphs.bent_function_cayley_graph_classification import BentFunctionCayleyGraphClassification
from boolean_cayley_graphs.bent_function_cayley_graph_et_class import BentFunctionCayleyGraphETClass
from boolean_cayley_graphs.containers import BijectiveList
from sage.structure.sage_object import register_unpickle_override

import boolean_cayley_graphs.cayley_graph_controls as controls

load("bent_function_extended_affine_representative_polynomials.sage")


def save_boolean_dimension_cayley_graph_classifications(
    dim,
    start=1,
    stop=None,
    dir=None,
    classification_class=BentFunctionCayleyGraphClassification):
    r"""
    """
    verbose = controls.verbose

    p = bent_function_extended_affine_representative_polynomials(dim)
    c = [None]*len(p)
    if stop is None:
        stop = len(p)
    for n in range(start, stop):
        if verbose:
            print('Function', n, ':')
        f = BentFunction(p[n])
        c[n] = classification_class.from_function(f)
        name_n = 'p'+str(dim)+'_'+str(n)
        c[n].save_mangled(name_n, dir=dir)
        if verbose:
            c[n].report()
    return c


def load_boolean_dimension_cayley_graph_classifications(
    dim,
    start=1,
    stop=None,
    dir=None,
    classification_class=BentFunctionCayleyGraphClassification):
    r"""
    """
    verbose = controls.verbose

    if classification_class is BentFunctionCayleyGraphClassification:
        register_unpickle_override(
            'bent_function_cayley_graph_classification',
            'BentFunctionCayleyGraphClassification',
            BentFunctionCayleyGraphClassification)

    p = bent_function_extended_affine_representative_polynomials(dim)
    c = [None]*len(p)
    if stop is None:
        stop = len(p)
    for n in range(start, stop):
        if verbose:
            print('Function', n, ':')
        name_n = 'p'+str(dim)+'_'+str(n)
        c[n] = classification_class.load_mangled(
            name_n,
            dir=dir)
        if verbose:
            c[n].report()
    return c


class BooleanDimensionCayleyGraphReclassification(SageObject):
    r"""
    """


    def __init__(self, cc):
        r"""
        """
        verbose = controls.verbose

        self.dim = 0
        self.classification_list = copy.deepcopy(cc)
        c = self.classification_list
        self.reclassification_table = [None]*len(c)
        r = self.reclassification_table

        non_none = [item for item in c if item is not None]
        is_et_class = [isinstance(item, BentFunctionCayleyGraphETClass) for item in non_none]
        if any(is_et_class) and not all(is_et_class):
            raise TypeError(
                "Cannot mix BentFunctionCayleyGraphETClass and legacy classifications"
            )

        if non_none and all(is_et_class):
            global_dict = {}
            algorithms = set()
            for n in range(len(c)):
                if c[n] is None:
                    continue
                if c[n].algorithm is not None:
                    algorithms.add(c[n].algorithm)
                for digest, g6 in c[n].cayley_graph_dict.items():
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

            for n in range(len(c)):
                if c[n] is None:
                    continue
                if verbose:
                    print(n, ':')
                if self.dim == 0:
                    self.dim = c[n].dim

                local_keys = c[n].cayley_graph_keys()
                cg_index_matrix = np.asarray(c[n].bent_index_matrix())
                dg_index_matrix = np.asarray(c[n].dual_index_matrix())
                cb_index_list = c[n].first_matrix_index_list()
                r[n] = matrix(5, len(local_keys))

                c_class_counts = np.histogram(
                    cg_index_matrix, list(range(len(local_keys) + 1))
                )[0]
                d_class_counts = np.histogram(
                    dg_index_matrix, list(range(len(local_keys) + 1))
                )[0]

                for i in range(len(local_keys)):
                    reclass_index = global_key_to_idx[local_keys[i]]
                    r[n][0, i] = reclass_index
                    cb_index = cb_index_list[i]
                    c_index = cb_index[0]
                    b_index = cb_index[1]
                    assert cg_index_matrix[c_index, b_index] == i
                    j = int(dg_index_matrix[c_index, b_index])
                    r[n][1, i] = i
                    r[n][2, i] = c_class_counts[i]
                    r[n][3, i] = j
                    r[n][4, i] = d_class_counts[j]

                # Digest matrices are already content-addressed; updating the
                # dictionary gives global indices with zero matrix rewriting.
                c[n].cayley_graph_dict = dict(global_dict)

                if verbose:
                    print(r[n])

            self.cayley_graph_dict = global_dict
            self.cayley_graph_class_list = [global_dict[d] for d in global_keys]
            return

        cayley_graph_class_bijection = BijectiveList()
        for n in range(len(c)):
            if c[n] is not None:
                if verbose:
                    print(n, ':')
                if self.dim == 0:
                    p = c[n].algebraic_normal_form
                    bentf = BentFunction(p)
                    self.dim = bentf.nvariables()

                cg_class_list   = c[n].cayley_graph_class_list
                cg_index_matrix = np.matrix(c[n].bent_cayley_graph_index_matrix)
                dg_index_matrix = np.matrix(c[n].dual_cayley_graph_index_matrix)
                cb_index_list   = c[n].first_matrix_index_list()
                r[n] = matrix(5, len(cg_class_list))

                c_class_counts = np.histogram(cg_index_matrix,
                                              list(range(len(cg_class_list) + 1)))[0]
                d_class_counts = np.histogram(dg_index_matrix,
                                              list(range(len(cg_class_list) + 1)))[0]

                new_cg_index_matrix = cg_index_matrix.copy()
                for i in range(len(cg_class_list)):
                    g = cg_class_list[i]
                    reclass_index = cayley_graph_class_bijection.index_append(g)
                    r[n][0, i] = reclass_index
                    cb_index = cb_index_list[i]
                    c_index = cb_index[0]
                    b_index = cb_index[1]
                    assert cg_index_matrix[c_index, b_index] == i
                    new_cg_index_matrix = np.where(cg_index_matrix == i,
                                                   reclass_index,
                                                   new_cg_index_matrix)
                    j = dg_index_matrix[c_index, b_index]
                    r[n][1, i] = i
                    r[n][2, i] = c_class_counts[i]
                    r[n][3, i] = j
                    r[n][4, i] = d_class_counts[j]
                c[n].bent_cayley_graph_index_matrix = new_cg_index_matrix

                new_dg_index_matrix = dg_index_matrix.copy()
                for i in range(len(cg_class_list)):
                    reclass_index = r[n][0, i]
                    new_dg_index_matrix = np.where(dg_index_matrix == i,
                                                   reclass_index,
                                                   new_dg_index_matrix)
                c[n].dual_cayley_graph_index_matrix = new_dg_index_matrix

                if verbose:
                    print(r[n])

        # Get the list part of the BijectiveList.
        self.cayley_graph_class_list = cayley_graph_class_bijection.get_list()


    def save_matrix_plots(self, prefix='re', cmap='gist_stern'):
        r"""
        """
        c = self.classification_list
        for n in range(len(c)):
            if c[n] is not None:
                figure_name = prefix + str(self.dim) + '_' + str(n)
                c[n].save_matrix_plots(figure_name, cmap=cmap)
