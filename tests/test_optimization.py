"""Tests for multi-scheme grade optimization.

When an instructor offers several grading schemes (e.g., "the scheme that
emphasises Labs" vs "the scheme that emphasises Assignments"), each student
should receive the scheme that maximises their individual grade.

Two optimisation entry-points are provided:

  optimize_grades(schemes)     – applies the best scheme to every student.
  optimize_grade(schemes, arg) – applies the best scheme to one student only
                                 (identified by firstname, lastname, or index),
                                 leaving all other students' grades unchanged.

After optimisation, ``course.nscheme`` records the 1-based index of the
winning scheme for each student.

Sections
--------
1. Exact arithmetic – two-scheme and three-scheme scenarios
2. optimize_grade (single student) – correct grade, leaves others unchanged
3. Never worse – optimized result >= every individual scheme for every student
4. Accommodations – optimize_grades honours per-student accommodations
5. Structural invariants – parametrised over many (nc, na, nz) combinations
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ===========================================================================
# 1. Exact arithmetic
# ===========================================================================

def test_two_schemes_picks_better_per_student():
    """optimize_grades must select the scheme that maximises each student's grade.

    Scheme 1: A=80%, B=20%
    Scheme 2: A=20%, B=80%

    Student 0: A=90, B=50
      s1 = 90·0.8 + 50·0.2 = 72 + 10 = 82
      s2 = 90·0.2 + 50·0.8 = 18 + 40 = 58  → scheme 1 wins

    Student 1: A=50, B=90
      s1 = 50·0.8 + 90·0.2 = 40 + 18 = 58
      s2 = 50·0.2 + 90·0.8 = 10 + 72 = 82  → scheme 2 wins

    Both students end up with 82.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1"], ["L0","L1"], ["0","1"],
                        ["a@t.com","b@t.com"])
    course.add_assessment("A", 1, [90.0, 50.0])
    course.add_assessment("B", 1, [50.0, 90.0])

    s1 = pyc.GradingScheme(["A","B"], weights=[80.0, 20.0])
    s2 = pyc.GradingScheme(["A","B"], weights=[20.0, 80.0])
    course.optimize_grades([s1, s2])

    # Both students benefit from their respective best scheme.
    np.testing.assert_allclose(course.final_grades[0], 82.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades[1], 82.0, atol=TOL)
    # nscheme records the 1-based index of the winning scheme.
    assert course.nscheme[0] == 1
    assert course.nscheme[1] == 2


def test_three_schemes_each_student_benefits_from_different_scheme():
    """With three schemes each emphasising a different category, every student
    should be assigned the scheme that highlights their strongest area.

    Scheme 1: A=80%, B=10%, C=10%
    Scheme 2: A=10%, B=80%, C=10%
    Scheme 3: A=10%, B=10%, C=80%

    Student 0 (strong A=90):  s1 = 90·0.8+50·0.1+50·0.1 = 72+5+5 = 82  → s1
    Student 1 (strong B=90):  s2 = 50·0.1+90·0.8+50·0.1 = 5+72+5 = 82  → s2
    Student 2 (strong C=90):  s3 = 50·0.1+50·0.1+90·0.8 = 5+5+72 = 82  → s3
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1","F2"], ["L0","L1","L2"],
                        ["0","1","2"], ["a@t.com","b@t.com","c@t.com"])
    course.add_assessment("A", 1, [90.0, 50.0, 50.0])
    course.add_assessment("B", 1, [50.0, 90.0, 50.0])
    course.add_assessment("C", 1, [50.0, 50.0, 90.0])

    s1 = pyc.GradingScheme(["A","B","C"], weights=[80.0, 10.0, 10.0])
    s2 = pyc.GradingScheme(["A","B","C"], weights=[10.0, 80.0, 10.0])
    s3 = pyc.GradingScheme(["A","B","C"], weights=[10.0, 10.0, 80.0])
    course.optimize_grades([s1, s2, s3])

    # All three students end up at 82 under their respective best schemes.
    np.testing.assert_allclose(course.final_grades, [82.0, 82.0, 82.0], atol=TOL)
    assert course.nscheme[0] == 1
    assert course.nscheme[1] == 2
    assert course.nscheme[2] == 3


# ===========================================================================
# 2. optimize_grade (single student)
# ===========================================================================

def test_optimize_grade_single_student_is_correct():
    """optimize_grade must choose the best scheme for the targeted student.

    Two students.  Student 1 gets optimized; student 0 keeps the scheme that
    was active before the call.

    Student 1: A=90, B=70.
      s1 = 90·0.8 + 70·0.2 = 72 + 14 = 86  → s1 wins
      s2 = 90·0.2 + 70·0.8 = 18 + 56 = 74
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1"], ["L0","L1"], ["0","1"],
                        ["a@t.com","b@t.com"])
    course.add_assessment("A", 1, [70.0, 90.0])
    course.add_assessment("B", 1, [90.0, 70.0])

    s1 = pyc.GradingScheme(["A","B"], weights=[80.0, 20.0])
    s2 = pyc.GradingScheme(["A","B"], weights=[20.0, 80.0])

    # Prime the course with scheme s1 so student 0 has a valid grade.
    course.calc_grades(s1)
    grade_s0_before = course.final_grades[0]

    # Optimise only student 1 (identified by roster index 1).
    course.optimize_grade([s1, s2], arg=1)

    # Student 0's grade must not change — only student 1 was touched.
    np.testing.assert_allclose(course.final_grades[0], grade_s0_before, atol=TOL)
    # Student 1: s1 gives 86, s2 gives 74 → s1 wins → 86.
    np.testing.assert_allclose(course.final_grades[1], 86.0, atol=TOL)
    assert course.nscheme[1] == 1


def test_optimize_grade_does_not_change_other_students():
    """Calling optimize_grade for student 1 must leave student 0 untouched.

    Regression guard: the single-student optimisation must not inadvertently
    trigger a full recalculation or modify any other student's stored result.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1"], ["L0","L1"], ["0","1"],
                        ["a@t.com","b@t.com"])
    course.add_assessment("A", 1, [80.0, 60.0])
    course.add_assessment("B", 1, [60.0, 80.0])

    s1 = pyc.GradingScheme(["A","B"], weights=[70.0, 30.0])
    s2 = pyc.GradingScheme(["A","B"], weights=[30.0, 70.0])

    course.calc_grades(s1)
    original_s0 = course.final_grades[0]   # baseline for student 0

    course.optimize_grade([s1, s2], arg=1)
    # Student 0 must still carry its pre-optimisation grade.
    np.testing.assert_allclose(course.final_grades[0], original_s0, atol=TOL)


# ===========================================================================
# 3. Never worse than any individual scheme
# ===========================================================================

def test_optimize_grades_never_worse_than_each_scheme():
    """For every student, optimize_grades must produce final_grade >= max(s1, s2).

    This is the fundamental correctness criterion for grade optimisation:
    a student should never end up worse off than they would under any single
    scheme.  It is equivalent to confirming that the optimiser correctly
    selects argmax over the scheme list.
    """
    rng = np.random.default_rng(42)
    n = 8
    course = pyc.Course("TEST")
    course.add_students(*make_students(n))
    course.add_assessment("A", 1, rng.uniform(40, 100, n))
    course.add_assessment("A", 2, rng.uniform(40, 100, n))
    course.add_assessment("B", 1, rng.uniform(40, 100, n))

    s1 = pyc.GradingScheme(["A","B"], weights=[70.0, 30.0])
    s2 = pyc.GradingScheme(["A","B"], weights=[30.0, 70.0])

    # Capture grades under each scheme individually.
    course.calc_grades(s1);  g1 = course.final_grades.copy()
    course.calc_grades(s2);  g2 = course.final_grades.copy()

    # Optimize; result must equal element-wise maximum.
    course.optimize_grades([s1, s2])
    np.testing.assert_allclose(course.final_grades, np.maximum(g1, g2), atol=TOL)


# ===========================================================================
# 4. Accommodations
# ===========================================================================

def test_optimize_grades_with_accommodations():
    """optimize_grades must honour each student's accommodations when evaluating
    which scheme is best.

    This is primarily a 'no crash' test: when a student has an accommodation
    that changes the effective grade under one scheme, the optimiser must still
    produce a valid (non-NaN) result for that student.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1"], ["L0","L1"], ["0","1"],
                        ["a@t.com","b@t.com"])
    course.add_assessment("A", 1, [80.0, 70.0])
    course.add_assessment("A", 2, [0.0,  90.0])  # student 0 missed assessment 2

    # Only student 0 gets a miss accommodation.
    course.add_accommodation(firstname="F0", category="A", nmisses=1)

    s1 = pyc.GradingScheme(["A"], weights=[100.0], nmisses=0)
    s2 = pyc.GradingScheme(["A"], weights=[100.0], nmisses=0)

    course.optimize_grades([s1, s2])

    # Both students must have a valid finite grade after optimisation.
    assert not np.isnan(course.final_grades[0])
    assert not np.isnan(course.final_grades[1])


# ===========================================================================
# 5. Structural invariants
# ===========================================================================

@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1),
])
def test_optimize_structural_invariants(nc, na, nz):
    """optimize_grades with two schemes must produce result >= both schemes for all students.

    Construction
    ------------
    Scheme (main): random category weights, nmisses=nz.
    Alt scheme: same as main but the last category's weight is redistributed
    to the others (or unchanged if nc==1).  This alternative scheme may be
    better for students who are weak in the last category.

    The last nz assessments in each category have grade 0 (to exercise the
    miss machinery) and GRADES is used for the other assessments.

    Invariant
    ---------
    optimize_grades(main, alt) must equal np.maximum(grades_main, grades_alt)
    for every student, confirming the argmax selection is exact.
    """
    rng = np.random.default_rng(nc * 100 + na * 10 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            # Last nz assessments in each category are zeros (miss candidates).
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, scheme = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        nmisses=nz,
    )

    # Build an alternative scheme that zeroes the last category's weight
    # and redistributes it proportionally to the remaining categories.
    alt_w = raw_w.copy()
    if nc > 1:
        alt_w[-1] = 0.0
        if np.sum(alt_w) > 0:
            alt_w = alt_w * 100.0 / np.sum(alt_w)  # renormalize to 100
        else:
            alt_w = raw_w.copy()  # fallback: all-zero alt_w is degenerate
    alt_scheme = pyc.GradingScheme(cat_names, weights=list(alt_w), nmisses=nz)

    # Capture grades under each scheme individually.
    course.calc_grades(scheme);     g1 = course.final_grades.copy()
    course.calc_grades(alt_scheme); g2 = course.final_grades.copy()
    course.optimize_grades([scheme, alt_scheme])

    # Optimised result must equal the element-wise maximum.
    expected = np.maximum(g1, g2)
    np.testing.assert_allclose(course.final_grades, expected, atol=TOL)
