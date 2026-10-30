"""Tests for student accommodations.

Accommodations are per-student exceptions that override the course-wide
grading scheme for a specific individual.  They are added via
``course.add_accommodation(firstname, category, ...)`` before ``calc_grades``.

Three accommodation types are supported:

  nmisses=n  – excuse up to n zero-grade assessments in the given category
               (on top of any scheme-level nmisses already in effect).
  ndrops=n   – drop n additional lowest-scoring assessments (beyond scheme drops).
  num=k      – excuse the assessment numbered k in the given category regardless
               of its grade (used for documented absences on a specific date).

Accommodations are additive with the scheme-level exclusions: if the scheme has
ndrops=1 and a student's accommodation adds ndrops=1, that student effectively
drops 2 assessments in the category.

Sections
--------
1. Exact arithmetic – miss, drop, and named accommodations
2. Isolation – accommodation only affects the targeted student
3. Stacking – accommodation adds on top of scheme-level exclusions
4. Structural invariants – parametrised over many (nc, na, nz) combinations
5. Input validation – only one accommodation type per call
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ===========================================================================
# 1. Exact arithmetic
# ===========================================================================

def test_miss_accommodation_exact():
    """Miss accommodation excuses one zero for the specific student.

    Layout
    ------
    Cat A weight=60 (3 assessments), Cat B weight=40 (2 assessments).
    Grades: A=[80, 70, 0], B=[60, 50].
    Scheme nmisses=0.  Student 0 gets a 1-miss accommodation in cat A.

    Calculation (external reweighting)
    -----------------------------------
    After accommodation, A keepers = [T, T, F].
    Default weights: A=[20, 20, 20], B=[20, 20].
    After miss: A=[20, 20,  0], B=[20, 20] → sum=80.
    Scale to 100: each = 20 · (100/80) = 25.

    final = (80·25 + 70·25 + 0 + 60·25 + 50·25) / 100
          = (2000 + 1750 + 1500 + 1250) / 100 = 65
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    course.add_assessment("A", 2, [70.0])
    course.add_assessment("A", 3, [0.0])
    course.add_assessment("B", 1, [60.0])
    course.add_assessment("B", 2, [50.0])

    # Accommodation added before calc_grades; it stacks with scheme nmisses=0.
    course.add_accommodation(firstname="F0", category="A", nmisses=1)

    scheme = pyc.GradingScheme(["A","B"], weights=[60.0, 40.0],
                                nmisses=0, reweighting="external")
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.final_grades[0], 65.0, atol=TOL)


def test_drop_accommodation_exact():
    """Drop accommodation removes the lowest assessment for the specific student.

    Layout
    ------
    Cat A (3 assessments), weight=100.  Grades: [90, 80, 0].
    Scheme ndrops=0.  Student 0 gets a 1-drop accommodation in cat A.

    After drop, lowest-grade assessment (0) is excluded.
    Remaining [90, 80] each get weight 50 (external: 100/2 = 50).
    final = (90·50 + 80·50) / 100 = 85
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [90.0])
    course.add_assessment("A", 2, [80.0])
    course.add_assessment("A", 3, [0.0])

    course.add_accommodation(firstname="F0", category="A", ndrops=1)

    scheme = pyc.GradingScheme(["A"], weights=[100.0],
                                ndrops=0, reweighting="external")
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.final_grades[0], 85.0, atol=TOL)


def test_named_accommodation_excuses_specific_assessment():
    """Named accommodation excuses a specific assessment regardless of its grade.

    Unlike nmisses (which only excuses zeros), a named accommodation with
    num=k always excludes assessment k from the student's grade, even if
    the grade is non-zero.

    Grades: [90, 80, 0(excused by num=3)].
    After exclusion, [90, 80] each 50 → final = (90+80)/2 = 85.
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [90.0])
    course.add_assessment("A", 2, [80.0])
    course.add_assessment("A", 3, [0.0])

    # Excuse assessment number 3 specifically (num is 1-based within the category).
    course.add_accommodation(firstname="F0", category="A", num=3)

    scheme = pyc.GradingScheme(["A"], weights=[100.0], nmisses=0,
                                reweighting="external")
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.final_grades[0], 85.0, atol=TOL)


# ===========================================================================
# 2. Isolation: accommodation only affects the targeted student
# ===========================================================================

def test_miss_accommodation_does_not_affect_other_students():
    """A miss accommodation for student 0 must leave students 1 and 2 unchanged.

    3 students, identical grades: A=[80, 70, 0].
    Only student 0 has a miss accommodation.

    Student 0: zero excused → [80, 70] each 50 → final = 75
    Students 1 and 2: zero kept → (80 + 70 + 0) / 3 = 50
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1","F2"], ["L0","L1","L2"],
                        ["0","1","2"], ["a@t.com","b@t.com","c@t.com"])
    course.add_assessment("A", 1, [80.0, 80.0, 80.0])
    course.add_assessment("A", 2, [70.0, 70.0, 70.0])
    course.add_assessment("A", 3, [0.0,  0.0,  0.0])

    # Only F0 gets the accommodation.
    course.add_accommodation(firstname="F0", category="A", nmisses=1)

    scheme = pyc.GradingScheme(["A"], weights=[100.0], nmisses=0,
                                reweighting="external")
    course.calc_grades(scheme)

    # Accommodated student: zero excused → average of [80, 70] = 75.
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)
    # Others: all three kept → average of [80, 70, 0] = 50.
    expected_others = (80.0 + 70.0 + 0.0) / 3.0
    np.testing.assert_allclose(course.final_grades[1], expected_others, atol=TOL)
    np.testing.assert_allclose(course.final_grades[2], expected_others, atol=TOL)


def test_drop_accommodation_does_not_affect_other_students():
    """A drop accommodation for student 1 must leave student 0 unchanged.

    Grades: A=[90, 60, 30] for both students.
    Student 0: no accommodation, all kept → (90+60+30)/3 = 60.
    Student 1: 1-drop accommodation, lowest (30) removed → (90+60)/2 = 75.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1"], ["L0","L1"], ["0","1"],
                        ["a@t.com","b@t.com"])
    course.add_assessment("A", 1, [90.0, 90.0])
    course.add_assessment("A", 2, [60.0, 60.0])
    course.add_assessment("A", 3, [30.0, 30.0])

    # Only F1 gets the drop accommodation.
    course.add_accommodation(firstname="F1", category="A", ndrops=1)

    scheme = pyc.GradingScheme(["A"], weights=[100.0], ndrops=0,
                                reweighting="external")
    course.calc_grades(scheme)

    # Student 0: all 3 kept → (90+60+30)/3 = 60.
    np.testing.assert_allclose(course.final_grades[0], 60.0, atol=TOL)
    # Student 1: lowest (30) dropped → (90+60)/2 = 75.
    np.testing.assert_allclose(course.final_grades[1], 75.0, atol=TOL)


# ===========================================================================
# 3. Stacking: accommodation adds on top of scheme-level exclusions
# ===========================================================================

def test_accommodation_stacks_with_scheme_drops():
    """Accommodation ndrops stacks with the scheme ndrops for that student.

    Scheme ndrops=1 already drops 1 lowest assessment course-wide.
    Student 0 gets an additional accommodation ndrops=1 → total drops=2.

    Grades: [90, 80, 50, 20].  Drop 2 lowest (50 and 20) → keep [90, 80].
    Remaining each get weight 50 → final = (90+80)/2 = 85.
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    for j, g in enumerate([90.0, 80.0, 50.0, 20.0]):
        course.add_assessment("A", j + 1, [g])

    # Accommodation adds 1 more drop on top of the scheme's 1 drop.
    course.add_accommodation(firstname="F0", category="A", ndrops=1)

    scheme = pyc.GradingScheme(["A"], weights=[100.0], ndrops=1,
                                reweighting="external")
    course.calc_grades(scheme)

    # With 2 total drops, the two worst grades (50, 20) are removed.
    np.testing.assert_allclose(course.final_grades[0], 85.0, atol=TOL)


# ===========================================================================
# 4. Structural invariants over many (nc, na, nz) combinations
# ===========================================================================

@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_miss_accommodation_structural_invariants(nc, na, nz):
    """Miss accommodation applied to every student produces the same invariants
    as the scheme-level nmisses parameter.

    Construction
    ------------
    Scheme nmisses=0 (no course-wide excuse).  Every student gets a per-category
    accommodation of nmisses=nz.  The last nz assessments in each category have
    grade 0 and should be excused.

    After excusing zeros, only the first (na-nz) assessments remain.  These all
    carry GRADES, so final_grades must equal GRADES.

    Structural invariants checked
    --------------------------------
    - keepers count = nc · (na-nz) · N
    - sum(weights[i]) == 100
    - final_grades == GRADES
    """
    rng = np.random.default_rng(nc * 100 + na * 10 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    # Build the course without scheme-level misses.
    course, scheme = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        nmisses=0, reweighting="external",
    )
    # Give every student a miss accommodation in each category.
    for i in range(N):
        for cat in cat_names:
            course.add_accommodation(firstname=f"F{i}", category=cat, nmisses=nz)
    course.calc_grades(scheme)

    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_drop_accommodation_structural_invariants(nc, na, nz):
    """Drop accommodation applied to every student produces the same invariants
    as the scheme-level ndrops parameter.

    Scheme ndrops=0.  Every student gets a per-category accommodation of
    ndrops=nz.  The last nz assessments have grade 0 and are the lowest, so
    they are the ones that get dropped.
    """
    rng = np.random.default_rng(nc * 200 + na * 20 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, scheme = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        ndrops=0, reweighting="external",
    )
    # Give every student a drop accommodation in each category.
    for i in range(N):
        for cat in cat_names:
            course.add_accommodation(firstname=f"F{i}", category=cat, ndrops=nz)
    course.calc_grades(scheme)

    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_named_accommodation_structural_invariants(nc, na, nz):
    """Named (num) accommodation applied to every student excuses specific assessments.

    Each student is given accommodations that excuse assessment num=na (and
    num=na-1 when nz==2) in each category.  Those assessments have grade 0,
    so the keepers count and final grades should match the miss/drop pattern.
    """
    rng = np.random.default_rng(nc * 300 + na * 30 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, scheme = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        nmisses=0, reweighting="external",
    )
    # Excuse the last nz assessments (by num) for every student in every cat.
    for i in range(N):
        for cat in cat_names:
            course.add_accommodation(firstname=f"F{i}", category=cat, num=na)
            if nz == 2:
                # When nz=2, excuse the second-to-last assessment as well.
                course.add_accommodation(firstname=f"F{i}", category=cat, num=na - 1)
    course.calc_grades(scheme)

    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


# ===========================================================================
# 5. Input validation
# ===========================================================================

def test_add_accommodation_rejects_multiple_types():
    """Specifying more than one of num, ndrop or nmiss in a single call must be
    rejected with ValueError, and nothing must be stored."""
    from pycourse.accommodations import Accommodation
    a = Accommodation("F", "L", "0", "s@t.com")
    with pytest.raises(ValueError, match="specify only one of num, ndrop or nmiss"):
        a.add_accommodation("A", num=1, ndrop=1)
    assert len(a.categories) == 0
