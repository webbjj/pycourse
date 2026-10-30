Building a Course
=================

The :class:`~pycourse.courses.Course` object is the central container for
everything pycourse does.  This page covers how to create a course, register
students, and attach assessments.

Creating a Course
-----------------

.. code-block:: python

   import pycourse as pyc

   course = pyc.Course("PHYS 1000")

Adding Students
---------------

Students can be added one at a time or in bulk.

.. code-block:: python

   # One at a time
   course.add_student("Jane", "Smith", "100001", "jsmith@university.ca")

   # In bulk
   course.add_students(
       ["Jane",  "Alice"],
       ["Smith", "Jones"],
       ["100001", "100002"],
       ["jsmith@university.ca", "ajones@university.ca"],
   )

Adding Assessments
------------------

Each assessment requires a category name, a number within that category,
and a list of grades (one per student, in the same order as the student roster).

.. code-block:: python

   course.add_assessment("Midterm", 1, [78.5, 85.0])
   course.add_assessment("Lab",     1, [90.0, 88.0])
   course.add_assessment("Lab",     2, [70.0, 95.0])

Loading from a Gradebook File
------------------------------

*Coming soon* — see :func:`~pycourse.inputs.load_gradebook`.

Student Lookup
--------------

Students are retrieved internally by the ``_student_search`` method, which
accepts any combination of ``firstname``, ``lastname``, ``i_d``, or ``email``.
You rarely need to call it directly; adjustment and output functions accept the
same keyword arguments.
