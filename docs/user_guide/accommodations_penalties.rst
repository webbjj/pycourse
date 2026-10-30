Accommodations and Penalties
============================

Accommodations
--------------

An :class:`~pycourse.accommodations.Accommodation` records a formal academic
accommodation for a student — for example, extended time or a deferred
assessment.

.. code-block:: python

   import pycourse as pyc

   acc = pyc.Accommodation(
       firstname="Jane",
       lastname="Smith",
       i_d="100001",
       email="jsmith@university.ca",
   )
   course.add_accommodation(acc)

*Full parameter reference:* :class:`~pycourse.accommodations.Accommodation`.

Penalties
---------

A :class:`~pycourse.penalties.Penalty` defines a grade deduction rule — for
example, a late-submission penalty.

.. code-block:: python

   penalty = pyc.Penalty(...)
   course.add_penalty(penalty)

Penalties are applied automatically during grade calculation.  The helper
functions :func:`~pycourse.penalties.penalty_calc` and
:func:`~pycourse.penalties.final_penalty_calc` are available for manual use.

*Full parameter reference:* :class:`~pycourse.penalties.Penalty`.
