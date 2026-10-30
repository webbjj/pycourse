pycourse
========

DOCS ARE A WORK IN PROGRESS

**pycourse** is a Python package for managing and analysing course assessments.
It handles grade ingestion, grading scheme calculations, per-student adjustments,
accommodations, penalties, and a variety of output and analysis tools.

.. code-block:: python

   import pycourse as pyc

   course = pyc.Course("PHYS 1000")
   course.add_student("Jane", "Smith", "123456789", "jsmith@university.ca")
   course.add_assessment("Midterm", 1, [78.5])

   scheme = pyc.GradingScheme(["Midterm"], weights=[100.0])
   course.calc_grades(scheme)

----

.. toctree::
   :maxdepth: 1
   :caption: Getting Started

   getting_started

.. toctree::
   :maxdepth: 2
   :caption: User Guide

   user_guide/course_setup
   user_guide/grading_schemes
   user_guide/adjustments
   user_guide/accommodations_penalties
   user_guide/outputs
   user_guide/analysis
   user_guide/io

.. toctree::
   :maxdepth: 1
   :caption: API Reference

   api/index
