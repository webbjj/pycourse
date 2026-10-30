Grading Schemes
===============

A :class:`~pycourse.schemes.GradingScheme` describes how assessment categories
are weighted to produce a final grade.  pycourse supports flat weighted schemes,
sub-schemes (e.g. "best N of M"), and automatic grade optimisation.

Basic Weighted Scheme
---------------------

Pass a list of category names and a matching list of percentage weights.
Weights must sum to 100 unless the course uses optional assessments.

.. code-block:: python

   import pycourse as pyc

   scheme = pyc.GradingScheme(
       ["Midterm", "Lab", "Final"],
       weights=[25.0, 25.0, 50.0],
   )
   course.calc_grades(scheme)

Per-Category Weights
--------------------

*Coming soon* — individual assessment weighting within a category.

Sub-Schemes
-----------

A sub-scheme selects a subset of assessments within a category — for example,
counting only the best 3 of 5 labs.

.. code-block:: python

   scheme = pyc.GradingScheme(["Lab", "Final"], weights=[40.0, 60.0])
   scheme.add_subscheme("Lab", nbest=3)   # keep best 3 lab grades
   course.calc_grades(scheme)

Grade Optimisation
------------------

When a student could benefit from a different weighting (e.g. final exam
replaces midterm), ``optimize_grade`` finds the scheme that maximises each
student's grade.

.. code-block:: python

   course.optimize_grade(scheme)

Running ``optimize_grade`` instead of ``calc_grades`` tests every valid
scheme combination and selects the best one per student.

Drops and Misses
----------------

*Coming soon* — handling dropped lowest grades and marking absences.

Optional Assessments
--------------------

Mark an assessment optional so students who did not submit are not penalised.

.. code-block:: python

   course.add_assessment("Bonus", 1, [10.0, 0.0], optional=True)
