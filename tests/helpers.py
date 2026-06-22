"""Shared utilities for the pycourse test suite.

Every test file imports from here to avoid repeating boilerplate.  The two
public entry-points are:
  - ``build_course`` – create a fully-calculated Course from column-oriented
    grade data plus a GradingScheme, returned as (course, scheme).
  - ``make_students`` – return (firstnames, lastnames, ids, emails) tuples for
    n deterministic, uniquely-identified students.

Constants
---------
N      : number of students used by the "standard" roster (10).
GRADES : the standard grade array [10, 20, 30, …, 100], one per student.
         Each student's grade equals their 1-based position × 10.
         This is convenient because a weighted average of identical per-student
         values always equals those values, regardless of weights – so tests
         that only care about structural invariants (weight sums, keepers count,
         etc.) can use GRADES without worrying about arithmetic.
TOL    : absolute tolerance used throughout with np.testing.assert_allclose.
"""
import numpy as np
import pycourse as pyc

# Absolute tolerance for floating-point comparisons.
TOL = 1e-6

# Standard test roster: 10 students, grades 10 through 100.
N      = 10
GRADES = np.arange(10, 110, 10, dtype=float)   # [10., 20., ..., 100.]


def make_students(n=N):
    """Return four parallel lists (firstnames, lastnames, ids, emails) for n students.

    Names are F0/L0, F1/L1, … so every student can be unambiguously looked up
    by any of the four identifiers.
    """
    return (
        [f"F{i}" for i in range(n)],   # firstnames
        [f"L{i}" for i in range(n)],   # lastnames
        [str(i)  for i in range(n)],   # student IDs
        [f"s{i}@t.com" for i in range(n)],  # email addresses
    )


def build_course(grade_cols, categories, cat_weights,
                 ndrops=0, nmisses=0, reweighting="external",
                 subschemes=None, optional_flags=None):
    """Construct a Course, run calc_grades, and return (course, scheme).

    This is the primary test helper.  It wires together the three steps that
    every test needs: build students, add assessments, run the grading scheme.

    Parameters
    ----------
    grade_cols    : list of array-like
        One entry per assessment; each entry is a length-n_students sequence of
        numeric grades for that assessment.  Assessments are added in the order
        they appear in this list.
    categories    : list of str
        Category name for each assessment (parallel to ``grade_cols``).
        The first occurrence of a new category name determines insertion order
        in the scheme, which matters for per-category ndrops/nmisses arrays.
    cat_weights   : ordered dict  {cat_name: weight}
        Maps each unique category to its percentage weight (must sum to 100).
    ndrops        : int or list of int
        Scalar (same for all cats) or per-category list, forwarded to
        GradingScheme.
    nmisses       : int or list of int
        Same as ndrops but for missed (zero-grade) assessments.
    reweighting   : str or list of str
        'internal', 'external', or a per-category list, forwarded to
        GradingScheme.
    subschemes    : list of (cat, weights, optimize) tuples, optional
        Each tuple calls scheme.add_subscheme(cat, weights, optimize=optimize).
    optional_flags: list of bool, optional
        One flag per assessment.  True marks that assessment as optional.
        Defaults to all False.

    Returns
    -------
    (course, scheme) : (pyc.Course, pyc.GradingScheme)
        The course has calc_grades already called on it.
    """
    # Derive n_students from the first assessment's grade list.
    n_students = len(grade_cols[0])

    # Unpack the ordered dict into parallel lists for GradingScheme.
    cat_names = list(cat_weights.keys())
    weights   = list(cat_weights.values())

    # Build the scheme, passing through all exclusion/reweighting parameters.
    scheme = pyc.GradingScheme(
        cat_names, weights=weights,
        ndrops=ndrops, nmisses=nmisses, reweighting=reweighting,
    )
    # Attach per-category subschemes if provided.
    if subschemes:
        for cat, sw, opt in subschemes:
            scheme.add_subscheme(cat, sw, optimize=opt)

    # Create the course and populate the student roster.
    course = pyc.Course("TEST")
    course.add_students(*make_students(n_students))

    # Add assessments in order.  We track a per-category counter so that the
    # assessment number (num) within each category starts at 1 and increments.
    cat_count = {c: 0 for c in cat_names}
    for idx, (grades, cat) in enumerate(zip(grade_cols, categories)):
        cat_count[cat] += 1
        optional = bool(optional_flags[idx]) if optional_flags else False
        course.add_assessment(cat, cat_count[cat], list(grades), optional=optional)

    # Calculate grades using the scheme built above.
    course.calc_grades(scheme)
    return course, scheme
