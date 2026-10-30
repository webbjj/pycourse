Saving and Loading
==================

A :class:`~pycourse.courses.Course` object (including all students, assessments,
grades, and calculated results) can be serialised to disk with Python's
``pickle`` format.

Saving
------

.. code-block:: python

   import pycourse as pyc

   pyc.save(course, filename="phys1000.pkl")

Loading
-------

.. code-block:: python

   course = pyc.load("phys1000.pkl")
   print(course.final_grades)

.. note::

   Pickle files are not portable across Python major versions.  For long-term
   storage, consider exporting grades to CSV with
   :func:`~pycourse.outputs.output` as well.
