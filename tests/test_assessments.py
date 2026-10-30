"""Tests for the Assessment class.

The Assessment class stores per-assessment grades and, optionally, per-question
submission data.  It exposes two grade arrays:

  grades       – the original grades as loaded; never modified after __init__.
  final_grades – a copy of grades that can be adjusted via adjust_question_grades(),
                 adjust_grade(), or adjust_grades(), and reset back via reset().
                 This is the array that course.grades is built from.

Sections
--------
1. Grade initialisation – _safe_float conversion, final_grades copy
2. _analyze statistics  – mean and std
3. add_student / add_students
4. add_submissions – per-question scores, question means/stds
5. add_questions   – options, answers, answer_args
6. adjust_question_grades – bonus/drop treatment applied to all students
6c. adjust_grade  – single-student adjustment (direct grade or question-based)
6d. adjust_grades – bulk direct grade assignment
7. reset           – restores final_grades to original grades
8. Course sync     – course.grades reflects assessment adjustments after calc_grades
"""
import numpy as np
import pytest
import copy
import pycourse as pyc
from pycourse.assessments import Assessment
from helpers import TOL


# ===========================================================================
# 1. Grade initialisation
# ===========================================================================

def test_safe_float_converts_string_numbers():
    """String representations of numbers must be parsed to float."""
    a = Assessment("A", 1, ["85.5", "70", "100.0"])
    np.testing.assert_allclose(a.grades, [85.5, 70.0, 100.0], atol=TOL)


def test_safe_float_treats_dash_as_zero():
    """The '-' sentinel (gradebook missing-grade marker) must become 0.0.

    Also verifies the dtype stays float so downstream arithmetic never fails.
    """
    a = Assessment("A", 1, [100.0, "-", 80.0])
    assert a.grades[1] == 0.0
    assert a.grades.dtype == float


def test_safe_float_treats_nonnumeric_strings_as_zero():
    """Any non-numeric string (e.g. 'N/A', 'absent') must silently become 0.0."""
    a = Assessment("A", 1, ["N/A", "absent", ""])
    np.testing.assert_allclose(a.grades, [0.0, 0.0, 0.0], atol=TOL)


def test_final_grades_equals_grades_on_init():
    """Immediately after construction, final_grades must equal grades exactly."""
    a = Assessment("A", 1, [80.0, 70.0, 60.0])
    np.testing.assert_allclose(a.final_grades, a.grades, atol=TOL)


def test_final_grades_is_independent_copy_of_grades():
    """final_grades must be a deep copy: mutating grades must not affect final_grades.

    This is the core isolation invariant — adjust_question_grades() modifies final_grades but
    grades should always preserve the original scores as loaded.
    """
    a = Assessment("A", 1, [80.0, 70.0, 60.0])
    original_final = a.final_grades.copy()
    # Mutate grades in-place.
    a.grades[0] = 99.0
    # final_grades must be unaffected.
    np.testing.assert_allclose(a.final_grades, original_final, atol=TOL)


def test_grades_is_independent_copy_of_final_grades():
    """The reverse isolation: mutating final_grades must not affect grades."""
    a = Assessment("A", 1, [80.0, 70.0, 60.0])
    original_grades = a.grades.copy()
    a.final_grades[0] = 99.0
    np.testing.assert_allclose(a.grades, original_grades, atol=TOL)


# ===========================================================================
# 2. _analyze statistics
# ===========================================================================

def test_analyze_computes_correct_mean():
    """mean must equal np.mean(final_grades) after initialisation."""
    a = Assessment("A", 1, [60.0, 80.0, 100.0])
    np.testing.assert_allclose(a.mean, np.mean([60.0, 80.0, 100.0]), atol=TOL)


def test_analyze_computes_correct_std():
    """std must equal np.std(final_grades) after initialisation."""
    a = Assessment("A", 1, [60.0, 80.0, 100.0])
    np.testing.assert_allclose(a.std, np.std([60.0, 80.0, 100.0]), atol=TOL)


def test_analyze_updates_mean_after_adjust_question_grades():
    """_analyze is called inside adjust_question_grades(), so mean must reflect final_grades."""
    a = Assessment("A", 1, [60.0, 80.0])
    scores = np.ones((2, 5))
    a.add_submissions(scores=scores)   # nq = 5
    a.adjust_question_grades([0], treatment='bonus')   # grades scale by 5/4
    # final_grades = [75.0, 100.0]; mean = 87.5
    np.testing.assert_allclose(a.mean, 87.5, atol=TOL)


# ===========================================================================
# 3. add_student / add_students
# ===========================================================================

def test_add_student_stores_info_and_updates_ns():
    """add_student must append to all four identifier arrays and increment ns."""
    a = Assessment("A", 1, [80.0])
    a.add_student("Alice", "Smith", "001", "alice@t.com")

    assert a.firstnames[0] == "Alice"
    assert a.lastnames[0]  == "Smith"
    assert a.i_ds[0]       == "001"
    assert a.emails[0]     == "alice@t.com"
    assert a.ns            == 1


def test_add_students_batch_matches_individual():
    """add_students must produce the same roster as repeated add_student calls."""
    a1 = Assessment("A", 1, [80.0, 70.0])
    a1.add_student("F0", "L0", "0", "s0@t.com")
    a1.add_student("F1", "L1", "1", "s1@t.com")

    a2 = Assessment("A", 1, [80.0, 70.0])
    a2.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                    ["s0@t.com", "s1@t.com"])

    np.testing.assert_array_equal(a1.firstnames, a2.firstnames)
    np.testing.assert_array_equal(a1.lastnames,  a2.lastnames)
    np.testing.assert_array_equal(a1.i_ds,       a2.i_ds)
    np.testing.assert_array_equal(a1.emails,     a2.emails)
    assert a1.ns == a2.ns == 2


# ===========================================================================
# 4. add_submissions
# ===========================================================================

def test_add_submissions_stores_scores_with_correct_shape():
    """Scores must be stored as a 2-D array (n_students × n_questions)."""
    a = Assessment("A", 1, [80.0, 60.0])
    scores = np.array([[1, 1, 1, 0, 0],
                       [1, 0, 1, 1, 0]], dtype=float)   # 2 students, 5 questions
    a.add_submissions(scores=scores)
    assert a.scores.shape == (2, 5)


def test_add_submissions_sets_nq_and_ns():
    """After add_submissions, nq and ns must reflect the score matrix dimensions."""
    a = Assessment("A", 1, [80.0, 60.0, 70.0])
    scores = np.ones((3, 8), dtype=float)
    a.add_submissions(scores=scores)
    assert a.nq == 8
    assert a.ns == 3


def test_add_submissions_computes_correct_qmeans():
    """qmeans must be the per-question mean score × 100.

    Q0: both students correct (scores 1, 1) → mean = 100%
    Q1: one correct, one wrong (scores 1, 0) → mean = 50%
    """
    a = Assessment("A", 1, [80.0, 60.0])
    scores = np.array([[1.0, 1.0],
                       [1.0, 0.0]])
    a.add_submissions(scores=scores)
    np.testing.assert_allclose(a.qmeans, [100.0, 50.0], atol=TOL)


def test_add_submissions_computes_correct_qstds():
    """qstds must be the per-question std of scores × 100."""
    a = Assessment("A", 1, [80.0, 60.0])
    scores = np.array([[1.0, 1.0],
                       [1.0, 0.0]])
    a.add_submissions(scores=scores)
    expected = np.std(scores, axis=0) * 100.0
    np.testing.assert_allclose(a.qstds, expected, atol=TOL)


# ===========================================================================
# 5. add_questions
# ===========================================================================

def test_add_questions_stores_options_and_answers():
    """options and answers must be stored with the correct shapes."""
    a = Assessment("A", 1, [80.0])
    options = np.array([["A", "B", "C", "D"],
                        ["A", "B", "C", "D"]])   # 2 questions, 4 options each
    answers = np.array(["A", "B"])
    a.add_questions(answers=answers, options=options)

    assert a.options.shape == (2, 4)
    assert a.answers[0] == "A"
    assert a.answers[1] == "B"


def test_add_questions_computes_correct_answer_args():
    """answer_args[i] must be a boolean mask with True at the correct-option index.

    Q0 correct answer is 'B': expected mask = [False, True, False, False].
    """
    a = Assessment("A", 1, [80.0])
    options = np.array([["A", "B", "C", "D"]])
    answers = np.array(["B"])
    a.add_questions(answers=answers, options=options)
    expected = np.array([[False, True, False, False]])
    np.testing.assert_array_equal(a.answer_args, expected)


def test_add_questions_broadcasts_1d_options():
    """When options is 1-D (same choices for every question), it must be tiled
    to shape (n_questions, n_options) before storage."""
    a = Assessment("A", 1, [80.0])
    options = np.array(["A", "B", "C", "D"])   # 1-D: shared across questions
    answers = np.array(["A", "C"])             # 2 questions
    a.add_questions(answers=answers, options=options)
    # After tiling: shape should be (2, 4).
    assert a.options.shape == (2, 4)
    assert a.answer_args.shape == (2, 4)


# ===========================================================================
# 6. adjust_question_grades – applied to all students
# ===========================================================================

# ---------------------------------------------------------------------------
# 6a. Bonus treatment
# ---------------------------------------------------------------------------

def test_adjust_bonus_scales_final_grades_by_nq_ratio():
    """Bonus drops one question: every student's grade scales by nq / (nq - ndrops).

    Setup: 2 students, 5 questions, drop 1 as bonus.
    Scale factor = 5 / 4 = 1.25.
    grades = [80.0, 60.0]  →  final_grades = [100.0, 75.0]

    Note: 80 × 1.25 = 100.0 (hits the cap exactly, but the cap doesn't change it).
    """
    a = Assessment("A", 1, [80.0, 60.0])
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)   # sets nq = 5
    a.adjust_question_grades([0], treatment='bonus')
    expected = np.array([80.0, 60.0]) * 5.0 / 4.0   # [100.0, 75.0]
    np.testing.assert_allclose(a.final_grades, expected, atol=TOL)


def test_adjust_bonus_caps_at_100():
    """After scaling, any final_grade > 100 must be clamped to 100.

    grades = [90.0, 100.0], nq=5, drop 1 → scale by 5/4.
    90 × 1.25 = 112.5 → 100.0
    100 × 1.25 = 125.0 → 100.0
    """
    a = Assessment("A", 1, [90.0, 100.0])
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='bonus')
    np.testing.assert_allclose(a.final_grades, [100.0, 100.0], atol=TOL)


def test_adjust_bonus_does_not_modify_original_grades():
    """adjust_question_grades() must only change final_grades; grades must remain untouched."""
    original = [80.0, 60.0]
    a = Assessment("A", 1, original)
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='bonus')
    np.testing.assert_allclose(a.grades, original, atol=TOL)


# ---------------------------------------------------------------------------
# 6b. Drop treatment
# ---------------------------------------------------------------------------

def test_adjust_drop_raises_grade_for_student_who_missed_question():
    """Students who scored 0 on the dropped question have their grade recalculated
    using one fewer question in the denominator.

    Setup: 3 students, 5 questions.
    Student 0 scored 0 on Q0; their effective score is 4/4 = 100.
    """
    grades = [60.0, 80.0, 100.0]
    a = Assessment("A", 1, grades)
    scores = np.array([[0, 1, 1, 1, 1],   # S0: Q0 wrong
                       [1, 1, 1, 1, 1],   # S1: all right
                       [1, 1, 1, 0, 1]],  # S2: Q3 wrong (different question)
                      dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='drop')   # drop Q0

    # S0: Q0 score=0 → nq=4, sum=4 → 100*4/4 = 100
    np.testing.assert_allclose(a.final_grades[0], 100.0, atol=TOL)


def test_adjust_drop_leaves_unchanged_students_who_answered_correctly():
    """Students who answered the dropped question correctly are not affected:
    their nq is unchanged, so the code skips updating their final_grades.

    Using the same setup as above:
    S1 answered Q0 correctly → final_grades[1] stays at original grade (80.0).
    S2 answered Q0 correctly → final_grades[2] stays at original grade (100.0).
    """
    grades = [60.0, 80.0, 100.0]
    a = Assessment("A", 1, grades)
    scores = np.array([[0, 1, 1, 1, 1],
                       [1, 1, 1, 1, 1],
                       [1, 1, 1, 0, 1]], dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='drop')

    # S1 and S2 answered Q0 right → no change from original grades.
    np.testing.assert_allclose(a.final_grades[1],  80.0, atol=TOL)
    np.testing.assert_allclose(a.final_grades[2], 100.0, atol=TOL)


def test_adjust_drop_does_not_modify_original_grades():
    """drop treatment must not modify grades, only final_grades."""
    grades = [60.0, 80.0, 100.0]
    a = Assessment("A", 1, grades)
    scores = np.array([[0, 1, 1, 1, 1],
                       [1, 1, 1, 1, 1],
                       [1, 1, 1, 0, 1]], dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='drop')
    np.testing.assert_allclose(a.grades, grades, atol=TOL)


# ===========================================================================
# 6c. adjust_grade – single-student adjustments
# ===========================================================================

def test_adjust_grade_sets_direct_grade_by_arg():
    """adjust_grade(arg=n, grade=v) must set final_grades[n] to v exactly."""
    a = Assessment("A", 1, [60.0, 80.0, 100.0])
    a.adjust_grade(arg=1, grade=95.0)
    np.testing.assert_allclose(a.final_grades[1], 95.0, atol=TOL)
    # Other students must be untouched.
    np.testing.assert_allclose(a.final_grades[0], 60.0, atol=TOL)
    np.testing.assert_allclose(a.final_grades[2], 100.0, atol=TOL)


def test_adjust_grade_does_not_modify_original_grades():
    """adjust_grade() must only change final_grades; grades must remain untouched."""
    original = [60.0, 80.0, 100.0]
    a = Assessment("A", 1, original)
    a.adjust_grade(arg=0, grade=95.0)
    np.testing.assert_allclose(a.grades, original, atol=TOL)


def test_adjust_grade_finds_student_by_name():
    """When arg is None, adjust_grade must locate the student via _student_search."""
    a = Assessment("A", 1, [60.0, 80.0])
    a.add_students(["Alice", "Bob"], ["Smith", "Jones"], ["001", "002"],
                   ["alice@t.com", "bob@t.com"])
    a.adjust_grade(firstname="Bob", lastname="Jones", grade=99.0)
    np.testing.assert_allclose(a.final_grades[1], 99.0, atol=TOL)
    # Alice must be untouched.
    np.testing.assert_allclose(a.final_grades[0], 60.0, atol=TOL)


def test_adjust_grade_bonus_applies_only_to_target_student():
    """adjust_grade with qargs+bonus must rescale only the targeted student.

    Setup: 2 students, 5 questions, drop 1 as bonus.
    Student 0: 60 × 5/4 = 75.0.  Student 1 (not targeted): stays at 80.0.
    """
    a = Assessment("A", 1, [60.0, 80.0])
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_grade(arg=0, qargs=[0], treatment='bonus')
    np.testing.assert_allclose(a.final_grades[0], 75.0, atol=TOL)
    np.testing.assert_allclose(a.final_grades[1], 80.0, atol=TOL)


def test_adjust_grade_drop_applies_only_to_target_student():
    """adjust_grade with qargs+drop must recalculate only the targeted student.

    Student 0 scored 0 on Q0; dropping Q0 gives 4/4 = 100.
    Student 1 scored 1 on Q0 and is not targeted, so stays at 80.0.
    """
    a = Assessment("A", 1, [60.0, 80.0])
    scores = np.array([[0, 1, 1, 1, 1],   # S0: Q0 wrong
                       [1, 1, 1, 1, 1]],  # S1: all right
                      dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_grade(arg=0, qargs=[0], treatment='drop')
    np.testing.assert_allclose(a.final_grades[0], 100.0, atol=TOL)
    np.testing.assert_allclose(a.final_grades[1],  80.0, atol=TOL)


def test_adjust_grade_caps_bonus_result_at_100():
    """A bonus rescaling that exceeds 100 must be clamped to 100."""
    a = Assessment("A", 1, [90.0])
    scores = np.ones((1, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_grade(arg=0, qargs=[0], treatment='bonus')  # 90 × 5/4 = 112.5 → 100
    np.testing.assert_allclose(a.final_grades[0], 100.0, atol=TOL)


# ===========================================================================
# 6d. adjust_grades – bulk direct grade assignment
# ===========================================================================

def test_adjust_grades_replaces_all_final_grades():
    """adjust_grades(new_grades) must overwrite every student's final_grade."""
    a = Assessment("A", 1, [60.0, 80.0, 70.0])
    new_grades = [85.0, 75.0, 65.0]
    a.adjust_grades(new_grades)
    np.testing.assert_allclose(a.final_grades, new_grades, atol=TOL)


def test_adjust_grades_does_not_modify_original_grades():
    """adjust_grades() must only change final_grades; grades must remain untouched."""
    original = [60.0, 80.0, 70.0]
    a = Assessment("A", 1, original)
    a.adjust_grades([85.0, 75.0, 65.0])
    np.testing.assert_allclose(a.grades, original, atol=TOL)


# ===========================================================================
# 7. reset
# ===========================================================================

def test_reset_restores_final_grades_to_original_after_bonus():
    """reset() must restore final_grades to the values grades held at __init__."""
    original = [80.0, 60.0]
    a = Assessment("A", 1, original)
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='bonus')

    # Confirm the adjust actually changed something, so the reset is non-trivial.
    assert not np.allclose(a.final_grades, original)

    a.reset()
    np.testing.assert_allclose(a.final_grades, original, atol=TOL)


def test_reset_restores_final_grades_to_original_after_drop():
    """reset() must work equally after a drop adjustment."""
    grades = [60.0, 80.0, 100.0]
    a = Assessment("A", 1, grades)
    scores = np.array([[0, 1, 1, 1, 1],
                       [1, 1, 1, 1, 1],
                       [1, 1, 1, 0, 1]], dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='drop')
    a.reset()
    np.testing.assert_allclose(a.final_grades, grades, atol=TOL)


def test_reset_does_not_affect_grades():
    """reset() must only restore final_grades; grades itself must be unchanged."""
    original = [80.0, 60.0]
    a = Assessment("A", 1, original)
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='bonus')
    a.reset()
    np.testing.assert_allclose(a.grades, original, atol=TOL)


def test_reset_updates_mean_to_reflect_restored_grades():
    """After reset(), mean must equal the mean of the original grades (not the
    adjusted grades), because _analyze() is called inside reset()."""
    a = Assessment("A", 1, [80.0, 60.0])
    scores = np.ones((2, 5), dtype=float)
    a.add_submissions(scores=scores)
    a.adjust_question_grades([0], treatment='bonus')
    a.reset()
    np.testing.assert_allclose(a.mean, 70.0, atol=TOL)   # mean of [80, 60]


# ===========================================================================
# 8. Course sync – course.grades reflects assessment adjustments
# ===========================================================================

def test_course_grades_synced_after_direct_final_grades_modification():
    """Directly modifying assessment.final_grades and re-running calc_grades must
    update course.grades for that student.

    The resync line in Course.calc_grade():
        self.grades[arg] = np.array([a.final_grades[arg] for a in self.assessments]).T
    ensures this happens at the start of each student's calculation.
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    course.calc_grades(scheme)
    np.testing.assert_allclose(course.grades[0, 0], 80.0, atol=TOL)

    # Directly raise the adjusted grade to 90.
    course.assessments[0].final_grades[0] = 90.0

    # course.grades is NOT yet updated — the change lives only in the assessment.
    # Re-running calc_grades triggers the resync.
    course.calc_grades(scheme)

    # course.grades must now reflect the modification.
    np.testing.assert_allclose(course.grades[0, 0],    90.0, atol=TOL)
    # The final grade must also reflect it.
    np.testing.assert_allclose(course.final_grades[0], 90.0, atol=TOL)


def test_course_grades_synced_after_adjust_method():
    """Using the adjust_question_grades() method on an assessment and re-running calc_grades must
    propagate the adjusted final_grades through to course.grades and course.final_grades.

    Setup
    -----
    2 students, 1 assessment, grades=[60.0, 80.0], 5 questions, drop 1 as bonus.
    Scale factor = 5/4.  Adjusted final_grades = [75.0, 100.0].
    """
    course = pyc.Course("TEST")
    course.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                        ["s0@t.com", "s1@t.com"])
    course.add_assessment("A", 1, [60.0, 80.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    # Initial calculation (no adjustment).
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades, [60.0, 80.0], atol=TOL)

    # Adjust the assessment: 5 questions, drop 1 as bonus.
    scores = np.ones((2, 5), dtype=float)
    course.assessments[0].add_submissions(scores=scores)
    course.assessments[0].adjust_question_grades([0], treatment='bonus')
    # assessment.final_grades is now [75.0, 100.0]

    # Recalculate — the resync step must pull in the adjusted values.
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.grades[0, 0],    75.0,  atol=TOL)
    np.testing.assert_allclose(course.grades[1, 0],   100.0,  atol=TOL)
    np.testing.assert_allclose(course.final_grades[0], 75.0,  atol=TOL)
    np.testing.assert_allclose(course.final_grades[1], 100.0, atol=TOL)


def test_course_grades_synced_after_reset():
    """After an adjustment followed by reset(), re-running calc_grades must
    restore course.grades to the original values."""
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [70.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    # Adjust, then reset.
    scores = np.ones((1, 5), dtype=float)
    course.assessments[0].add_submissions(scores=scores)
    course.assessments[0].adjust_question_grades([0], treatment='bonus')
    course.assessments[0].reset()

    # After reset, recalculating should give the original grade.
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades[0], 70.0, atol=TOL)


def test_course_grades_sync_with_multiple_assessments():
    """With two assessments, adjusting only one must only change the corresponding
    column of course.grades; the other column must remain unchanged.

    Grades: A1=[80, 60], A2=[70, 90].  Adjust A1 by bonus (×5/4).
    A1 final_grades = [100, 75].  A2 final_grades unchanged = [70, 90].
    course.grades[:, 0] = [100, 75], course.grades[:, 1] = [70, 90].
    """
    course = pyc.Course("TEST")
    course.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                        ["s0@t.com", "s1@t.com"])
    course.add_assessment("A", 1, [80.0, 60.0])
    course.add_assessment("A", 2, [70.0, 90.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    # Adjust only the first assessment.
    scores = np.ones((2, 5), dtype=float)
    course.assessments[0].add_submissions(scores=scores)
    course.assessments[0].adjust_question_grades([0], treatment='bonus')

    course.calc_grades(scheme)

    # First assessment column: adjusted grades.
    np.testing.assert_allclose(course.grades[:, 0], [100.0, 75.0], atol=TOL)
    # Second assessment column: unchanged original grades.
    np.testing.assert_allclose(course.grades[:, 1], [70.0, 90.0],  atol=TOL)
