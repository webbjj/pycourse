Getting Started
===============

Installation
------------

Clone the repository and install with pip::

   git clone https://github.com/your-org/pycourse.git
   cd pycourse
   pip install .

Requirements
------------

* Python >= 3.8
* NumPy
* Matplotlib
* openpyxl (for Excel output)

Quick Example
-------------

.. code-block:: python

   import pycourse as pyc

   # 1. Create a course and add students
   course = pyc.Course("PHYS 1000")
   course.add_students(
       ["Jane",  "Alice"],
       ["Smith", "Jones"],
       ["100001", "100002"],
       ["jsmith@university.ca", "ajones@university.ca"],
   )

   # 2. Add assessments with grades
   course.add_assessment("Midterm", 1, [78.5, 85.0])
   course.add_assessment("Final",   1, [72.0, 90.0])

   # 3. Define a grading scheme and calculate
   scheme = pyc.GradingScheme(
       ["Midterm", "Final"],
       weights=[40.0, 60.0],
   )
   course.calc_grades(scheme)

   print(course.final_grades)   # [74.5, 88.0]

Next Steps
----------

* :doc:`user_guide/course_setup` — adding students and assessments in detail
* :doc:`user_guide/grading_schemes` — weighted schemes, sub-schemes, optimization
* :doc:`user_guide/adjustments` — per-student and per-question grade adjustments
