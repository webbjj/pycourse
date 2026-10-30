Analysis
========

pycourse includes several analysis utilities for understanding grade
distributions and assessment difficulty.

Descriptive Statistics
----------------------

:func:`~pycourse.analysis.analyze` prints summary statistics (mean, std,
quartiles) for a course or a specific assessment.

.. code-block:: python

   import pycourse as pyc

   # Whole course
   pyc.analyze(course)

   # One assessment category
   pyc.analyze(course, category="Midterm")

   # One specific assessment
   pyc.analyze(course, category="Lab", num=2)

Grade Distribution
------------------

:func:`~pycourse.analysis.grade_distribution` plots a histogram of grades.

.. code-block:: python

   pyc.grade_distribution(course.final_grades, grade_name="Final Grade")

Correlation Between Assessments
--------------------------------

:func:`~pycourse.analysis.compare` plots and fits a polynomial relationship
between two assessments — useful for identifying which early assessments are
most predictive of final performance.

.. code-block:: python

   pyc.compare(
       course,
       xcat="Midterm", xnum=1,
       ycat="Final",   ynum=1,
       npoly=1,
   )

Per-Question Statistics
-----------------------

After loading per-question submission data with
:meth:`~pycourse.assessments.Assessment.add_submissions`, each
:class:`~pycourse.assessments.Assessment` object exposes:

* ``qmeans`` — mean score per question (%)
* ``qstds`` — std per question (%)
* ``rates`` — response-option selection rates
* ``qdiffs`` — question difficulty index

Visualise question difficulty with
:meth:`~pycourse.assessments.Assessment.question_difficulties` and response
distributions with
:meth:`~pycourse.assessments.Assessment.question_distributions`.
