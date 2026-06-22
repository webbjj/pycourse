"""Tests for subscheme (unequal within-category) weight assignment.

By default, all assessments in a category share its total weight equally.
A *subscheme* overrides this by providing explicit per-assessment weights that
sum to the category's declared total.  Subschemes come in two flavours:

  ordered   (optimize=False) – the provided weights are assigned to assessments
                               in the order they were added to the course.
  optimized (optimize=True)  – the weights are sorted descending, and the
                               largest weight is assigned to the highest-graded
                               assessment, then the next largest to the second
                               highest, etc.  This always maximises the student's
                               category contribution.

Sections
--------
1. Exact arithmetic – ordered and optimized single-category
2. Optimization advantage – optimized beats worst-case ordering
3. Zero-weight slots – last assessment with weight=0 is irrelevant to grade
4. Two-category subscheme – both categories have subschemes simultaneously
5. Structural invariants – parametrised over many (nc, na, nz) combinations
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ===========================================================================
# 1. Exact arithmetic – ordered subscheme
# ===========================================================================

def test_ordered_subscheme_exact_weights_and_grade():
    """Ordered subscheme assigns weights in declaration order.

    1 category, 3 assessments, subweights=[50, 30, 20].
    Grades: [80, 70, 60].

    Weight assignment (ordered): 80→50, 70→30, 60→20.
    final = 80·50/100 + 70·30/100 + 60·20/100
          = 40 + 21 + 12 = 73
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [60.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        subschemes=[("A", [50.0, 30.0, 20.0], False)],
    )
    np.testing.assert_allclose(course.final_grades[0],  73.0, atol=TOL)
    # The weights array must reflect the declared subscheme order.
    np.testing.assert_allclose(course.weights[0], [50.0, 30.0, 20.0], atol=TOL)


def test_optimized_subscheme_assigns_highest_weight_to_highest_grade():
    """Optimized subscheme pairs the largest weight with the highest grade.

    Same subweights [50, 30, 20] but grades listed in ascending order [60,70,80].
    With optimize=True the optimizer must pair:
      weight 50 → grade 80 (index 2)
      weight 30 → grade 70 (index 1)
      weight 20 → grade 60 (index 0)
    final = 80·50/100 + 70·30/100 + 60·20/100 = 73  (same result as ordered)

    The key assertion is the *weight array* — it must be [20, 30, 50] reflecting
    the per-index assignment, not the declared order [50, 30, 20].
    """
    course, _ = build_course(
        grade_cols=[[60.0], [70.0], [80.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        subschemes=[("A", [50.0, 30.0, 20.0], True)],
    )
    np.testing.assert_allclose(course.final_grades[0],  73.0, atol=TOL)
    # Index 2 (grade=80) must carry the highest weight 50; index 0 gets 20.
    np.testing.assert_allclose(course.weights[0], [20.0, 30.0, 50.0], atol=TOL)


# ===========================================================================
# 2. Optimization advantage
# ===========================================================================

def test_optimized_subscheme_improves_grade_over_worst_ordering():
    """Optimized assignment always produces at least as high a grade as the worst ordering.

    Grades: [40, 70, 90].  Subweights: [60, 30, 10].

    Worst order (ordered, weights applied left-to-right):
      40·60 + 70·30 + 90·10 = 2400 + 2100 + 900 = 5400/100 = 54

    Best (optimized, highest weight to highest grade):
      90·60 + 70·30 + 40·10 = 5400 + 2100 + 400 = 7900/100 = 79

    The test checks both exact values and confirms the direction of improvement.
    """
    kw = dict(
        grade_cols=[[40.0], [70.0], [90.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
    )
    # Worst case: highest weight is mis-assigned to the lowest grade.
    worst, _ = build_course(**kw, subschemes=[("A", [60.0, 30.0, 10.0], False)])
    np.testing.assert_allclose(worst.final_grades[0], 54.0, atol=TOL)

    # Optimized: highest weight correctly assigned to the highest grade.
    best,  _ = build_course(**kw, subschemes=[("A", [60.0, 30.0, 10.0], True)])
    np.testing.assert_allclose(best.final_grades[0],  79.0, atol=TOL)

    # The direction must be strictly upward (79 > 54).
    assert best.final_grades[0] > worst.final_grades[0]


# ===========================================================================
# 3. Zero-weight slots
# ===========================================================================

def test_subscheme_zero_weight_slots_excluded_from_grade():
    """A zero-weight slot in a subscheme contributes exactly 0 to the grade.

    Subweights [50, 50, 0]: the last assessment is intentionally excluded.
    Grades: [80, 70, 60].

    final = 80·50/100 + 70·50/100 + 60·0/100 = 40 + 35 + 0 = 75

    This allows instructors to define subschemes where some assessments in
    the category carry no weight (equivalent to always dropping them).
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [60.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        subschemes=[("A", [50.0, 50.0, 0.0], False)],
    )
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)
    # The zero-weight slot must be stored as exactly 0 in the weights matrix.
    np.testing.assert_allclose(course.weights[0, 2],    0.0, atol=TOL)


# ===========================================================================
# 4. Two-category subscheme
# ===========================================================================

def test_two_category_subscheme_exact():
    """Both categories have explicit subweights applied simultaneously.

    Layout
    ------
    Cat A weight=60, subweights=[30, 20, 10].  Grades: A=[90, 80, 70].
    Cat B weight=40, subweights=[25, 15].       Grades: B=[60, 50].

    Calculation
    -----------
    final = (90·30 + 80·20 + 70·10) / 100
          + (60·25 + 50·15) / 100
          = (2700 + 1600 + 700) / 100 + (1500 + 750) / 100
          = 50 + 22.5 = 72.5

    Note: 30+20+10 = 60 and 25+15 = 40, matching the declared category weights.
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [70.0], [60.0], [50.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        subschemes=[
            ("A", [30.0, 20.0, 10.0], False),
            ("B", [25.0, 15.0],       False),
        ],
    )
    np.testing.assert_allclose(course.final_grades[0], 72.5, atol=TOL)


# ===========================================================================
# 5. Structural invariants over many (nc, na, nz) combinations
# ===========================================================================

@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_subscheme_ordered_structural_invariants(nc, na, nz):
    """Ordered subscheme: final_grades == GRADES and grade fracs are consistent.

    Construction
    ------------
    Each category i has na assessments.  The subweights give the first (na-nz)
    assessments an equal share of raw_w[i], and the last nz assessments weight 0.
    Those last nz assessments also carry grade 0 in grade_cols.

    Because all non-zero-weight assessments have identical per-student grades
    (GRADES), the weighted average must return GRADES regardless of the
    specific weight split.

    Invariants
    ----------
    - final_grades == GRADES
    - sum(final_grade_fracs[i]) == final_grades[i]
    """
    rng = np.random.default_rng(nc * 100 + na * 10 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    # Build subweights: last nz slots get weight 0; remaining split evenly.
    subs = []
    for i in range(nc):
        sw = np.zeros(na)
        sw[:na - nz] = raw_w[i] / (na - nz)   # equal split for active slots
        subs.append((cat_names[i], sw, False))

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            # Assessments with zero weight also have grade 0 (consistent exclusion).
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, _ = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        subschemes=subs,
    )

    # Weighted average of equal per-student values must reproduce those values.
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)
    # Each assessment's contribution to the final grade must sum to the final grade.
    np.testing.assert_allclose(
        np.sum(course.final_grade_fracs, axis=1), course.final_grades, atol=TOL,
    )


@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_subscheme_optimized_structural_invariants(nc, na, nz):
    """Optimized subscheme: same structural invariants as the ordered test.

    The subweights are flipped (np.flip) relative to the ordered test, so in
    the ordered case the largest weight would go to the lowest grade.  With
    optimize=True the assignment is corrected, and final_grades must still
    equal GRADES.

    This verifies that the optimizer does not corrupt the arithmetic even when
    the input weight order is deliberately adversarial.
    """
    rng = np.random.default_rng(nc * 200 + na * 20 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    subs = []
    for i in range(nc):
        sw = np.zeros(na)
        sw[:na - nz] = raw_w[i] / (na - nz)
        # np.flip reverses the weight array so the optimizer gets an adversarial order.
        subs.append((cat_names[i], np.flip(sw), True))

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, _ = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        subschemes=subs,
    )

    # After optimization, the weighted average of equal values must equal GRADES.
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)
