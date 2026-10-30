Grade Adjustments
=================

pycourse provides three methods on :class:`~pycourse.assessments.Assessment`
for modifying grades after they have been loaded.  All three operate on
``final_grades`` only — the original ``grades`` array is never changed.

Overview
--------

+-----------------------------+--------------------------------------+
| Method                      | Purpose                              |
+=============================+======================================+
| ``adjust_question_grades``  | Apply bonus/drop to **all** students |
+-----------------------------+--------------------------------------+
| ``adjust_grade``            | Adjust a **single** student          |
+-----------------------------+--------------------------------------+
| ``adjust_grades``           | Bulk-replace grades from an array    |
+-----------------------------+--------------------------------------+

Call ``reset()`` at any time to restore ``final_grades`` to the original values.
Re-run ``course.calc_grades(scheme)`` after any adjustment to propagate the
change through to ``course.final_grades``.

adjust_question_grades
----------------------

Applies a bonus or drop treatment to every student for one or more questions.

.. code-block:: python

   assessment = course.assessments[0]

   # Bonus: treat Q4 as a bonus question (rescales everyone's grade by nq/(nq-1))
   assessment.adjust_question_grades([4], treatment='bonus')

   # Drop: remove Q4 from the denominator for students who scored 0 on it
   assessment.adjust_question_grades([4], treatment='drop')

**Bonus treatment** scales each student's grade by ``nq / (nq - n_dropped)``.
Results are capped at 100.

**Drop treatment** recalculates only the students who scored zero on the
dropped question(s); students who answered correctly are unaffected.

adjust_grade
------------

Adjusts a single student, identified by name, ID, email, or array index.

.. code-block:: python

   # Set a specific grade directly
   assessment.adjust_grade(i_d="100001", grade=85.0)

   # Or apply a question-level adjustment to one student only
   assessment.adjust_grade(arg=0, qargs=[4], treatment='bonus')

adjust_grades
-------------

Replaces ``final_grades`` in bulk from a supplied array.

.. code-block:: python

   new_grades = [82.0, 90.0, 74.5, ...]
   assessment.adjust_grades(new_grades)

Resetting
---------

.. code-block:: python

   assessment.reset()   # final_grades reverts to original grades
   course.calc_grades(scheme)
