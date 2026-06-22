"""Tests for GradingScheme construction and property storage.

GradingScheme is the configuration object that drives all grade calculations.
These tests verify that every constructor argument is stored correctly and that
the convenience forms (scalar vs. per-category array) produce equivalent results.

Sections
--------
1. Default weights (weights=None)
2. Explicit weights
3. ndrops – scalar and per-category forms
4. nmisses – scalar and per-category forms
5. reweighting – scalar and per-category forms
6. Subschemes (add_subscheme)
"""
import numpy as np
import pytest
import pycourse as pyc
from helpers import TOL


# ===========================================================================
# 1. Default weights
# ===========================================================================

def test_default_weights_are_equal():
    """When weights=None, every category receives 100 / n_categories percent.

    This is the "equal-weight" default that instructors get when they don't
    specify weights explicitly.
    """
    for n in [1, 2, 3, 5]:
        cats = [str(i) for i in range(n)]
        scheme = pyc.GradingScheme(cats)   # weights=None triggers the default
        for cat in cats:
            # Each category's weight must be exactly 100/n (not just approximately).
            np.testing.assert_allclose(scheme.weights[cat], 100.0 / n, atol=TOL)


# ===========================================================================
# 2. Explicit weights
# ===========================================================================

def test_explicit_weights_stored_correctly():
    """Weights passed as a list must be accessible by category name."""
    scheme = pyc.GradingScheme(["A", "B", "C"], weights=[50.0, 30.0, 20.0])
    np.testing.assert_allclose(scheme.weights["A"], 50.0, atol=TOL)
    np.testing.assert_allclose(scheme.weights["B"], 30.0, atol=TOL)
    np.testing.assert_allclose(scheme.weights["C"], 20.0, atol=TOL)


# ===========================================================================
# 3. ndrops
# ===========================================================================

def test_scalar_ndrops_applied_to_all_categories():
    """A scalar ndrops value must be broadcast to every category."""
    scheme = pyc.GradingScheme(["X", "Y", "Z"], ndrops=2)
    for cat in ["X", "Y", "Z"]:
        # All three categories should have the same ndrops=2.
        assert scheme.ndrops[cat] == 2


def test_per_category_ndrops_array():
    """A list of ndrops values must be assigned in category-declaration order."""
    scheme = pyc.GradingScheme(["A", "B", "C"], ndrops=[1, 2, 0])
    assert scheme.ndrops["A"] == 1   # first  category → first element
    assert scheme.ndrops["B"] == 2   # second category → second element
    assert scheme.ndrops["C"] == 0   # third  category → third element


def test_scalar_and_array_ndrops_are_equivalent():
    """ndrops=1 must produce the same result as ndrops=[1, 1]."""
    cats = ["A", "B"]
    s1 = pyc.GradingScheme(cats, ndrops=1)       # scalar form
    s2 = pyc.GradingScheme(cats, ndrops=[1, 1])  # explicit array form
    for cat in cats:
        assert s1.ndrops[cat] == s2.ndrops[cat]


# ===========================================================================
# 4. nmisses
# ===========================================================================

def test_scalar_nmisses_applied_to_all_categories():
    """A scalar nmisses value must be broadcast to every category."""
    scheme = pyc.GradingScheme(["P", "Q"], nmisses=3)
    for cat in ["P", "Q"]:
        assert scheme.nmisses[cat] == 3


def test_per_category_nmisses_array():
    """Per-category nmisses must be assigned in category-declaration order."""
    scheme = pyc.GradingScheme(["A", "B"], nmisses=[0, 2])
    assert scheme.nmisses["A"] == 0   # cat A: no excused misses
    assert scheme.nmisses["B"] == 2   # cat B: up to 2 zeros can be excused


def test_scalar_and_array_nmisses_are_equivalent():
    """nmisses=2 must equal nmisses=[2, 2] for a two-category scheme."""
    cats = ["A", "B"]
    s1 = pyc.GradingScheme(cats, nmisses=2)       # scalar
    s2 = pyc.GradingScheme(cats, nmisses=[2, 2])  # explicit array
    for cat in cats:
        assert s1.nmisses[cat] == s2.nmisses[cat]


# ===========================================================================
# 5. reweighting
# ===========================================================================

def test_scalar_reweighting_applied_to_all_categories():
    """A single reweighting string must be broadcast to every category."""
    for mode in ["internal", "external"]:
        scheme = pyc.GradingScheme(["A", "B"], reweighting=mode)
        for cat in ["A", "B"]:
            # Both categories must have the same reweighting mode.
            assert scheme.reweighting[cat] == mode


def test_per_category_reweighting_list():
    """Different reweighting modes can be assigned per category."""
    scheme = pyc.GradingScheme(["A", "B"],
                                reweighting=["internal", "external"])
    assert scheme.reweighting["A"] == "internal"
    assert scheme.reweighting["B"] == "external"


# ===========================================================================
# 6. Subschemes
# ===========================================================================

def test_add_subscheme_sets_flag_and_weights():
    """add_subscheme must mark the category's subscheme flag True and store
    the provided weight array.  Unmodified categories must stay False."""
    scheme = pyc.GradingScheme(["A", "B"], weights=[60.0, 40.0])
    scheme.add_subscheme("A", [30.0, 20.0, 10.0], optimize=False)

    # Category A now has a subscheme; category B does not.
    assert scheme.subscheme["A"] == True
    assert scheme.subscheme["B"] == False   # must remain unmodified

    # The subweights must be stored exactly as provided.
    np.testing.assert_allclose(scheme.subweights["A"], [30.0, 20.0, 10.0], atol=TOL)
    # optimize=False means weights are assigned in declaration order.
    assert scheme.optimize["A"] == False


def test_add_subscheme_optimize_flag():
    """When optimize=True, the optimizer assigns the highest weight to the
    highest grade (see test_subschemes.py for the grade-calculation verification)."""
    scheme = pyc.GradingScheme(["A"], weights=[100.0])
    scheme.add_subscheme("A", [60.0, 40.0], optimize=True)
    # Only the flag is checked here; the actual grade effect is in test_subschemes.py.
    assert scheme.optimize["A"] == True
