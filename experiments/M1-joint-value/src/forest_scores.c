#include <math.h>
#include <R.h>
#include <Rinternals.h>

/* Native mean criterion sums stored terminal-node means in tree order.
   V8 uses exactly two numeric predictors (Z1, Z2), with <= splitting. */
SEXP forest_scores(SEXP trees, SEXP z1, SEXP z2) {
    R_xlen_t subjects = XLENGTH(z1);
    int count = LENGTH(trees);
    const double *x[2] = {REAL(z1), REAL(z2)};
    SEXP result = PROTECT(allocVector(REALSXP, subjects));
    double *total = REAL(result);
    for (R_xlen_t i = 0; i < subjects; ++i) total[i] = 0.0;

    for (int t = 0; t < count; ++t) {
        SEXP tree = VECTOR_ELT(trees, t);
        SEXP matrix = VECTOR_ELT(tree, 0);
        const double *nodes = REAL(matrix);
        int nr = nrows(matrix);
        int nc = ncols(matrix);
        const double *score = REAL(VECTOR_ELT(tree, 1));
        for (R_xlen_t i = 0; i < subjects; ++i) {
            int k = 0;
            int depth = 0;
            while (nodes[k] != -1.0) {
                if (nc < 6 || ++depth > nr || !R_FINITE(nodes[k]))
                    error("Unsupported tree structure");
                int col = (int)nodes[k + 3 * nr] - 1;
                if (col < 0 || col > 1 || nodes[k + 4 * nr] != 1.0)
                    error("Unsupported predictor or split");
                int child = x[col][i] <= nodes[k + 5 * nr] ? 1 : 2;
                k = (int)nodes[k + child * nr] - 1;
                if (k < 0 || k >= nr) error("Invalid child node");
            }
            total[i] += score[k];
        }
    }
    for (R_xlen_t i = 0; i < subjects; ++i) total[i] /= count;
    UNPROTECT(1);
    return result;
}
