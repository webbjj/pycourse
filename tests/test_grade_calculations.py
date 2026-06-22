"""Core grade-calculation tests.

Grade calculation works in three layers:
  1. Each assessment gets a weight (either cat_weight / n_assessments_in_cat,
     or a subscheme weight).
  2. final_grade = sum(weight_i * grade_i) / 100
  3. Category grade = sum(weight_i * grade_i for i in cat) / catweight * 100

These tests verify the arithmetic at all three layers using hand-computed
expected values, and check structural invariants (weight sums, fraction
consistency) over a grid of (n_categories × n_assessments) combinations.

Sections
--------
1. Exact arithmetic – single and multi-category scenarios
2. Consistency checks – fracs sum to final_grade, catweights stored correctly
3. Structural invariants – parametrised over many number of categories and assessments (nc, na) combinations
4. Student roster management – add_student/s, _student_search, '-' grades
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ===========================================================================
# 1. Exact arithmetic
# ===========================================================================

def test_single_assessment_single_category():
    """1 category, 1 assessment: weight must be 100 and final grade == raw grade.

    With only one assessment in the course the weight is trivially 100%.
    This is the simplest possible sanity check.
    """
    course, _ = build_course(
        grade_cols=[[40.0, 70.0, 100.0]],
        categories=["A"],
        cat_weights={"A": 100.0},
    )
    # Final grade must equal the raw grade (weight = 100, nothing else to average).
    np.testing.assert_allclose(course.final_grades, [40.0, 70.0, 100.0], atol=TOL)
    # The single assessment must carry the full 100% weight for every student.
    np.testing.assert_allclose(course.weights[:, 0], [100.0, 100.0, 100.0], atol=TOL)
    # Category grade equals the final grade when there is only one category.
    np.testing.assert_allclose(course.final_cat_grades[:, 0],
                                [40.0, 70.0, 100.0], atol=TOL)


def test_two_assessments_equal_weights_exact():
    """1 category, 2 equal-weight assessments → each gets weight = 50.

    Arithmetic:
      Student 0: grades [60, 80] → final = (60·50 + 80·50) / 100 = 70
      Student 1: grades [90, 70] → final = (90·50 + 70·50) / 100 = 80
    """
    course, _ = build_course(
        grade_cols=[[60.0, 90.0], [80.0, 70.0]],
        categories=["A", "A"],
        cat_weights={"A": 100.0},
    )
    np.testing.assert_allclose(course.final_grades, [70.0, 80.0], atol=TOL)
    # Both assessments must have weight 50 for every student (no drops/misses).
    np.testing.assert_allclose(
        course.weights, [[50.0, 50.0], [50.0, 50.0]], atol=TOL,
    )


def test_two_categories_unequal_weights_exact():
    """2 categories with unequal weights; verifies category grades and fracs.

    Layout
    ------
    Cat X weight=60 (2 assessments → each 30)
    Cat Y weight=40 (2 assessments → each 20)

    Student 0 grades: X=[80,70], Y=[90,60]
      final        = (80·30 + 70·30 + 90·20 + 60·20) / 100
                   = (2400 + 2100 + 1800 + 1200) / 100 = 75
      cat_X_frac   = (2400 + 2100) / 100 = 45
      cat_X_grade  = 45 / 0.60           = 75
      cat_Y_frac   = (1800 + 1200) / 100 = 30
      cat_Y_grade  = 30 / 0.40           = 75

    Student 1 grades: X=[60,50], Y=[40,30]
      final        = (60·30 + 50·30 + 40·20 + 30·20) / 100
                   = (1800 + 1500 + 800 + 600) / 100 = 47
      cat_X_grade  = (1800 + 1500) / 60 = 55
      cat_Y_grade  = (800 + 600)   / 40 = 35
    """
    course, _ = build_course(
        grade_cols=[[80.0, 60.0], [70.0, 50.0], [90.0, 40.0], [60.0, 30.0]],
        categories=["X", "X", "Y", "Y"],
        cat_weights={"X": 60.0, "Y": 40.0},
    )
    np.testing.assert_allclose(course.final_grades,           [75.0, 47.0], atol=TOL)
    # Category grades (the percentage score within each category).
    np.testing.assert_allclose(course.final_cat_grades[:, 0], [75.0, 55.0], atol=TOL)
    np.testing.assert_allclose(course.final_cat_grades[:, 1], [75.0, 35.0], atol=TOL)
    # Category weights must match the declared scheme weights (no exclusions here).
    np.testing.assert_allclose(course.catweights[:, 0], [60.0, 60.0], atol=TOL)
    np.testing.assert_allclose(course.catweights[:, 1], [40.0, 40.0], atol=TOL)


def test_three_categories_one_assessment_each_exact():
    """3 categories, 1 assessment each: verifies non-equal per-category grades.

    Weights: A=50, B=30, C=20.  Single student grades: A=80, B=70, C=60.
    final = 80·50/100 + 70·30/100 + 60·20/100
          = 40 + 21 + 12 = 73
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [60.0]],
        categories=["A", "B", "C"],
        cat_weights={"A": 50.0, "B": 30.0, "C": 20.0},
    )
    np.testing.assert_allclose(course.final_grades, [73.0], atol=TOL)
    # Each category grade is simply the raw assessment score (one assessment each).
    np.testing.assert_allclose(course.final_cat_grades[0], [80.0, 70.0, 60.0], atol=TOL)


# ===========================================================================
# 2. Consistency checks
# ===========================================================================

def test_final_grade_fracs_sum_to_final_grade():
    """sum(final_grade_fracs[i]) must equal final_grades[i] for every student.

    final_grade_fracs stores each assessment's contribution to the final grade
    (weight_i * grade_i / 100).  Their sum must exactly reproduce final_grades.
    """
    course, _ = build_course(
        grade_cols=[[85.0, 55.0], [75.0, 45.0], [65.0, 90.0], [95.0, 35.0]],
        categories=["P", "P", "Q", "Q"],
        cat_weights={"P": 70.0, "Q": 30.0},
    )
    np.testing.assert_allclose(
        np.sum(course.final_grade_fracs, axis=1),
        course.final_grades, atol=TOL,
    )


def test_cat_fracs_sum_to_final_grade():
    """sum(final_cat_fracs[i]) must equal final_grades[i] for every student.

    final_cat_fracs stores each category's weighted contribution to the final
    grade.  Their sum must equal the final grade (same invariant as above but
    aggregated at the category level rather than the assessment level).
    """
    course, _ = build_course(
        grade_cols=[[90.0, 55.0], [70.0, 80.0], [50.0, 65.0]],
        categories=["A", "B", "C"],
        cat_weights={"A": 40.0, "B": 35.0, "C": 25.0},
    )
    np.testing.assert_allclose(
        np.sum(course.final_cat_fracs, axis=1),
        course.final_grades, atol=TOL,
    )


def test_catweights_match_scheme_when_no_exclusions():
    """When no drops, misses, or optionals are in play, catweights must equal
    the declared scheme weights for every student."""
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [60.0]],
        categories=["A", "B", "C"],
        cat_weights={"A": 50.0, "B": 30.0, "C": 20.0},
    )
    for i in range(len(course.firstnames)):
        # Row i of catweights must match the scheme's declared values.
        np.testing.assert_allclose(course.catweights[i], [50.0, 30.0, 20.0], atol=TOL)


def test_catweights0_always_reflect_scheme_declaration():
    """catweights0 records the *declared* category weights regardless of drops.

    Even after one assessment is dropped from cat A, catweights0[:, 0] must
    still equal 60 (the scheme's declared weight for A).  The actual catweights
    may differ (especially under external reweighting), but catweights0 is the
    pre-calculation reference.
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0],   # drop 1 from A, 0 from B
    )
    # catweights0 must always match the declared scheme weights.
    np.testing.assert_allclose(course.catweights0[:, 0], 60.0, atol=TOL)
    np.testing.assert_allclose(course.catweights0[:, 1], 40.0, atol=TOL)


def test_recalculate_with_different_scheme_replaces_results():
    """Calling calc_grades a second time must completely overwrite the previous results.

    Arithmetic:
      Scheme 1 (A=90%, B=10%): 80·0.9 + 60·0.1 = 78
      Scheme 2 (A=10%, B=90%): 80·0.1 + 60·0.9 = 62
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    course.add_assessment("B", 1, [60.0])

    s1 = pyc.GradingScheme(["A", "B"], weights=[90.0, 10.0])
    s2 = pyc.GradingScheme(["A", "B"], weights=[10.0, 90.0])

    course.calc_grades(s1)
    np.testing.assert_allclose(course.final_grades[0], 78.0, atol=TOL)  # first calc

    course.calc_grades(s2)
    np.testing.assert_allclose(course.final_grades[0], 62.0, atol=TOL)  # second calc replaces


# ===========================================================================
# 3. Structural invariants over many (nc, na) combinations
# ===========================================================================

# Each tuple is (n_categories, n_assessments_per_category).
# The combinations span small to medium course sizes.
@pytest.mark.parametrize("nc,na", [
    (1, 2), (1, 3), (1, 4), (1, 5),   # single-category courses
    (2, 2), (2, 3), (2, 4), (2, 5),   # two-category courses
    (3, 2), (3, 3), (3, 4),            # three-category courses
    (4, 2), (4, 3),                    # four-category courses
])
def test_equal_weights_structural_invariants(nc, na):
    """For any (nc, na), structural invariants must hold.

    When every assessment in the course has the same grade per student (GRADES),
    the weighted average must return those same grades regardless of how the
    weights are distributed across categories.

    Invariants checked
    ------------------
    1. final_grades[i] == GRADES[i]  (weighted average of identical values)
    2. sum(final_grade_fracs[i]) == final_grades[i]  (fracs consistency)
    3. sum(weights[i]) == 100        (weights are a proper probability dist.)

    Random but deterministic category weights are generated with a fixed seed
    derived from (nc, na) so the test is fully reproducible.
    """
    # Derive category weights that are random but deterministic for each (nc, na).
    rng = np.random.default_rng(nc * 100 + na)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    # Every assessment carries the same per-student grades (GRADES),
    # so the weighted average must be GRADES regardless of the weights.
    grade_cols = [GRADES for _ in range(nc * na)]
    categories = [cat_names[i] for i in range(nc) for _ in range(na)]

    course, _ = build_course(grade_cols, categories, dict(zip(cat_names, raw_w)))

    # Invariant 1: final grades equal GRADES (weighted avg of identical values).
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)
    # Invariant 2: grade fractions sum to final grade.
    np.testing.assert_allclose(
        np.sum(course.final_grade_fracs, axis=1), course.final_grades, atol=TOL,
    )
    # Invariant 3: weights form a proper distribution (sum to 100) per student.
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)


# ===========================================================================
# 4. Student roster management
# ===========================================================================

def test_dash_grade_is_treated_as_zero():
    """The string '-' in the grades list must be stored as 0.0 in both grades
    and final_grades.

    Some gradebook exports use '-' for a missing/unsubmitted entry.
    Assessment.__init__ normalises these to 0.0 via _safe_float so that
    downstream arithmetic works and final_grades starts as a clean copy.
    """
    from pycourse.assessments import Assessment
    a = Assessment("A", 1, [100.0, "-", 80.0])
    assert a.grades[1] == 0.0            # '-' must become 0.0 in raw grades
    assert a.grades.dtype == float       # array must remain float throughout
    assert a.final_grades[1] == 0.0     # final_grades copy must also reflect 0.0


def test_add_students_batch_equivalent_to_individual():
    """add_students must produce the same roster as repeated add_student calls."""
    # Build course 1 using add_student one at a time.
    c1 = pyc.Course("C1")
    for i in range(3):
        c1.add_student(f"F{i}", f"L{i}", str(i), f"s{i}@t.com")

    # Build course 2 using add_students in one call.
    c2 = pyc.Course("C2")
    c2.add_students(["F0","F1","F2"], ["L0","L1","L2"],
                    ["0","1","2"], ["s0@t.com","s1@t.com","s2@t.com"])

    # Both rosters must be identical.
    np.testing.assert_array_equal(c1.firstnames, c2.firstnames)
    np.testing.assert_array_equal(c1.lastnames,  c2.lastnames)
    np.testing.assert_array_equal(c1.i_ds,       c2.i_ds)
    np.testing.assert_array_equal(c1.emails,     c2.emails)


def test_add_student_initialises_empty_accommodation_and_penalty():
    """Every new student must start with empty accommodation and penalty objects.

    Accommodation/Penalty objects are created by add_student and store any
    later-added exceptions.  On creation they must have no entries.
    """
    course = pyc.Course("TEST")
    course.add_students(["A","B"], ["X","Y"], ["1","2"], ["a@t.com","b@t.com"])
    for acc in course.accommodations:
        assert len(acc.categories) == 0   # no accommodations yet
    for pen in course.penalties:
        assert len(pen.categories) == 0   # no penalties yet


def test_student_search_not_found_raises():
    """_student_search must raise ValueError when no student matches."""
    course = pyc.Course("TEST")
    course.add_student("Alice", "Smith", "001", "a@t.com")
    # Searching for a name that doesn't exist must raise, not silently return None.
    with pytest.raises(ValueError):
        course._student_search(firstname="Bob")


def test_student_search_ambiguous_raises():
    """_student_search must raise ValueError when multiple students match."""
    course = pyc.Course("TEST")
    course.add_student("Alice", "Smith", "001", "a@t.com")
    course.add_student("Alice", "Jones", "002", "b@t.com")
    # Two students share the first name 'Alice'; the search is ambiguous.
    with pytest.raises(ValueError):
        course._student_search(firstname="Alice")


def test_student_search_by_each_identifier():
    """_student_search must work correctly using any single identifier."""
    course = pyc.Course("TEST")
    course.add_student("Alice", "Smith", "001", "alice@t.com")
    course.add_student("Bob",   "Jones", "002", "bob@t.com")

    # Lookup by first name (unique).
    assert course._student_search(firstname="Alice") == 0
    # Lookup by last name (unique).
    assert course._student_search(lastname="Jones")  == 1
    # Lookup by student ID.
    assert course._student_search(i_d="001")         == 0
    # Lookup by email.
    assert course._student_search(email="bob@t.com") == 1
