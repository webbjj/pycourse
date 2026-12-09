"""Tests for output formatting.

The output layer converts a computed ``Course`` into a CSV file that can be
uploaded to a registrar system.  Two components are tested:

  Conversion helpers (pure functions)
  ─────────────────────────────────────
  letter_maker(grades)   → list of letter-grade strings ('A+', 'B', …)
  gpa_maker(grades)      → list of GPA-point strings ('9', '8', …, '0')
  grade_maker(grades, …) → applies rounding and conversion in sequence:
                             1. roundup=True  → np.ceil each grade
                             2. roundto50=t   → promote grades in [t, 50) to 50
                             3. lettergrade   → call letter_maker
                             4. gpagrade      → call gpa_maker

  CSV writer
  ───────────
  pyc.output(course, …) writes a comma-separated file with one row per student.
  Options tested: header/no-header, multiple identifier columns (firstname,
  lastname, i_d, email), assessment columns, category columns, weight column,
  due/post date columns, subset (write only flagged students), defer (write
  'DFR' for flagged students), roundup, roundto50, and letter grades.

Grade-band boundaries (0-indexed, upper inclusive)
───────────────────────────────────────────────────
  Letter  GPA  Range
  A+       9   [90, 100]
  A        8   [80,  90)
  B+       7   [75,  80)
  B        6   [70,  75)
  C+       5   [65,  70)
  C        4   [60,  65)
  D+       3   [55,  60)
  D        2   [50,  55)
  E        1   [40,  50)
  F        0   [ 0,  40)

Sections
--------
1. letter_maker: all grade-boundary conditions
2. gpa_maker:    all grade-boundary conditions
3. grade_maker:  roundup, roundto50, roundup+roundto50, lettergrade, gpagrade
4. pyc.output:   file content – header, identifiers, assessments, categories,
                 weights, dates, subset, defer, roundup, roundto50, letter grades
"""
import os
import numpy as np
import pytest
import pycourse as pyc
from pycourse.outputs import letter_maker, gpa_maker, grade_maker
import csv

TOL = 1e-6
TMP = "test_output_tmp.csv"   # temporary file cleaned up by the autouse fixture


@pytest.fixture(autouse=True)
def _cleanup():
    """Remove the temp CSV after every test, even on failure."""
    yield
    if os.path.exists(TMP):
        os.remove(TMP)


# ---------------------------------------------------------------------------
# Minimal course fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def simple_course():
    """One assessment, 10 students spanning all letter-grade bands.

    Grades are chosen to fall in the middle of each band so that boundary
    rounding does not affect which letter grade is assigned.
    """
    grades = [95.0, 85.0, 77.5, 72.5, 67.5, 62.5, 57.5, 52.5, 45.0, 20.0]
    n = len(grades)
    course = pyc.Course("TEST", code="TST", semester="Fall", year=2024)
    course.add_students(
        [f"F{i}" for i in range(n)],
        [f"L{i}" for i in range(n)],
        [str(i)  for i in range(n)],
        [f"s{i}@t.com" for i in range(n)],
    )
    course.add_assessment("A", 1, grades)
    course.calc_grades(pyc.GradingScheme(["A"], weights=[100.0]))
    return course


# ===========================================================================
# 1. letter_maker: all boundary conditions
# ===========================================================================

@pytest.mark.parametrize("grade,expected", [
    # A+ band: [90, 100]
    (95.0, "A+"), (90.0, "A+"),
    # A  band: [80, 90)
    (89.9, "A"),  (80.0, "A"),
    # B+ band: [75, 80)
    (79.9, "B+"), (75.0, "B+"),
    # B  band: [70, 75)
    (74.9, "B"),  (70.0, "B"),
    # C+ band: [65, 70)
    (69.9, "C+"), (65.0, "C+"),
    # C  band: [60, 65)
    (64.9, "C"),  (60.0, "C"),
    # D+ band: [55, 60)
    (59.9, "D+"), (55.0, "D+"),
    # D  band: [50, 55)
    (54.9, "D"),  (50.0, "D"),
    # E  band: [40, 50)
    (49.9, "E"),  (40.0, "E"),
    # F  band: [0, 40)
    (39.9, "F"),  (0.0,  "F"),
])
def test_letter_maker_boundaries(grade, expected):
    """letter_maker must assign the correct letter grade at every band boundary."""
    assert letter_maker([grade])[0] == expected


# ===========================================================================
# 2. gpa_maker: all boundary conditions
# ===========================================================================

@pytest.mark.parametrize("grade,expected", [
    # 9-point band: [90, 100]
    (90.0, "9"),
    # 8-point band: [80, 90)
    (89.9, "8"), (80.0, "8"),
    # 7-point band: [75, 80)
    (79.9, "7"), (75.0, "7"),
    # 6-point band: [70, 75)
    (74.9, "6"), (70.0, "6"),
    # 5-point band: [65, 70)
    (69.9, "5"), (65.0, "5"),
    # 4-point band: [60, 65)
    (64.9, "4"), (60.0, "4"),
    # 3-point band: [55, 60)
    (59.9, "3"), (55.0, "3"),
    # 2-point band: [50, 55)
    (54.9, "2"), (50.0, "2"),
    # 1-point band: [40, 50)
    (49.9, "1"), (40.0, "1"),
    # 0-point band: [0, 40)
    (39.9, "0"), (0.0,  "0"),
])
def test_gpa_maker_boundaries(grade, expected):
    """gpa_maker must assign the correct GPA point at every band boundary."""
    assert gpa_maker([grade])[0] == expected


# ===========================================================================
# 3. grade_maker
# ===========================================================================

def test_grade_maker_roundup_produces_ceilings():
    """roundup=True must replace each grade with its ceiling (next integer up).

    0.0 is already an integer and must stay 0.0 (ceil(0.0) == 0).
    99.9 rounds up to 100, which is the course maximum.
    """
    grades = np.array([70.1, 70.5, 70.9, 71.0, 0.0, 99.9])
    out = grade_maker(grades, roundup=True)
    np.testing.assert_allclose(out, [71.0, 71.0, 71.0, 71.0, 0.0, 100.0], atol=TOL)


def test_grade_maker_roundto50_promotes_in_window():
    """roundto50=t must promote grades in [t, 50) to exactly 50.

    Grades outside the window (below t, or already ≥ 50) are unchanged.
    This is used to give borderline students a passing grade.
    """
    grades = np.array([30.0, 45.0, 49.9, 50.0, 50.1, 75.0])
    out = grade_maker(grades, roundto50=40.0)
    assert out[0] == 30.0   # 30 < 40 (threshold) → unchanged
    assert out[1] == 50.0   # 45 in [40, 50) → promoted to 50
    assert out[2] == 50.0   # 49.9 in [40, 50) → promoted to 50
    assert out[3] == 50.0   # exactly 50 → already passing → unchanged
    assert out[4] == 50.1   # 50.1 > 50 → not in window → unchanged
    assert out[5] == 75.0   # well above 50 → unchanged


def test_grade_maker_roundup_then_roundto50():
    """roundup is applied first; then roundto50 acts on the ceiling value.

    44.1 → ceil → 45 → in [45, 50) → 50
    49.0 → ceil → 49 → in [45, 50) → 50
    """
    grades = np.array([44.1, 49.0])
    out = grade_maker(grades, roundup=True, roundto50=45.0)
    assert out[0] == 50.0   # ceil(44.1)=45 → in [45,50) → promoted
    assert out[1] == 50.0   # ceil(49.0)=49 → in [45,50) → promoted


def test_grade_maker_lettergrade_flag():
    """lettergrade=True must convert numeric grades to letter-grade strings."""
    out = grade_maker(np.array([85.0, 45.0]), lettergrade=True)
    assert out[0] == "A"   # 85 falls in [80, 90) → A
    assert out[1] == "E"   # 45 falls in [40, 50) → E


def test_grade_maker_gpagrade_flag():
    """gpagrade=True must convert numeric grades to GPA-point strings."""
    out = grade_maker(np.array([85.0, 45.0]), gpagrade=True)
    assert out[0] == "8"   # 85 falls in [80, 90) → 8
    assert out[1] == "1"   # 45 falls in [40, 50) → 1


# ===========================================================================
# 4. pyc.output: file content
# ===========================================================================

def test_output_without_header_writes_data_rows_only(simple_course):
    """With header=False, the CSV must contain exactly n_students data rows
    and no header row.  Each row has two columns: identifier and grade.
    """
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=False, lettergrade=False)
    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    # Shape: (n_students, 2) — one row per student, two columns.
    assert data.shape == (len(simple_course.firstnames), 2)
    # Second column must match the computed final grades.
    np.testing.assert_allclose(
        data[:, 1].astype(float), simple_course.final_grades, atol=1e-4,
    )


def test_output_header_contains_column_labels(simple_course):
    """With header=True, the first line must name every column."""
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=True)
    with open(TMP) as f:
        header = f.readline().strip()
    # Minimum expected columns for the default output.
    assert "ID"    in header
    assert "Grade" in header


def test_output_multiple_identifiers_all_appear(simple_course):
    """When multiple identifiers are requested, all must appear in the header."""
    pyc.output(simple_course,
               identifier=["firstname", "lastname", "i_d", "email"],
               filename=TMP, header=True)
    with open(TMP) as f:
        header = f.readline()
    # Each identifier type must produce its display name in the header.
    assert "First Name" in header
    assert "Last Name"  in header
    assert "ID"         in header
    assert "Email"      in header


def test_output_assessments_column_matches_stored_grades(simple_course):
    """assessments=True inserts a column for each assessment's raw grade.

    With one assessment, the file has 3 columns: ID, assessment grade, final grade.
    The assessment column must equal course.grades[:, 0].
    """
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=True,
               assessments=True, lettergrade=False)
    data = np.loadtxt(TMP, dtype=str, delimiter=",", skiprows=1)
    assert data.shape[1] == 3   # ID | assess_1 | final
    np.testing.assert_allclose(
        data[:, 1].astype(float),
        simple_course.grades[:, 0], atol=1e-4,
    )


def test_output_categories_column_matches_cat_grades(simple_course):
    """categories=True inserts a column for each category's grade.

    With one category, the file has 3 columns: ID, cat grade, final grade.
    The category column must equal course.final_cat_grades[:, 0].
    """
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=True,
               categories=True, lettergrade=False)
    data = np.loadtxt(TMP, dtype=str, delimiter=",", skiprows=1)
    assert data.shape[1] == 3   # ID | cat_A | final
    np.testing.assert_allclose(
        data[:, 1].astype(float),
        simple_course.final_cat_grades[:, 0], atol=1e-4,
    )


def test_output_weights_column_present_in_header(simple_course):
    """weights=True must add a weight column to the header.

    The exact column name is not mandated, but 'Weight' must appear somewhere
    in the header when the weights option is requested.
    """
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=True,
               assessments=True, weights=True, lettergrade=False)
    with open(TMP) as f:
        header = f.readline()
    assert "Weight" in header


def test_output_duedates_and_postdates_written():
    """duedates=True and postdates=True must include the date strings in the rows.

    This test uses a single-student course so the exact row content is easy
    to verify without positional parsing.
    """
    course = pyc.Course("TEST")
    course.add_student("F0", "L0", "0", "s@t.com")
    course.add_assessment("A", 1, [80.0],
                           duedate="2024-01-01", postdate="2024-01-08")
    course.calc_grades(pyc.GradingScheme(["A"], weights=[100.0]))

    pyc.output(course, identifier="i_d", filename=TMP, header=True,
               assessments=True, duedates=True, postdates=True)

    with open(TMP) as f:
        header = f.readline()
        row    = f.readline()
    # Column labels must appear in the header.
    assert "Due Date"   in header
    assert "Post Date"  in header
    # The actual date strings must appear in the data row.
    assert "2024-01-01" in row
    assert "2024-01-08" in row


def test_output_subset_writes_only_flagged_students(simple_course):
    """subset=mask must write only the students where mask is True.

    We flag students at index 0 and 3, then confirm exactly those two IDs
    appear in the output and no others.
    """
    n = len(simple_course.firstnames)
    subset = np.zeros(n, dtype=bool)
    subset[0] = True
    subset[3] = True

    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=False, subset=subset, lettergrade=False)

    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    assert len(data) == 2   # only 2 students were flagged
    written_ids = set(data[:, 0])
    assert simple_course.i_ds[0] in written_ids   # flagged → present
    assert simple_course.i_ds[3] in written_ids   # flagged → present
    assert simple_course.i_ds[1] not in written_ids  # not flagged → absent


def test_output_defer_writes_dfr_for_flagged_students(simple_course):
    """defer=mask must replace the grade with 'DFR' for flagged students.

    Student 2 is deferred; students 0, 1, 3 must still show numeric grades.
    """
    n = len(simple_course.firstnames)
    defer = np.zeros(n, dtype=bool)
    defer[2] = True

    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=False, defer=defer, lettergrade=False)

    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    # Deferred student's grade column must be the sentinel 'DFR'.
    assert data[2, 1] == "DFR"
    # Non-deferred students must still have parseable numeric grades.
    for i in [0, 1, 3]:
        float(data[i, 1])  # raises ValueError if not a number


def test_output_roundup_produces_integer_grades(simple_course):
    """roundup=True must ceil every grade so all output values are whole numbers.

    We check that every value in the grade column is an integer (i.e., x % 1 == 0).
    """
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=False, roundup=True, lettergrade=False)
    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    for row in data:
        assert float(row[1]) % 1 == 0.0   # ceil always produces a whole number


def test_output_roundto50_promotes_low_grades():
    """roundto50=t must promote grades in [t, 50) to 50 in the written file.

    Four students: 40, 49.9, 50, 80.
    With roundto50=40: 40 → 50, 49.9 → 50, 50 → unchanged, 80 → unchanged.
    """
    course = pyc.Course("TEST")
    course.add_students(["F0","F1","F2","F3"],
                        ["L0","L1","L2","L3"],
                        ["0","1","2","3"],
                        ["a@t.com","b@t.com","c@t.com","d@t.com"])
    course.add_assessment("A", 1, [40.0, 49.9, 50.0, 80.0])
    course.calc_grades(pyc.GradingScheme(["A"], weights=[100.0]))

    pyc.output(course, identifier="i_d",
               filename=TMP, header=False, roundto50=40.0, lettergrade=False)

    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    out = data[:, 1].astype(float)
    assert out[0] == 50.0   # 40 in [40, 50) → promoted
    assert out[1] == 50.0   # 49.9 in [40, 50) → promoted
    assert out[2] == 50.0   # exactly 50 → already passing → unchanged
    assert out[3] == 80.0   # above 50 → unchanged


def test_output_letter_grades_match_expected(simple_course):
    """lettergrade=True must write letter grades in the grade column.

    The simple_course fixture has 10 students at grades that span all 10
    letter-grade bands, so one student per band is covered.
    """
    expected = ["A+", "A", "B+", "B", "C+", "C", "D+", "D", "E", "F"]
    pyc.output(simple_course, identifier="i_d",
               filename=TMP, header=False, lettergrade=True)
    data = np.loadtxt(TMP, dtype=str, delimiter=",")
    for i, exp in enumerate(expected):
        assert data[i, 1] == exp, f"Student {i}: expected {exp}, got {data[i,1]}"


def test_output_gpa_grade_maker_spans_all_bands():
    """grade_maker with gpagrade=True must return correct GPA strings for all bands.

    Uses the same 10-grade set as simple_course (one per band) and calls
    grade_maker directly (not via pyc.output) to verify the helper in isolation.
    """
    grades = np.array([95.0, 85.0, 77.5, 72.5, 67.5, 62.5, 57.5, 52.5, 45.0, 20.0])
    expected_gpa =    ["9",  "8",  "7",  "6",  "5",  "4",  "3",  "2",  "1",  "0"]
    out = grade_maker(grades, gpagrade=True)
    for i, exp in enumerate(expected_gpa):
        assert out[i] == exp, f"grade={grades[i]}: expected GPA={exp}, got {out[i]}"

# ===========================================================================
# 5. CSV quoting – values containing commas or quotes
# ===========================================================================
#
# A CSV value containing a comma must be wrapped in double quotes
# ("Ames, Jr."), and a double quote inside a value must be doubled
# ("O""Neil").  Otherwise the value is read back as several cells and every
# later column in that row shifts, e.g. the ID lands under "Grade".

AWKWARD_LASTNAMES = ["Ames, Jr.", 'O"Neil', "Cole"]


@pytest.fixture
def awkward_course():
    """Three students whose last names contain a comma, a double quote, or
    nothing unusual; one assessment with known grades."""
    course = pyc.Course("TEST", code="TST", semester="Fall", year=2024)
    course.add_students(["Ana", "Ben", "Cal"], AWKWARD_LASTNAMES,
                        ["101", "102", "103"],
                        ["ana@t.com", "ben@t.com", "cal@t.com"])
    course.add_assessment("A", 1, [80.0, 60.0, 40.0])
    course.calc_grades(pyc.GradingScheme(["A"], weights=[100.0]))
    return course


def _read_csv(filename):
    """Read a CSV file with the standard csv module (as Excel/eClass would)."""
    with open(filename, newline="") as f:
        return list(csv.reader(f))


def test_output_rows_stay_aligned_with_commas_in_names(awkward_course):
    """Every data row must have exactly as many cells as the header row."""
    pyc.output(awkward_course,
               identifier=["firstname", "lastname", "i_d", "email"],
               filename=TMP, header=True, assessments=True)
    rows = _read_csv(TMP)
    header = rows[0]
    for row in rows[1:]:
        assert len(row) == len(header), f"Row {row} doesn't match header {header}"


def test_output_names_with_commas_and_quotes_read_back_intact(awkward_course):
    """Last names, IDs and grades must read back exactly as stored."""
    pyc.output(awkward_course, identifier=["lastname", "i_d"],
               filename=TMP, header=True)
    rows = _read_csv(TMP)[1:]
    assert [r[0] for r in rows] == AWKWARD_LASTNAMES
    assert [r[1] for r in rows] == ["101", "102", "103"]
    np.testing.assert_allclose([float(r[2]) for r in rows], [80.0, 60.0, 40.0], atol=TOL)


def test_course_breakdown_csv_rows_stay_aligned_with_commas_in_names(awkward_course, tmp_path):
    """In the course breakdown, each student row must match the student-table
    header, and names must read back intact."""
    filename = str(tmp_path / "breakdown.csv")
    pyc.course_breakdown(awkward_course, filename=filename)
    rows = _read_csv(filename)

    header_index = next(i for i, r in enumerate(rows) if r and r[0] == "ID")
    header = rows[header_index]
    students = [r for r in rows[header_index + 1:] if r]

    assert len(students) == 3
    for row in students:
        assert len(row) == len(header), f"Row {row} doesn't match header"
    assert [r[1] for r in students] == AWKWARD_LASTNAMES
