"""Tests for drops, misses, and optional assessments.

Grade calculation can exclude low or zero grades in three distinct ways:
  1. ndrops   – always exclude the n lowest-scoring assessments per category.
  2. nmisses  – excuse up to n zero-grade assessments per category (absences).
  3. optional – exclude an assessment only when its grade is exactly 0;
                include it normally if any grade is earned.

When assessments are excluded, the remaining weights must be renormalized.
Two renormalization modes exist:

  internal  – the excluded weight is redistributed among the kept assessments
               within the same category.  The category's total weight stays
               at its declared value; only the per-assessment split changes.

  external  – the excluded weight simply vanishes.  A global scale factor
               (100 / sum_of_kept_weights) then stretches all remaining weights
               back to 100.  Categories without drops/misses are also scaled up.

Sections
--------
1. Internal reweighting – exact weights and final grade
2. External reweighting – exact weights and final grade
3. Mixed reweighting    – per-category mode array
4. Per-category ndrops / nmisses arrays
5. Misses – single zero, nmisses > available zeros
6. Combined drops + misses
7. Optional assessments – zero excluded, nonzero included, all-zero regression
8. keepers count
9. Structural invariants – parametrised over many (nc, na, nz) combinations
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL, N, GRADES, make_students, build_course


# ===========================================================================
# 1. Internal reweighting
# ===========================================================================

def test_internal_reweighting_drop_exact_weights_and_grade():
    """Internal reweighting: dropped weight redistributed within the category.

    Layout
    ------
    Cat A weight=60 (3 assessments → 20 each by default), Cat B weight=40 (2 → 20 each).
    Grades: A=[90,80,0], B=[70,60].  ndrops=[1 in A, 0 in B], internal.

    Calculation
    -----------
    Drop the 0 in A.  Kept A-assessments [90,80] must sum to 60 (internal).
      Each kept A-weight = 60/2 = 30.
    B-weights are unchanged at 20 each.
    Total weight = 30+30+0+20+20 = 100 (no global scale needed).

    final     = (90·30 + 80·30 + 0 + 70·20 + 60·20) / 100 = 7700/100 = 77
    cat_A_grade = (90·30 + 80·30) / 60  = 5100/60 = 85
    cat_B_grade = (70·20 + 60·20) / 40  = 2600/40 = 65
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0], reweighting="internal",
    )
    np.testing.assert_allclose(course.final_grades[0],          77.0, atol=TOL)
    np.testing.assert_allclose(course.weights[0],   [30.0, 30.0, 0.0, 20.0, 20.0], atol=TOL)
    np.testing.assert_allclose(course.final_cat_grades[0, 0],   85.0, atol=TOL)
    np.testing.assert_allclose(course.final_cat_grades[0, 1],   65.0, atol=TOL)


def test_internal_reweighting_preserves_category_weight():
    """Internal mode guarantees the category total weight is unchanged.

    After a drop, catweights[A] must still equal the declared 60 — the drop
    only reshuffles weight *inside* the category, never leaks to other cats.
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0], reweighting="internal",
    )
    # Both category weights must match the declared scheme values exactly.
    np.testing.assert_allclose(course.catweights[0, 0], 60.0, atol=TOL)
    np.testing.assert_allclose(course.catweights[0, 1], 40.0, atol=TOL)


# ===========================================================================
# 2. External reweighting
# ===========================================================================

def test_external_reweighting_drop_exact_weights_and_grade():
    """External reweighting: dropped weight removed then global scale restores 100.

    Same layout as the internal test, but reweighting='external'.

    After dropping the 0 from A, the weight array is [20,20,0,20,20].
    Sum = 80 < 100 → scale by 100/80 = 1.25 → all kept weights become 25.

    final = (90·25 + 80·25 + 0 + 70·25 + 60·25) / 100 = 7500/100 = 75
    Note: 75 < 77 (internal) because B also gets inflated, which hurts less
    here than preserving A's share would help.
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0], reweighting="external",
    )
    np.testing.assert_allclose(course.final_grades[0],          75.0, atol=TOL)
    # All four kept assessments carry equal weight after the global scale.
    np.testing.assert_allclose(course.weights[0], [25.0, 25.0, 0.0, 25.0, 25.0], atol=TOL)


def test_internal_and_external_produce_different_results():
    """When categories have unequal weights and only one has a drop, the two
    reweighting modes must produce different final grades.

    This test confirms the two code paths are genuinely distinct — it would
    catch a regression where one silently fell back to the other.
    """
    kw = dict(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0],
    )
    c_int, _ = build_course(**kw, reweighting="internal")
    c_ext, _ = build_course(**kw, reweighting="external")
    # The gap must be strictly non-zero (77 vs 75 for the arithmetic above).
    assert abs(c_int.final_grades[0] - c_ext.final_grades[0]) > TOL


# ===========================================================================
# 3. Mixed reweighting
# ===========================================================================

def test_mixed_reweighting_per_category_exact():
    """Each category can have its own reweighting mode (list form).

    Layout
    ------
    Cat A (internal, 3 assess, weight=60, ndrops=1):
      Drop the 0 in A → kept [90,80] scale to sum=60 → each 30.
    Cat B (external, 3 assess, weight=40, ndrops=0):
      No drop → weights stay at 40/3 each.
    Total = 30+30+0 + 40/3+40/3+40/3 = 60+40 = 100 (no global scale).

    final = (90·30 + 80·30 + 0 + 70·40/3 + 60·40/3 + 50·40/3) / 100
          = (5100 + 40/3·180) / 100
          = (5100 + 2400) / 100 = 75
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0], [50.0]],
        categories=["A", "A", "A", "B", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        ndrops=[1, 0], reweighting=["internal", "external"],
    )
    np.testing.assert_allclose(course.final_grades[0],    75.0, atol=TOL)
    # A: internal drop → [30, 30, 0]
    np.testing.assert_allclose(course.weights[0, :3], [30.0, 30.0, 0.0], atol=TOL)
    # B: no drop, external → each assessment keeps 40/3
    np.testing.assert_allclose(course.weights[0, 3:], [40/3, 40/3, 40/3], atol=TOL)


# ===========================================================================
# 4. Per-category ndrops / nmisses arrays
# ===========================================================================

def test_per_category_ndrops_array_exact():
    """ndrops=[1,1] applies one drop per category independently.

    Layout
    ------
    2 cats, 3 assessments each, ndrops=[1,1], external.
    Grades: A=[90,80,0], B=[70,60,0].
    Each category drops its zero; 4 assessments are kept out of 6.
    Default weights: 50/3 each.  Sum of kept = 4·50/3 = 200/3.
    Scale to 100: each kept weight = (50/3)·(300/200) = 25.

    final = (90 + 80 + 70 + 60) · 25 / 100 = 300 · 25 / 100 = 75
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [70.0], [60.0], [0.0]],
        categories=["A", "A", "A", "B", "B", "B"],
        cat_weights={"A": 50.0, "B": 50.0},
        ndrops=[1, 1], reweighting="external",
    )
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)


def test_per_category_nmisses_array_exact():
    """nmisses=[1,0] excuses one zero in cat A but none in cat B.

    Layout
    ------
    Cat A nmisses=1 (weight=60, 2 assess): grades=[80, 0].  Zero excused.
    Cat B nmisses=0 (weight=40, 2 assess): grades=[70,60].  Both kept.

    After miss in A: keepers A=[T,F].
    External weights before scale: A=[30, 0], B=[20, 20] → sum=70.
    Scale to 100: factor=100/70.

    final = (80·30 + 70·20 + 60·20) · (100/70) / 100
          = 5000 / 70 ≈ 71.4286
    """
    course, _ = build_course(
        grade_cols=[[80.0], [0.0], [70.0], [60.0]],
        categories=["A", "A", "B", "B"],
        cat_weights={"A": 60.0, "B": 40.0},
        nmisses=[1, 0], reweighting="external",
    )
    expected = (80*30 + 70*20 + 60*20) * 100.0 / (70.0 * 100.0)
    np.testing.assert_allclose(course.final_grades[0], expected, atol=TOL)


# ===========================================================================
# 5. Misses
# ===========================================================================

def test_one_miss_excludes_first_zero_encountered():
    """nmisses=1: a single zero-grade is treated as an excused absence.

    Grades=[80,70,0].  The zero at index 2 is excused.
    Remaining [80,70] each get weight 50 (external: 100/2 = 50).
    final = (80·50 + 70·50) / 100 = 75
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [0.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        nmisses=1, reweighting="external",
    )
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)
    # Excused zero gets weight 0; the other two are split equally.
    np.testing.assert_allclose(course.weights[0], [50.0, 50.0, 0.0], atol=TOL)


def test_nmisses_greater_than_available_zeros_is_safe():
    """nmisses=3 but only 1 zero present: only 1 is excused; no error or crash.

    The surplus tolerance (nmisses=3 when at most 1 zero exists) must be
    handled gracefully — the code should excuse what it can and move on.
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        nmisses=3, reweighting="external",
    )
    # Only the one zero is excused → [90,80] remain → (90+80)/2 = 85.
    np.testing.assert_allclose(course.final_grades[0], 85.0, atol=TOL)
    # Exactly 2 assessments should be counted as keepers.
    assert np.sum(course.keepers[0]) == 2


# ===========================================================================
# 6. Combined drops and misses
# ===========================================================================

def test_drops_and_misses_combined_exact():
    """ndrops=1 and nmisses=1 applied together.

    Grades: [90, 80, 0(miss), 40(drop)].
    Step 1: the zero is excused as a miss (nmisses=1).
    Step 2: among the non-excused keepers [90, 80, 40], the lowest (40)
            is dropped (ndrops=1).
    Remaining: [90, 80] each get weight 50.
    final = (90·50 + 80·50) / 100 = 85
    """
    course, _ = build_course(
        grade_cols=[[90.0], [80.0], [0.0], [40.0]],
        categories=["A", "A", "A", "A"],
        cat_weights={"A": 100.0},
        ndrops=1, nmisses=1, reweighting="external",
    )
    np.testing.assert_allclose(course.final_grades[0], 85.0, atol=TOL)


# ===========================================================================
# 7. Optional assessments
# ===========================================================================

def test_optional_zero_is_excluded():
    """An optional assessment with grade=0 must be silently excluded.

    Grades=[80,70,0(opt)].  The optional zero contributes nothing.
    Remaining [80,70] each get weight 50 (external).
    final = (80·50 + 70·50) / 100 = 75
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [0.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        optional_flags=[False, False, True],
    )
    np.testing.assert_allclose(course.final_grades[0], 75.0, atol=TOL)
    # Optional zero carries weight 0 in the grade calculation.
    np.testing.assert_allclose(course.weights[0], [50.0, 50.0, 0.0], atol=TOL)


def test_optional_nonzero_is_included():
    """An optional assessment with grade > 0 is counted like any other.

    Grades=[80,70,90(opt)].  All three are included because 90 > 0.
    final = (80 + 70 + 90) / 3 = 80
    This distinguishes optional from always-dropped: optional zero → excluded,
    but optional nonzero → treated as a regular assessment.
    """
    course, _ = build_course(
        grade_cols=[[80.0], [70.0], [90.0]],
        categories=["A", "A", "A"],
        cat_weights={"A": 100.0},
        optional_flags=[False, False, True],
    )
    np.testing.assert_allclose(course.final_grades[0], 80.0, atol=TOL)


def test_all_optional_zero_gives_grade_zero_not_nan():
    """Regression: when all optional assessments score 0, all weights become 0.

    Before the divide-by-zero guard was added to courses.py, the global scale
    factor 100/sum(weights) = 100/0 produced NaN.  The guard ensures
    sum(weights)==0 is treated as 'no keepers → grade=0' instead of NaN.
    """
    course = pyc.Course("TEST")
    course.add_student("A", "B", "1", "a@t.com")
    course.add_assessment("A", 1, [0.0], optional=True)
    course.add_assessment("A", 2, [0.0], optional=True)
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    course.calc_grades(scheme)
    # Must be a valid finite number, not NaN.
    assert not np.isnan(course.final_grades[0])
    # No earned assessments → grade is 0, not undefined.
    np.testing.assert_allclose(course.final_grades[0], 0.0, atol=TOL)


# ===========================================================================
# 8. keepers count
# ===========================================================================

def test_keepers_count_after_drops():
    """After ndrops=2 on a 5-assessment category, every student keeps exactly 3.

    keepers is a boolean matrix (n_students × n_assessments) where True means
    the assessment contributes to the student's grade.  With 5 assessments and
    2 drops, each row must have exactly 3 True values.
    """
    n = 4
    course = pyc.Course("TEST")
    course.add_students(*make_students(n))
    # Five assessments with strictly descending grades so the two lowest are
    # unambiguous — avoids ties in the drop selection.
    for j, grade in enumerate([50.0, 40.0, 30.0, 20.0, 10.0]):
        course.add_assessment("A", j + 1, [grade] * n)
    scheme = pyc.GradingScheme(["A"], weights=[100.0], ndrops=2)
    course.calc_grades(scheme)
    # Every student's keeper count must be exactly na - ndrops = 5 - 2 = 3.
    for i in range(n):
        assert np.sum(course.keepers[i]) == 3


# ===========================================================================
# 9. Structural invariants over many (nc, na, nz) combinations
# ===========================================================================

@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_ndrops_structural_invariants(nc, na, nz):
    """After ndrops=nz across nc categories, structural invariants must hold.

    Construction
    ------------
    Each category has na assessments.  The last nz use GRADES (uniform across
    students), but placed as zeros so they are the guaranteed lowest scores
    and will be dropped.  The first (na-nz) use GRADES normally.

    Because all non-dropped scores are equal per student, the weighted average
    equals GRADES regardless of the weight distribution.

    Invariants
    ----------
    1. total keepers == nc * (na - nz) * N  (nz drops per cat per student)
    2. sum(weights[i]) == 100               (weights still a probability dist.)
    3. sum(final_grade_fracs[i]) == final_grades[i]
    4. final_grades == GRADES               (weighted avg of equal values)

    Seeds are derived from (nc, na, nz) so the test is fully reproducible.
    """
    rng = np.random.default_rng(nc * 1000 + na * 10 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            # Last nz assessments are zeros (will be dropped as the lowest).
            g = GRADES if j <= na - nz else np.zeros(N)
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, _ = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        ndrops=nz, reweighting="external",
    )

    # Invariant 1: total kept assessments = nc * (na - nz) * N.
    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    # Invariant 2: weights are a proper probability distribution.
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    # Invariant 3: grade fractions sum exactly to the final grade.
    np.testing.assert_allclose(
        np.sum(course.final_grade_fracs, axis=1), course.final_grades, atol=TOL,
    )
    # Invariant 4: weighted average of equal-per-student values returns those values.
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_nmisses_structural_invariants(nc, na, nz):
    """After nmisses=nz, the same structural invariants hold as for drops.

    Zeros are placed at the last nz positions in each category.  They qualify
    as misses (grade==0), so nz are excused per category.  The remaining
    (na-nz) assessments carry GRADES, so final_grades must equal GRADES.
    """
    rng = np.random.default_rng(nc * 2000 + na * 20 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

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
        nmisses=nz, reweighting="external",
    )

    # Same three structural invariants as the drops test.
    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


@pytest.mark.parametrize("nc,na,nz", [
    (2, 3, 2), (2, 4, 2), (3, 3, 2), (4, 5, 2),
])
def test_drops_and_misses_together_structural_invariants(nc, na, nz):
    """ndrops=1 and nmisses=1 combined: nz=2 assessments excluded per cat.

    With nz=2 zeros per category, the miss policy excuses 1 of them and the
    drop policy then removes the lowest of the remaining assessments — which
    is also 0.  Net effect: both zeros excluded, total keepers = nc*(na-2)*N.
    """
    rng = np.random.default_rng(nc * 3000 + na * 30 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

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
        ndrops=1, nmisses=1, reweighting="external",
    )

    assert abs(np.sum(course.keepers) - nc * na * N + nz * nc * N) < TOL
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    # With only GRADES values remaining, weighted average must equal GRADES.
    np.testing.assert_allclose(course.final_grades, GRADES, atol=TOL)


@pytest.mark.parametrize("nc,na,nz", [
    (1, 2, 1), (1, 3, 1), (1, 3, 2),
    (2, 2, 1), (2, 4, 2),
    (3, 3, 1), (4, 5, 2),
])
def test_internal_reweighting_structural_invariants(nc, na, nz):
    """Internal reweighting: sum(weights)==100 and grade fracs consistency.

    Only cat 0 has zeros; other categories have all GRADES.
    After internal reweighting, cat 0's total weight is preserved exactly.
    """
    rng = np.random.default_rng(nc * 4000 + na * 40 + nz)
    raw_w = rng.dirichlet(np.ones(nc)) * 100.0
    cat_names = [str(i) for i in range(nc)]

    grade_cols = []
    categories  = []
    for i in range(nc):
        for j in range(1, na + 1):
            # Only cat 0 has zero-filled tail slots; others are all GRADES.
            if i == 0 and j > na - nz:
                g = np.zeros(N)
            else:
                g = GRADES
            grade_cols.append(g)
            categories.append(cat_names[i])

    course, _ = build_course(
        grade_cols, categories,
        dict(zip(cat_names, raw_w)),
        nmisses=nz, reweighting="internal",
    )

    # Global weight sum must still be 100.
    np.testing.assert_allclose(np.sum(course.weights, axis=1), 100.0, atol=TOL)
    # Grade fractions must reproduce the final grade.
    np.testing.assert_allclose(
        np.sum(course.final_grade_fracs, axis=1), course.final_grades, atol=TOL,
    )
    # The key internal-reweighting invariant: cat 0's total weight is undisturbed.
    for i in range(N):
        catmatch = course.categories == cat_names[0]
        np.testing.assert_allclose(
            np.sum(course.weights[i][catmatch]), raw_w[0], atol=TOL,
        )
