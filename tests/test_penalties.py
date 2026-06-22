"""Tests for all penalty types and combinations.

Penalties are per-student grade reductions or overrides applied after the
standard weighted calculation.  They are added via ``course.add_penalty(...)``
before ``calc_grades``.

Two penalty scopes exist:

  Assessment-level  – targets a specific (category, num) assessment.
    reduction=r  adds r to the student's raw grade for that assessment.
                 Negative r means a deduction (e.g. late-submission penalty).
    grade=g      replaces the assessment grade with g entirely (override).

  Final-level  – targets the student's overall final grade after weighting.
    The category argument must be one of 'Final', 'Total', or 'Overall'
    (all three are recognised as synonyms).
    reduction=r  adds r to the final grade.
    grade=g      overrides the final grade to g (grade=g sets final to
                 the specified value, implemented as reduction = g - base).

Assessment-level penalties are applied first; then the weighted average is
computed; then final-level penalties are applied to the result.

Sections
--------
1. Assessment-level penalties – reduction and grade override, exact arithmetic
2. Final / Total / Overall penalties – all three keywords, reduction and override
3. Assessment + final penalty combined
4. Isolation – penalty only affects the targeted student
5. Direct function tests – penalty_calc and final_penalty_calc
6. Input validation – conflicting arguments
7. Penalty + accommodation interaction
8. Structural invariants – reduction shifts every student by a predictable amount
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ---------------------------------------------------------------------------
# Helper: build a single-student course, add a penalty, recalculate.
# ---------------------------------------------------------------------------

def _course_with_penalty(grade_cols, categories, cat_weights,
                         penalty_kwargs, scheme_kwargs=None):
    """Build course, add identical penalty to every student, recalc, return course.

    Parameters
    ----------
    grade_cols      : list of per-assessment grade arrays.
    categories      : parallel list of category names.
    cat_weights     : ordered {cat: weight} dict.
    penalty_kwargs  : keyword args forwarded to course.add_penalty (no 'firstname').
    scheme_kwargs   : extra kwargs forwarded to GradingScheme (optional).
    """
    n = len(grade_cols[0])
    cat_names = list(cat_weights.keys())
    weights   = list(cat_weights.values())
    kw = scheme_kwargs or {}

    scheme = pyc.GradingScheme(cat_names, weights=weights, **kw)
    course = pyc.Course("TEST")
    course.add_students(*make_students(n))

    cat_count = {c: 0 for c in cat_names}
    for grades, cat in zip(grade_cols, categories):
        cat_count[cat] += 1
        course.add_assessment(cat, cat_count[cat], list(grades))

    # Apply the same penalty to every student (convenient for single-student tests).
    for i in range(n):
        course.add_penalty(firstname=f"F{i}", **penalty_kwargs)

    course.calc_grades(scheme)
    return course


# ===========================================================================
# 1. Assessment-level penalties
# ===========================================================================

def test_reduction_penalty_exact():
    """A negative reduction shifts the targeted assessment's grade down.

    Grades=[80, 70], weights=[50, 50].
    Penalty: reduction=-10 on (A, 1) → effective grade becomes 80-10=70.
    final = (70·50 + 70·50) / 100 = 70
    """
    course = _course_with_penalty(
        grade_cols=[[80.0], [70.0]],
        categories=["A", "A"],
        cat_weights={"A": 100.0},
        penalty_kwargs={"category": "A", "num": 1, "reduction": -10},
    )
    np.testing.assert_allclose(course.final_grades[0], 70.0, atol=TOL)


def test_grade_override_penalty_exact():
    """A grade override replaces the targeted assessment's score entirely.

    Grades=[80, 70], weights=[50, 50].
    Penalty: grade=0 on (A, 1) → assessment 1 becomes 0 regardless of raw score.
    final = (0·50 + 70·50) / 100 = 35
    """
    course = _course_with_penalty(
        grade_cols=[[80.0], [70.0]],
        categories=["A", "A"],
        cat_weights={"A": 100.0},
        penalty_kwargs={"category": "A", "num": 1, "grade": 0},
    )
    np.testing.assert_allclose(course.final_grades[0], 35.0, atol=TOL)


def test_reduction_in_multi_category_exact():
    """A penalty in cat B must only affect cat B assessments; cat A is unchanged.

    Layout
    ------
    Cat A (w=60, 2 assess) weights=[30, 30].  Grades: A=[90, 80].
    Cat B (w=40, 2 assess) weights=[20, 20].  Grades: B=[70, 60].

    No-penalty baseline: (90·30 + 80·30 + 70·20 + 60·20) / 100
                        = (2700 + 2400 + 1400 + 1200) / 100 = 77

    After penalty reduction=-20 on (B, 1):
      B grade 1 → 70 - 20 = 50.
    new final = (90·30 + 80·30 + 50·20 + 60·20) / 100
              = (2700 + 2400 + 1000 + 1200) / 100 = 73
    """
    course = _course_with_penalty(
        grade_cols=[[90.0], [80.0], [70.0], [60.0]],
        categories=["A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        penalty_kwargs={"category": "B", "num": 1, "reduction": -20},
    )
    np.testing.assert_allclose(course.final_grades[0], 73.0, atol=TOL)


def test_multiple_reductions_on_same_student_exact():
    """Multiple penalties on the same student are each applied independently.

    3 assessments, grades=[90, 80, 70], equal weights=100/3.
    Penalty 1: reduction=-10 on (A, 1) → 90 → 80
    Penalty 2: reduction=-20 on (A, 2) → 80 → 60

    Effective grades: [80, 60, 70].
    final = (80 + 60 + 70) / 3 = 70
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [90.0])
    course.add_assessment("A", 2, [80.0])
    course.add_assessment("A", 3, [70.0])
    course.add_penalty(firstname="F0", category="A", num=1, reduction=-10)
    course.add_penalty(firstname="F0", category="A", num=2, reduction=-20)
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades[0], 70.0, atol=TOL)


# ===========================================================================
# 2. Final / Total / Overall penalties
# ===========================================================================

@pytest.mark.parametrize("keyword", ["Final", "Total", "Overall"])
def test_final_penalty_reduction_all_keywords(keyword):
    """The category string 'Final', 'Total', and 'Overall' all apply a final penalty.

    Grades=[80, 70], weights=[50, 50].  Base final grade = 75.
    Penalty: category=keyword, reduction=-5 → final grade = 75 + (-5) = 70.

    This parametrised test confirms that all three synonyms trigger the
    final-penalty code path (rather than being silently ignored).
    """
    course = _course_with_penalty(
        grade_cols=[[80.0], [70.0]],
        categories=["A", "A"],
        cat_weights={"A": 100.0},
        penalty_kwargs={"category": keyword, "reduction": -5},
    )
    np.testing.assert_allclose(course.final_grades[0], 70.0, atol=TOL)


def test_final_penalty_grade_override():
    """A 'Final' penalty with grade=g overrides the student's final grade to g.

    Base grade = 75.  Penalty: category='Final', grade=60.
    The penalty is implemented as reduction = 60 - 75 = -15 → final = 60.
    """
    course = _course_with_penalty(
        grade_cols=[[80.0], [70.0]],
        categories=["A", "A"],
        cat_weights={"A": 100.0},
        penalty_kwargs={"category": "Final", "grade": 60},
    )
    np.testing.assert_allclose(course.final_grades[0], 60.0, atol=TOL)


# ===========================================================================
# 3. Assessment + final penalty combined
# ===========================================================================

def test_assessment_penalty_plus_final_penalty_combined():
    """Assessment-level and final-level penalties are both applied in sequence.

    Grades=[90, 80], weights=[50, 50].  Base final grade = 85.

    Step 1 (assessment penalty): reduction=-10 on (A, 1) → effective [80, 80].
           New subtotal = (80·50 + 80·50) / 100 = 80.
    Step 2 (final penalty):      reduction=-5  on 'Final'.
           Final grade = 80 - 5 = 75.
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [90.0])
    course.add_assessment("A", 2, [80.0])
    course.add_penalty(firstname="F0", category="A",     num=1, reduction=-10)
    course.add_penalty(firstname="F0", category="Final",        reduction=-5)
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)


# ===========================================================================
# 4. Isolation
# ===========================================================================

def test_penalty_does_not_affect_other_students():
    """A penalty added for student 1 must leave students 0 and 2 untouched.

    3 students, same grades: A=[80, 70].  Base final = 75 for all.
    Penalty on F1: reduction=-30 on (A, 1) → F1 effective [50, 70] → 60.
    F0 and F2 must remain at 75.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1","F2"], ["L0","L1","L2"],
                        ["0","1","2"], ["a@t.com","b@t.com","c@t.com"])
    course.add_assessment("A", 1, [80.0, 80.0, 80.0])
    course.add_assessment("A", 2, [70.0, 70.0, 70.0])
    # Only F1 gets the penalty.
    course.add_penalty(firstname="F1", category="A", num=1, reduction=-30)
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    course.calc_grades(scheme)

    # Untouched students keep their original grades.
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades[2], 75.0, atol=TOL)
    # Penalised student: (50·50 + 70·50) / 100 = 60.
    np.testing.assert_allclose(course.final_grades[1], 60.0, atol=TOL)


# ===========================================================================
# 5. Direct function tests
# ===========================================================================

def test_penalty_calc_returns_correct_per_assessment_array():
    """penalty_calc must return 0 for all assessments except the penalised one.

    With 3 assessments and a penalty on (A, 2), the returned array should be
    [0.0, -15.0, 0.0] — a shift of -15 on assessment 2 and 0 everywhere else.
    """
    from pycourse.penalties import penalty_calc

    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    course.add_assessment("A", 2, [70.0])
    course.add_assessment("B", 1, [60.0])
    scheme = pyc.GradingScheme(["A","B"], weights=[60.0, 40.0])
    course.calc_grades(scheme)

    pen = course.penalties[0]
    pen.add_penalty("A", num=2, reduction=-15)

    p = penalty_calc(course, course.grades[0], pen)
    # Only the second assessment (index 1, num=2) must be non-zero.
    np.testing.assert_allclose(p, [0.0, -15.0, 0.0], atol=TOL)


@pytest.mark.parametrize("keyword", ["Total", "Final", "Overall"])
def test_final_penalty_calc_recognises_all_keywords(keyword):
    """final_penalty_calc must return the reduction for each recognised keyword.

    The function is called directly (rather than through calc_grades) to verify
    that all three synonym strings are handled identically at the function level.
    """
    from pycourse.penalties import final_penalty_calc

    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    course.calc_grades(scheme)

    pen = course.penalties[0]
    pen.add_penalty(keyword, reduction=-10)
    fp = final_penalty_calc(course, 80.0, pen)
    # The function must return -10 regardless of which synonym was used.
    np.testing.assert_allclose(fp, -10.0, atol=TOL)


# ===========================================================================
# 6. Input validation
# ===========================================================================

def test_add_penalty_rejects_both_reduction_and_grade():
    """Providing both reduction and grade simultaneously must be rejected.

    The Penalty.add_penalty method must return -1 (error sentinel) and not
    add anything when both mutually exclusive arguments are supplied.
    """
    from pycourse.penalties import Penalty
    p = Penalty("F", "L", "0", "s@t.com")
    result = p.add_penalty("A", num=1, reduction=-5, grade=60)
    # Error sentinel must be returned.
    assert result == -1
    # The penalty object must remain empty — nothing was stored.
    assert len(p.categories) == 0


# ===========================================================================
# 7. Penalty + accommodation interaction
# ===========================================================================

def test_penalty_with_accommodation_combined():
    """Assessment-level penalty applies to the raw grade before the accommodation.

    Layout
    ------
    1 category, 3 assessments, grades=[90, 80, 0].
    Accommodation: 1 miss (zero excused) → keepers=[T, T, F].
    After miss, [90, 80] remain with weights [50, 50] (external).
    Penalty: reduction=-10 on (A, 1) → grade for A-1 becomes 90-10=80.

    Effective: [(90-10)·50 + 80·50] / 100 = [80·50 + 80·50] / 100 = 80
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [90.0])
    course.add_assessment("A", 2, [80.0])
    course.add_assessment("A", 3, [0.0])
    course.add_accommodation(firstname="F0", category="A", nmisses=1)
    course.add_penalty(firstname="F0",       category="A", num=1, reduction=-10)
    scheme = pyc.GradingScheme(["A"], weights=[100.0], nmisses=0,
                                reweighting="external")
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades[0], 80.0, atol=TOL)


# ===========================================================================
# 8. Structural invariants with reductions
# ===========================================================================

@pytest.mark.parametrize("nc,na", [
    (1, 2), (1, 3), (2, 2), (2, 3), (3, 4), (4, 5),
])
def test_reduction_penalty_structural_invariants(nc, na):
    """A reduction on one assessment shifts every student's final grade by a
    predictable, analytically-computable amount.

    Setup
    -----
    All assessments carry GRADES (same grades per student, different per row).
    After grading without penalty, every student's grade is their GRADES value.
    Then we add a reduction=-10 on (cat_0, assess_1) to every student.

    Expected shift
    --------------
    The shift in the final grade equals:
      reduction · weight_of_first_assessment / 100
    Because the weight is the same for all students (equal-weight course,
    no drops/misses), the shift is uniform across the roster.
    """
    reduction = -10.0
    rng = np.random.default_rng(nc * 100 + na)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = [GRADES for _ in range(nc * na)]
    categories  = [cat_names[i] for i in range(nc) for _ in range(na)]

    course, scheme = build_course(
        grade_cols, categories, dict(zip(cat_names, raw_w)),
    )
    # Record the unpenalised grades and the weight of the first assessment.
    baseline_grades = course.final_grades.copy()
    w0 = course.weights[0, 0]   # all rows share the same weight (no per-student variation)

    # Add the same penalty to every student.
    for i in range(N):
        course.add_penalty(firstname=f"F{i}", category=cat_names[0],
                           num=1, reduction=reduction)
    course.calc_grades(scheme)

    # Each student's final grade must drop by exactly reduction · w0 / 100.
    expected_shift = reduction * w0 / 100.0
    np.testing.assert_allclose(
        course.final_grades, baseline_grades + expected_shift, atol=TOL,
    )
