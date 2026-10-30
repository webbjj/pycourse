"""Tests for pycourse.inputs – loading a gradebook CSV and a setup JSON file.

load_gradebook(course, gradefilename, classfilename) reads:

  gradebook CSV – one row per student; a header row naming the student columns
                  ("First name", "Last name", "ID number", "Email address") and
                  one column per assessment.
  setup JSON    – either the older flat form, where the whole file maps
                  gradebook column names to [category, num, duedate, postdate],
                  or the sectioned form with optional "course", "students" and
                  "assessments" blocks.  Missing blocks fall back to defaults.

Sections
--------
1. _header_matches       – whole-name matching inside longer headers
2. Flat setup file      – students, grades and assessment details loaded
3. Sectioned setup file – course, students and assessments blocks
4. Defaults             – what happens when blocks or settings are missing
5. Column matching errors
6. Grade values         – '-' and blank cells
7. Robustness           – quirks of real exports (quotes, one student, %, bad text)
8. Example data         – the files in examples/
"""
import json
from pathlib import Path

import numpy as np
import pytest

import pycourse as pyc
from pycourse.inputs import load_gradebook, _header_matches
from helpers import TOL


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
#
# Gradebooks in these tests have at least two students: single-student files
# are a separate known limitation (see section 7) and would mask other results.

STUDENT_HEADER = "First name,Last name,ID number,Email address"

# Three students, two quizzes and one assignment.
BASIC_CSV = (
    STUDENT_HEADER + ",Quiz 1,Quiz 2,Assignment 1\n"
    "Ana,Ames,101,ana@t.ca,80,90,70\n"
    "Ben,Bell,102,ben@t.ca,60,-,85\n"
    "Cal,Cole,103,cal@t.ca,100,50,\n"
)

FLAT_SETUP = {
    "Quiz 1":       ["Quiz", "1", "09/08/25", "09/12/25"],
    "Quiz 2":       ["Quiz", "2", "09/15/25", "09/19/25"],
    "Assignment 1": ["Assignment", "1", "09/26/25", "09/27/25"],
}


def write_files(tmp_path, csv_text, setup):
    """Write a gradebook and setup file into tmp_path and return their paths."""
    grade_file = tmp_path / "gradebook.csv"
    setup_file = tmp_path / "setup.json"
    grade_file.write_text(csv_text, encoding="utf-8")
    setup_file.write_text(json.dumps(setup), encoding="utf-8")
    return str(grade_file), str(setup_file)


def load(tmp_path, csv_text=BASIC_CSV, setup=FLAT_SETUP, course=None):
    """Load csv_text and setup into a course (a fresh one by default)."""
    course = course if course is not None else pyc.Course("TEST")
    grade_file, setup_file = write_files(tmp_path, csv_text, setup)
    load_gradebook(course, grade_file, setup_file)
    return course


def column(course, category, num):
    """Grades for one assessment, looked up by category and number."""
    for a in course.assessments:
        if a.category == category and float(a.num) == float(num):
            return a.grades
    raise AssertionError(f"No assessment {category} {num} in course")


# ===========================================================================
# 1. _header_matches
# ===========================================================================

@pytest.mark.parametrize("header, expected", [
    ("Quiz 1",               True),
    ("iClicker Quiz 1",      True),    # longer header containing the name
    ("Quiz 1 (Real)",        True),
    ("Quiz: Quiz 1",         True),
    ("Quiz 10",              False),   # a different quiz
    ("iClicker Quiz 10",     False),
    ("Quiz 1.5",             False),
    ("PreQuiz 1",            False),
    ("Quiz 2",               False),
])
def test__header_matches_whole_names_only(header, expected):
    """'Quiz 1' must match headers that contain it as a whole name, never
    headers where it is part of a longer word or number."""
    assert _header_matches("Quiz 1", header) is expected


def test__header_matches_treats_punctuation_literally():
    """Regex characters in an assessment name must be matched literally."""
    assert _header_matches("Lab (A)", "Lab (A) Total")
    assert not _header_matches("Lab (A)", "Lab A")


# ===========================================================================
# 2. Flat setup file
# ===========================================================================

def test_flat_setup_loads_students(tmp_path):
    """Student details come from the four student columns, in row order."""
    course = load(tmp_path)
    np.testing.assert_array_equal(course.firstnames, ["Ana", "Ben", "Cal"])
    np.testing.assert_array_equal(course.lastnames,  ["Ames", "Bell", "Cole"])
    np.testing.assert_array_equal(course.i_ds,       ["101", "102", "103"])
    np.testing.assert_array_equal(course.emails,     ["ana@t.ca", "ben@t.ca", "cal@t.ca"])


def test_flat_setup_loads_one_assessment_per_entry(tmp_path):
    """Every entry in the setup becomes one assessment."""
    course = load(tmp_path)
    assert len(course.assessments) == 3


def test_flat_setup_loads_grades_from_the_matching_column(tmp_path):
    """Each assessment's grades come from its own column."""
    course = load(tmp_path)
    np.testing.assert_allclose(column(course, "Quiz", 1), [80.0, 60.0, 100.0], atol=TOL)
    np.testing.assert_allclose(column(course, "Assignment", 1), [70.0, 85.0, 0.0], atol=TOL)


def test_flat_setup_sets_category_and_dates(tmp_path):
    """Category, due date and post date are taken from the setup entry."""
    course = load(tmp_path)
    a = course.assessments[0]
    assert a.category == "Quiz"
    assert a.duedate == "09/08/25"
    assert a.postdate == "09/12/25"


def test_assessment_columns_can_appear_in_any_order(tmp_path):
    """The setup order, not the gradebook column order, decides which column
    each assessment uses."""
    csv_text = (STUDENT_HEADER + ",Assignment 1,Quiz 2,Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,70,90,80\n"
                "Ben,Bell,102,ben@t.ca,75,95,85\n")
    course = load(tmp_path, csv_text)
    np.testing.assert_allclose(column(course, "Quiz", 1), [80.0, 85.0], atol=TOL)
    np.testing.assert_allclose(column(course, "Quiz", 2), [90.0, 95.0], atol=TOL)


def test_unlisted_gradebook_columns_are_ignored(tmp_path):
    """Columns not named in the setup (e.g. totals) are not loaded."""
    csv_text = (STUDENT_HEADER + ",Quiz 1,Total Quiz Grade\n"
                "Ana,Ames,101,ana@t.ca,80,80\n"
                "Ben,Bell,102,ben@t.ca,60,60\n")
    course = load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})
    assert len(course.assessments) == 1


def test_quiz_1_does_not_pick_up_quiz_10(tmp_path):
    """With Quiz 1 and Quiz 10 both present, each loads from its own column."""
    csv_text = (STUDENT_HEADER + ",Quiz 1,Quiz 10\n"
                "Ana,Ames,101,ana@t.ca,11,99\n"
                "Ben,Bell,102,ben@t.ca,12,98\n")
    setup = {"Quiz 1": ["Quiz", "1", None, None], "Quiz 10": ["Quiz", "10", None, None]}
    course = load(tmp_path, csv_text, setup)
    np.testing.assert_allclose(column(course, "Quiz", 1), [11.0, 12.0], atol=TOL)
    np.testing.assert_allclose(column(course, "Quiz", 10), [99.0, 98.0], atol=TOL)


def test_header_with_byte_order_mark_still_matches(tmp_path):
    """Excel/eClass exports often start with an invisible BOM; the
    'First name' column must still be found."""
    course = load(tmp_path, "﻿" + BASIC_CSV)
    np.testing.assert_array_equal(course.firstnames, ["Ana", "Ben", "Cal"])


def test_assessment_numbers_are_numeric(tmp_path):
    """Assessment numbers given as strings in the setup ("1") must be stored
    as numbers, so they compare equal to the numbers used elsewhere
    (e.g. add_penalty(num=1))."""
    course = load(tmp_path)
    assert course.assessments[0].num == 1


def test_penalty_by_number_applies_to_loaded_assessment(tmp_path):
    """A penalty given with num=1 must apply to an assessment loaded from a
    setup file that writes the number as "1"."""
    course = load(tmp_path)
    scheme = pyc.GradingScheme(["Quiz", "Assignment"], weights=[50.0, 50.0])
    course.calc_grades(scheme)
    before = course.final_grades[0]

    course.add_penalty(i_d="101", category="Quiz", num=1, reduction=-20)
    course.calc_grades(scheme)
    assert course.final_grades[0] < before


# ===========================================================================
# 3. Sectioned setup file
# ===========================================================================

def test_assessments_block_is_used(tmp_path):
    """With an "assessments" block, only that block describes assessments."""
    course = load(tmp_path, setup={"assessments": FLAT_SETUP})
    assert len(course.assessments) == 3
    np.testing.assert_allclose(column(course, "Quiz", 1), [80.0, 60.0, 100.0], atol=TOL)


def test_course_block_sets_course_details(tmp_path):
    """The course block sets name, code, semester and year."""
    setup = {"course": {"name": "Life Beyond Earth", "code": "NATS1880",
                        "semester": "Fall", "year": 2025},
             "assessments": FLAT_SETUP}
    course = load(tmp_path, setup=setup)
    assert course.name == "Life Beyond Earth"
    assert course.code == "NATS1880"
    assert course.semester == "Fall"
    assert course.year == 2025


def test_students_block_renames_student_columns(tmp_path):
    """The students block says which header holds each student field."""
    csv_text = ("Given,Family,Student ID,E-mail,Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,80\n"
                "Ben,Bell,102,ben@t.ca,60\n")
    setup = {"students": {"firstname": ["Given"], "lastname": ["Family"],
                          "i_d": ["Student ID"], "email": ["E-mail"]},
             "assessments": {"Quiz 1": ["Quiz", "1", None, None]}}
    course = load(tmp_path, csv_text, setup)
    np.testing.assert_array_equal(course.firstnames, ["Ana", "Ben"])
    np.testing.assert_array_equal(course.i_ds, ["101", "102"])
    np.testing.assert_array_equal(course.emails, ["ana@t.ca", "ben@t.ca"])


def test_students_block_order_does_not_matter(tmp_path):
    """Fields listed in a different order in the students block must still
    go to the right place (email to emails, not to first names)."""
    setup = {"students": {"email": ["Email address"], "i_d": ["ID number"],
                          "lastname": ["Last name"], "firstname": ["First name"]},
             "assessments": FLAT_SETUP}
    course = load(tmp_path, setup=setup)
    np.testing.assert_array_equal(course.firstnames, ["Ana", "Ben", "Cal"])
    np.testing.assert_array_equal(course.emails, ["ana@t.ca", "ben@t.ca", "cal@t.ca"])


def test_students_block_accepts_alternative_header_names(tmp_path):
    """A list of names means "whichever of these the gradebook uses", so one
    setup works with exports that label the ID column differently."""
    setup = {"students": {"firstname": ["First name"], "lastname": ["Last name"],
                          "i_d": ["ID number", "Student ID"],
                          "email": ["Email address"]},
             "assessments": FLAT_SETUP}
    course = load(tmp_path, setup=setup)
    np.testing.assert_array_equal(course.i_ds, ["101", "102", "103"])


# ===========================================================================
# 4. Defaults
# ===========================================================================

def test_course_details_unchanged_without_course_block(tmp_path):
    """Without a course block, the course keeps the details it was created with."""
    course = pyc.Course("PHYS 1000", code="P1000", semester="Winter", year=2026)
    load(tmp_path, course=course)
    assert course.name == "PHYS 1000"
    assert course.code == "P1000"
    assert course.semester == "Winter"
    assert course.year == 2026


def test_partial_course_block_keeps_other_details(tmp_path):
    """A course block giving only some details changes just those; the rest
    keep the course's existing values."""
    course = pyc.Course("PHYS 1000", code="P1000", semester="Winter", year=2026)
    load(tmp_path, setup={"course": {"year": 2027}, "assessments": FLAT_SETUP},
         course=course)
    assert course.year == 2027
    assert course.name == "PHYS 1000"
    assert course.code == "P1000"


def test_default_student_columns_used_without_students_block(tmp_path):
    """Without a students block, the standard eClass/Moodle headers are used."""
    course = load(tmp_path, setup={"assessments": FLAT_SETUP})
    np.testing.assert_array_equal(course.lastnames, ["Ames", "Bell", "Cole"])


def test_partial_students_block_uses_defaults_for_the_rest(tmp_path):
    """A students block giving only some fields uses the defaults for the others."""
    csv_text = ("First name,Last name,Student ID,Email address,Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,80\n"
                "Ben,Bell,102,ben@t.ca,60\n")
    setup = {"students": {"i_d": ["Student ID"]},
             "assessments": {"Quiz 1": ["Quiz", "1", None, None]}}
    course = load(tmp_path, csv_text, setup)
    np.testing.assert_array_equal(course.firstnames, ["Ana", "Ben"])
    np.testing.assert_array_equal(course.i_ds, ["101", "102"])


# ===========================================================================
# 5. Column matching errors
# ===========================================================================

def test_missing_assessment_column_raises(tmp_path):
    """An assessment named in the setup but absent from the gradebook must raise,
    naming the assessment."""
    setup = dict(FLAT_SETUP, **{"Quiz 3": ["Quiz", "3", None, None]})
    with pytest.raises(ValueError, match='"Quiz 3" matched 0'):
        load(tmp_path, setup=setup)


def test_ambiguous_assessment_column_raises(tmp_path):
    """A name matching more than one column must raise rather than pick one."""
    csv_text = (STUDENT_HEADER + ",Quiz 1,Total Quiz 1 Grade\n"
                "Ana,Ames,101,ana@t.ca,80,80\n"
                "Ben,Bell,102,ben@t.ca,60,60\n")
    with pytest.raises(ValueError, match='"Quiz 1" matched 2'):
        load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})


def test_missing_student_column_raises(tmp_path):
    """A gradebook without one of the student columns must raise."""
    csv_text = ("First name,Last name,Email address,Quiz 1\n"
                "Ana,Ames,ana@t.ca,80\n"
                "Ben,Bell,ben@t.ca,60\n")
    with pytest.raises(ValueError, match="ID number"):
        load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})


def test_failed_match_adds_no_assessments(tmp_path):
    """If an assessment can't be matched, the course must not be left holding
    some of the assessments.  (Matching should finish before loading starts.)"""
    course = pyc.Course("TEST")
    setup = {"Quiz 1": ["Quiz", "1", None, None], "Quiz 9": ["Quiz", "9", None, None]}
    grade_file, setup_file = write_files(tmp_path, BASIC_CSV, setup)
    with pytest.raises(ValueError):
        load_gradebook(course, grade_file, setup_file)
    assert len(course.assessments) == 0


# ===========================================================================
# 6. Grade values
# ===========================================================================

def test_dash_grade_becomes_zero(tmp_path):
    """'-' (no grade recorded in eClass/Moodle) is loaded as 0."""
    course = load(tmp_path)
    assert column(course, "Quiz", 2)[1] == 0.0


def test_blank_grade_becomes_zero(tmp_path):
    """An empty cell is loaded as 0."""
    course = load(tmp_path)
    assert column(course, "Assignment", 1)[2] == 0.0


def test_decimal_grades_are_preserved(tmp_path):
    """Grades with decimals load exactly."""
    csv_text = (STUDENT_HEADER + ",Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,91.67\n"
                "Ben,Bell,102,ben@t.ca,18.57432125\n")
    course = load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})
    np.testing.assert_allclose(column(course, "Quiz", 1), [91.67, 18.57432125], atol=TOL)


# ===========================================================================
# 7. Robustness – quirks of real gradebook exports
# ===========================================================================

def test_quoted_name_containing_comma(tmp_path):
    """Exports quote fields with commas, e.g. "Smith, Jr."."""
    csv_text = (STUDENT_HEADER + ",Quiz 1\n"
                'Ana,"Ames, Jr.",101,ana@t.ca,80\n'
                "Ben,Bell,102,ben@t.ca,60\n")
    course = load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})
    np.testing.assert_array_equal(course.lastnames, ["Ames, Jr.", "Bell"])


def test_single_student_gradebook(tmp_path):
    """A gradebook with only one student must load."""
    csv_text = STUDENT_HEADER + ",Quiz 1\nAna,Ames,101,ana@t.ca,80\n"
    course = load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})
    np.testing.assert_allclose(column(course, "Quiz", 1), [80.0], atol=TOL)


def test_percentage_grades(tmp_path):
    """Some exports write grades as percentages, e.g. '85.00 %'."""
    csv_text = (STUDENT_HEADER + ",Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,85.00 %\n"
                "Ben,Bell,102,ben@t.ca,60 %\n")
    course = load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})
    np.testing.assert_allclose(column(course, "Quiz", 1), [85.0, 60.0], atol=TOL)


def test_unrecognised_grade_text_raises(tmp_path):
    """Text that isn't a grade, '-' or blank (e.g. 'absent') should raise
    rather than quietly become 0."""
    csv_text = (STUDENT_HEADER + ",Quiz 1\n"
                "Ana,Ames,101,ana@t.ca,absent\n"
                "Ben,Bell,102,ben@t.ca,60\n")
    with pytest.raises(ValueError):
        load(tmp_path, csv_text, {"Quiz 1": ["Quiz", "1", None, None]})


# ===========================================================================
# 8. Example data
# ===========================================================================

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.mark.skipif(not (EXAMPLES / "test_gradebook.csv").exists(),
                    reason="examples/ not available")
def test_example_gradebook_loads():
    """The example gradebook and setup load completely: 188 students and one
    assessment per setup entry, each with one grade per student."""
    course = pyc.Course("EXAMPLE")
    load_gradebook(course, str(EXAMPLES / "test_gradebook.csv"),
                   str(EXAMPLES / "test_setup.json"))
    with open(EXAMPLES / "test_setup.json", encoding="utf-8-sig") as f:
        setup = json.load(f)
    # Count assessments in either the sectioned or the older flat format.
    n_setup = len(setup.get("assessments", setup))

    assert len(course.firstnames) == 188
    assert len(course.assessments) == n_setup
    assert all(len(a.grades) == 188 for a in course.assessments)
