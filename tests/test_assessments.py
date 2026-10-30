"""Tests for the Assessment class.

The Assessment class stores per-assessment grades and, optionally, per-question
scores and multiple-choice question data.  It exposes two grade arrays:

  grades       – the original grades as loaded; never modified by adjustments.
  final_grades – a copy of grades that can be adjusted via adjust_question_grade(),
                 adjust_grade(), or adjust_grades(), and reset back via reset().
                 This is the array that course.grades is built from.

Array shapes
------------
  scores, questions, answers, submissions, graders : (n_students, n_questions)
  options                                          : (n_students, n_questions, n_options)

Sections
--------
1. Grade initialisation – _safe_float conversion, final_grades copy
2. _analyze statistics  – mean and std
3. add_student / add_students
4. add_grades      – attaching/appending scores, validation, per-question stats, graders
5. add_questions   – question data, answer_args, selection rates, difficulties
6. adjust_question_grade – bonus/drop treatment applied to all students
6c. adjust_grade  – single-student adjustment (direct grade or question-based)
6d. adjust_grades – bulk direct grade assignment
7. reset           – restores final_grades (and nqs) to their original values
8. Course sync     – course.grades reflects assessment adjustments after calc_grades
"""
import numpy as np
import pytest
import copy
import pycourse as pyc
from pycourse.assessments import Assessment
from helpers import TOL


# Score matrices used throughout.  Each row is one student, each column one
# question (1 = correct).  Grades always match 100 * row sum / n_questions,
# because add_grades rejects scores that disagree with the recorded grades.
SCORES_60_40  = np.array([[1, 1, 1, 0, 0],    # 3/5 = 60
                          [1, 1, 0, 0, 0]],   # 2/5 = 40
                         dtype=float)
SCORES_100_60 = np.array([[1, 1, 1, 1, 1],    # 5/5 = 100
                          [1, 1, 1, 0, 0]],   # 3/5 = 60
                         dtype=float)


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

    This is the core isolation invariant — adjust_question_grade() modifies final_grades but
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


def test_analyze_updates_mean_after_adjust_question_grade():
    """_analyze is called inside adjust_question_grade(), so mean must reflect final_grades."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')   # grades scale by 5/4
    # final_grades = [75.0, 50.0]; mean = 62.5
    np.testing.assert_allclose(a.mean, 62.5, atol=TOL)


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
# 4. add_grades – per-question scores
# ===========================================================================
#
# add_grades appends a batch of students.  The one exception is when the
# assessment already has grades for exactly as many students as there are rows
# in `scores`: the scores are then attached to those existing students.
# Whenever scores are present, each student's grade must equal
# 100 * sum(scores) / nq (within 1%), otherwise add_grades raises ValueError.

def test_add_grades_attaches_scores_to_existing_students():
    """Scores with one row per existing student are attached, not appended."""
    a = Assessment("A", 1, [60.0, 40.0])
    a.add_grades(scores=SCORES_60_40)
    assert a.scores.shape == (2, 5)
    assert a.ns == 2
    assert a.nq == 5
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)


def test_add_grades_sets_nqs_to_nq_for_every_student():
    """nqs tracks the per-student question count used by bonus/drop adjustments."""
    a = Assessment("A", 1, [60.0, 40.0])
    a.add_grades(scores=SCORES_60_40)
    np.testing.assert_allclose(a.nqs, [5.0, 5.0], atol=TOL)


def test_add_grades_computes_grades_from_scores_when_none_given():
    """On an empty assessment, grades are calculated as 100 * sum(scores) / nq."""
    a = Assessment("A", 1)
    a.add_grades(scores=SCORES_60_40)
    assert a.ns == 2
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)
    np.testing.assert_allclose(a.final_grades, [60.0, 40.0], atol=TOL)


def test_add_grades_accepts_grades_and_scores_together():
    """Grades and matching scores can be supplied in a single call."""
    a = Assessment("A", 1)
    a.add_grades(grades=[60.0, 40.0], scores=SCORES_60_40)
    assert a.scores.shape == (2, 5)
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)


def test_add_grades_raises_when_scores_do_not_match_grades():
    """Scores that sum to a different grade than the one recorded must raise."""
    a = Assessment("A", 1, [80.0, 40.0])   # student 0's scores give 60, not 80
    with pytest.raises(ValueError, match="Summing individual scores"):
        a.add_grades(scores=SCORES_60_40)


def test_add_grades_appends_new_students():
    """Scores for a different number of students are appended as new students."""
    a = Assessment("A", 1, scores=SCORES_60_40)        # 2 students
    a.add_grades(scores=np.array([[1, 1, 1, 1, 1]], dtype=float))  # 1 more
    assert a.ns == 3
    assert a.scores.shape == (3, 5)
    np.testing.assert_allclose(a.grades, [60.0, 40.0, 100.0], atol=TOL)


def test_add_grades_nqs_covers_appended_students():
    """After appending students, nqs must have one entry per student."""
    a = Assessment("A", 1, scores=SCORES_60_40)
    a.add_grades(scores=np.array([[1, 1, 1, 1, 1]], dtype=float))
    assert len(a.nqs) == a.ns == 3


def test_scores_can_be_given_to_constructor():
    """Assessment(..., scores=...) computes grades from scores when none are given."""
    a = Assessment("A", 1, scores=SCORES_60_40)
    assert a.ns == 2
    assert a.nq == 5
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)


def test_add_grades_computes_per_question_diffs():
    """diffs is the mean score on each question position, as a percentage.

    Q0: both students correct  → 100%
    Q1: one of two correct     →  50%
    """
    scores = np.array([[1.0, 1.0],
                       [1.0, 0.0]])
    a = Assessment("A", 1, [100.0, 50.0])
    a.add_grades(scores=scores)
    np.testing.assert_allclose(a.diffs, [100.0, 50.0], atol=TOL)


def test_add_grades_computes_per_question_stds():
    """stds is the standard deviation of scores on each question position × 100."""
    scores = np.array([[1.0, 1.0],
                       [1.0, 0.0]])
    a = Assessment("A", 1, [100.0, 50.0])
    a.add_grades(scores=scores)
    np.testing.assert_allclose(a.stds, np.std(scores, axis=0) * 100.0, atol=TOL)


def test_add_grades_spreads_per_student_graders_across_questions():
    """A 1-D graders array of length ns means student i was graded by graders[i]
    on every question."""
    a = Assessment("A", 1, [60.0, 40.0])
    a.add_grades(scores=SCORES_60_40, graders=np.array(["TA1", "TA2"]))
    assert a.graders.shape == (2, 5)
    assert np.all(a.graders[0] == "TA1")
    assert np.all(a.graders[1] == "TA2")


def test_add_grades_spreads_per_question_graders_across_students():
    """A 1-D graders array of length nq means question j was graded by graders[j]
    for every student."""
    a = Assessment("A", 1, [60.0, 40.0])
    graders = np.array(["TA1", "TA2", "TA3", "TA4", "TA5"])
    a.add_grades(scores=SCORES_60_40, graders=graders)
    assert a.graders.shape == (2, 5)
    np.testing.assert_array_equal(a.graders[0], graders)
    np.testing.assert_array_equal(a.graders[1], graders)


# ===========================================================================
# 5. add_questions
# ===========================================================================
#
# Shared setup: 2 students, 2 multiple-choice questions with options A–D.
#   Q1 answer B, Q2 answer C.
#   Student 0 submits [B, C] → scores [1, 1] → 100%
#   Student 1 submits [B, A] → scores [1, 0] →  50%

QUESTIONS   = np.array([["Q1", "Q2"],
                        ["Q1", "Q2"]])
OPTIONS     = np.array([[["A", "B", "C", "D"], ["A", "B", "C", "D"]],
                        [["A", "B", "C", "D"], ["A", "B", "C", "D"]]])
ANSWERS     = np.array([["B", "C"],
                        ["B", "C"]])
SUBMISSIONS = np.array([["B", "C"],
                        ["B", "A"]])
QSCORES     = np.array([[1.0, 1.0],
                        [1.0, 0.0]])


def _quiz():
    """Assessment with scores for the shared two-question setup."""
    return Assessment("A", 1, [100.0, 50.0], scores=QSCORES)


def test_add_questions_stores_arrays_with_per_student_shapes():
    """questions/answers/submissions are (ns, nq); options are (ns, nq, no)."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    assert a.questions.shape == (2, 2)
    assert a.answers.shape == (2, 2)
    assert a.submissions.shape == (2, 2)
    assert a.options.shape == (2, 2, 4)
    assert a.no == 4


def test_add_questions_computes_answer_args():
    """answer_args[i] is a boolean mask over the options of unique question i,
    True at the correct answer.  Q1 → B, Q2 → C."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    expected = np.array([[False, True, False, False],
                         [False, False, True, False]])
    np.testing.assert_array_equal(a.answer_args, expected)


def test_add_questions_computes_selection_rates():
    """rates[i][j] is the percentage of students choosing option j on question i.

    Q1: both chose B          → [0, 100, 0, 0]
    Q2: one chose C, one A    → [50, 0, 50, 0]
    """
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    np.testing.assert_allclose(a.rates, [[0.0, 100.0, 0.0, 0.0],
                                         [50.0, 0.0, 50.0, 0.0]], atol=TOL)


def test_add_questions_computes_question_difficulties():
    """qdiffs is the percentage correct for each unique question: Q1 100%, Q2 50%."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    np.testing.assert_allclose(a.qdiffs, [100.0, 50.0], atol=TOL)


def test_add_questions_broadcasts_1d_questions():
    """A 1-D questions array (same questions, same order for everyone) must be
    tiled to shape (ns, nq)."""
    a = _quiz()
    a.add_questions(questions=np.array(["Q1", "Q2"]), options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    np.testing.assert_array_equal(a.questions, QUESTIONS)


def test_add_questions_broadcasts_1d_answers():
    """A 1-D answers array must be tiled to shape (ns, nq)."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=np.array(["B", "C"]), submissions=SUBMISSIONS)
    np.testing.assert_array_equal(a.answers, ANSWERS)


def test_add_questions_broadcasts_1d_options():
    """A 1-D options array (same choices for every question) must be tiled to
    shape (ns, nq, no)."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=np.array(["A", "B", "C", "D"]),
                    answers=ANSWERS, submissions=SUBMISSIONS)
    assert a.options.shape == (2, 2, 4)


# ===========================================================================
# 6. adjust_question_grade – applied to all students
# ===========================================================================
#
# Bonus: the question is removed from every student's question count, so each
# grade scales by nq / (nq - 1), capped at 100.
# Drop:  only students who scored 0 on the question have it removed; their
# grade becomes 100 * sum(scores) / (nq - 1).

# ---------------------------------------------------------------------------
# 6a. Bonus treatment
# ---------------------------------------------------------------------------

def test_adjust_bonus_scales_final_grades_by_nq_ratio():
    """2 students, 5 questions, bonus Q0: grades [60, 40] × 5/4 = [75, 50]."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    np.testing.assert_allclose(a.final_grades, [75.0, 50.0], atol=TOL)


def test_adjust_bonus_caps_at_100():
    """100 × 5/4 = 125 must be clamped to 100."""
    a = Assessment("A", 1, [100.0, 60.0], scores=SCORES_100_60)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    np.testing.assert_allclose(a.final_grades, [100.0, 75.0], atol=TOL)


def test_adjust_bonus_does_not_modify_original_grades():
    """adjust_question_grade() must only change final_grades."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)


def test_adjust_question_grade_by_question_name():
    """Passing question=<name> finds that question in each student's questions
    array and applies the adjustment at that position."""
    a = _quiz()
    a.add_questions(questions=QUESTIONS, options=OPTIONS,
                    answers=ANSWERS, submissions=SUBMISSIONS)
    a.adjust_question_grade(question="Q2", treatment='drop')
    # Student 1 got Q2 wrong: 1 / 1 = 100.  Student 0 unaffected.
    np.testing.assert_allclose(a.final_grades, [100.0, 100.0], atol=TOL)


# ---------------------------------------------------------------------------
# 6b. Drop treatment
# ---------------------------------------------------------------------------

def _drop_setup():
    """3 students, 5 questions.
    S0 got Q0 wrong (80), S1 all right (100), S2 got Q3 wrong (80)."""
    scores = np.array([[0, 1, 1, 1, 1],
                       [1, 1, 1, 1, 1],
                       [1, 1, 1, 0, 1]], dtype=float)
    return Assessment("A", 1, [80.0, 100.0, 80.0], scores=scores)


def test_adjust_drop_raises_grade_for_student_who_missed_question():
    """S0 scored 0 on Q0; dropping Q0 gives 4/4 = 100."""
    a = _drop_setup()
    a.adjust_question_grade(qarg=0, treatment='drop')
    np.testing.assert_allclose(a.final_grades[0], 100.0, atol=TOL)


def test_adjust_drop_leaves_unchanged_students_who_answered_correctly():
    """S1 and S2 answered Q0 correctly, so their grades are unchanged."""
    a = _drop_setup()
    a.adjust_question_grade(qarg=0, treatment='drop')
    np.testing.assert_allclose(a.final_grades[1], 100.0, atol=TOL)
    np.testing.assert_allclose(a.final_grades[2],  80.0, atol=TOL)


def test_adjust_drop_does_not_modify_original_grades():
    """drop treatment must not modify grades, only final_grades."""
    a = _drop_setup()
    a.adjust_question_grade(qarg=0, treatment='drop')
    np.testing.assert_allclose(a.grades, [80.0, 100.0, 80.0], atol=TOL)


# ===========================================================================
# 6c. adjust_grade – single-student adjustments
# ===========================================================================

def test_adjust_grade_sets_direct_grade_by_arg():
    """adjust_grade(arg=n, grade=v) must set final_grades[n] to v exactly."""
    a = Assessment("A", 1, [60.0, 80.0, 100.0])
    a.adjust_grade(arg=1, grade=95.0)
    np.testing.assert_allclose(a.final_grades, [60.0, 95.0, 100.0], atol=TOL)


def test_adjust_grade_does_not_modify_original_grades():
    """adjust_grade() must only change final_grades."""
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
    np.testing.assert_allclose(a.final_grades, [60.0, 99.0], atol=TOL)


def test_adjust_grade_raises_for_unknown_student():
    """Searching for a student who isn't enrolled must raise ValueError."""
    a = Assessment("A", 1, [60.0])
    a.add_students(["Alice"], ["Smith"], ["001"], ["alice@t.com"])
    with pytest.raises(ValueError, match="No student found"):
        a.adjust_grade(firstname="Zed", grade=99.0)


def test_adjust_grade_raises_for_ambiguous_student():
    """A search that matches more than one student must raise ValueError."""
    a = Assessment("A", 1, [60.0, 80.0])
    a.add_students(["Alice", "Alice"], ["Smith", "Jones"], ["001", "002"],
                   ["a1@t.com", "a2@t.com"])
    with pytest.raises(ValueError, match="Multiple students found"):
        a.adjust_grade(firstname="Alice", grade=99.0)


def test_adjust_grade_bonus_applies_only_to_target_student():
    """Bonus for student 0 only: 60 × 5/4 = 75; student 1 stays at 40."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_grade(arg=0, qarg=0, treatment='bonus')
    np.testing.assert_allclose(a.final_grades, [75.0, 40.0], atol=TOL)


def test_adjust_grade_drop_applies_only_to_target_student():
    """Drop Q0 for student 0 only (scored 0 on it): 4/4 = 100.
    Student 1 also scored 0 on Q0 but is not targeted, so stays at 80."""
    scores = np.array([[0, 1, 1, 1, 1],
                       [0, 1, 1, 1, 1]], dtype=float)
    a = Assessment("A", 1, [80.0, 80.0], scores=scores)
    a.adjust_grade(arg=0, qarg=0, treatment='drop')
    np.testing.assert_allclose(a.final_grades, [100.0, 80.0], atol=TOL)


def test_adjust_grade_caps_bonus_result_at_100():
    """A bonus rescaling that exceeds 100 must be clamped to 100."""
    a = Assessment("A", 1, [100.0], scores=np.ones((1, 5)))
    a.adjust_grade(arg=0, qarg=0, treatment='bonus')   # 100 × 5/4 = 125 → 100
    np.testing.assert_allclose(a.final_grades, [100.0], atol=TOL)


# ===========================================================================
# 6d. adjust_grades – bulk direct grade assignment
# ===========================================================================

def test_adjust_grades_by_args_replaces_final_grades():
    """adjust_grades(args=..., grades=...) sets each listed student's final grade."""
    a = Assessment("A", 1, [60.0, 80.0, 70.0])
    a.adjust_grades(args=[0, 1, 2], grades=[85.0, 75.0, 65.0])
    np.testing.assert_allclose(a.final_grades, [85.0, 75.0, 65.0], atol=TOL)


def test_adjust_grades_by_name_replaces_only_listed_students():
    """Students can be identified by name; unlisted students are untouched."""
    a = Assessment("A", 1, [60.0, 80.0, 70.0])
    a.add_students(["Ann", "Ben", "Cal"], ["A", "B", "C"], ["1", "2", "3"],
                   ["a@t.com", "b@t.com", "c@t.com"])
    a.adjust_grades(firstnames=["Cal", "Ann"], grades=[99.0, 11.0])
    np.testing.assert_allclose(a.final_grades, [11.0, 80.0, 99.0], atol=TOL)


def test_adjust_grades_does_not_modify_original_grades():
    """adjust_grades() must only change final_grades."""
    original = [60.0, 80.0, 70.0]
    a = Assessment("A", 1, original)
    a.adjust_grades(args=[0, 1, 2], grades=[85.0, 75.0, 65.0])
    np.testing.assert_allclose(a.grades, original, atol=TOL)


# ===========================================================================
# 7. reset
# ===========================================================================

def test_reset_restores_final_grades_to_original_after_bonus():
    """reset() must restore final_grades to the original grades."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    assert not np.allclose(a.final_grades, [60.0, 40.0])   # adjustment happened
    a.reset()
    np.testing.assert_allclose(a.final_grades, [60.0, 40.0], atol=TOL)


def test_reset_restores_final_grades_to_original_after_drop():
    """reset() must work equally after a drop adjustment."""
    a = _drop_setup()
    a.adjust_question_grade(qarg=0, treatment='drop')
    a.reset()
    np.testing.assert_allclose(a.final_grades, [80.0, 100.0, 80.0], atol=TOL)


def test_reset_restores_nqs():
    """reset() must restore every student's question count to nq, so a second
    adjustment starts from scratch rather than compounding."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    a.reset()
    np.testing.assert_allclose(a.nqs, [5.0, 5.0], atol=TOL)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    np.testing.assert_allclose(a.final_grades, [75.0, 50.0], atol=TOL)


def test_reset_does_not_affect_grades():
    """reset() must only restore final_grades; grades itself must be unchanged."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    a.reset()
    np.testing.assert_allclose(a.grades, [60.0, 40.0], atol=TOL)


def test_reset_updates_mean_to_reflect_restored_grades():
    """After reset(), mean must equal the mean of the original grades."""
    a = Assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    a.adjust_question_grade(qarg=0, treatment='bonus')
    a.reset()
    np.testing.assert_allclose(a.mean, 50.0, atol=TOL)


# ===========================================================================
# 8. Course sync – course.grades reflects assessment adjustments
# ===========================================================================

def test_course_grades_synced_after_direct_final_grades_modification():
    """Directly modifying assessment.final_grades and re-running calc_grades must
    update course.grades for that student (Course.calc_grade resyncs from the
    assessments at the start of each calculation)."""
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    course.calc_grades(scheme)
    np.testing.assert_allclose(course.grades[0, 0], 80.0, atol=TOL)

    course.assessments[0].final_grades[0] = 90.0
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.grades[0, 0],    90.0, atol=TOL)
    np.testing.assert_allclose(course.final_grades[0], 90.0, atol=TOL)


def test_course_grades_synced_after_adjust_method():
    """Adjusting an assessment and re-running calc_grades must carry the adjusted
    final_grades through to course.grades and course.final_grades.

    2 students, grades [60, 40], 5 questions, bonus Q0 → [75, 50].
    """
    course = pyc.Course("TEST")
    course.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                        ["s0@t.com", "s1@t.com"])
    course.add_assessment("A", 1, [60.0, 40.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades, [60.0, 40.0], atol=TOL)

    course.assessments[0].add_grades(scores=SCORES_60_40)
    course.assessments[0].adjust_question_grade(qarg=0, treatment='bonus')
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.grades[:, 0],    [75.0, 50.0], atol=TOL)
    np.testing.assert_allclose(course.final_grades,    [75.0, 50.0], atol=TOL)


def test_course_grades_synced_after_reset():
    """After an adjustment followed by reset(), re-running calc_grades must
    give the original grades."""
    course = pyc.Course("TEST")
    course.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                        ["s0@t.com", "s1@t.com"])
    course.add_assessment("A", 1, [60.0, 40.0], scores=SCORES_60_40)
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    course.assessments[0].adjust_question_grade(qarg=0, treatment='bonus')
    course.assessments[0].reset()
    course.calc_grades(scheme)
    np.testing.assert_allclose(course.final_grades, [60.0, 40.0], atol=TOL)


def test_course_grades_sync_with_multiple_assessments():
    """Adjusting one of two assessments must only change its column of
    course.grades.

    A1 = [60, 40] with bonus Q0 → [75, 50].  A2 = [70, 90] unchanged.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0", "F1"], ["L0", "L1"], ["0", "1"],
                        ["s0@t.com", "s1@t.com"])
    course.add_assessment("A", 1, [60.0, 40.0])
    course.add_assessment("A", 2, [70.0, 90.0])
    scheme = pyc.GradingScheme(["A"], weights=[100.0])

    course.assessments[0].add_grades(scores=SCORES_60_40)
    course.assessments[0].adjust_question_grade(qarg=0, treatment='bonus')
    course.calc_grades(scheme)

    np.testing.assert_allclose(course.grades[:, 0], [75.0, 50.0], atol=TOL)
    np.testing.assert_allclose(course.grades[:, 1], [70.0, 90.0], atol=TOL)
