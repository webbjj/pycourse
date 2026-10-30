Outputs and Reports
===================

pycourse can export grades and breakdowns to CSV, Excel, and the terminal.

Grade CSV
---------

:func:`~pycourse.outputs.output` writes one row per student to a CSV file.

.. code-block:: python

   import pycourse as pyc

   pyc.output(course, filename="final_grades.csv", lettergrade=True)

Key options:

* ``identifier`` — column used to identify students (``'i_d'``, ``'email'``, etc.)
* ``assessments`` — include per-assessment grades
* ``categories`` — include per-category grades
* ``weights`` — include the weights used for each student
* ``lettergrade`` — append a letter-grade column
* ``roundup`` / ``roundto50`` — rounding rules before letter-grade conversion

Course Breakdown (CSV)
----------------------

:func:`~pycourse.outputs.course_breakdown_csv` produces a detailed per-student
breakdown with assessment grades, category grades, weights, and the final grade.

.. code-block:: python

   pyc.course_breakdown_csv(course, filename="breakdown.csv")

Course Breakdown (Excel)
------------------------

:func:`~pycourse.outputs.course_breakdown_excel` produces the same breakdown as
a formatted Excel workbook.

.. code-block:: python

   pyc.course_breakdown_excel(course, filename="breakdown.xlsx")

Per-Student Reports
-------------------

Three functions print a human-readable breakdown for a single student.
Each accepts the student's ``firstname``, ``lastname``, ``i_d``, ``email``,
or ``arg`` (array index) to locate them.

.. code-block:: python

   # Show grades per assessment
   pyc.assessment_breakdown(course, i_d="100001")

   # Show full grade breakdown including weights
   pyc.grade_breakdown(course, i_d="100001")

   # Format a petition-style report
   pyc.petition(course, i_d="100001")
