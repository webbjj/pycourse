import os
import sys

sys.path.insert(0, os.path.abspath('..'))

# ---------------------------------------------------------------------------
# Project information
# ---------------------------------------------------------------------------
project = 'pycourse'
copyright = '2026, Jeremy Webb'
author = 'Jeremy Webb'
release = '0.0.1'

# ---------------------------------------------------------------------------
# Extensions
# ---------------------------------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',       # pull docstrings automatically
    'sphinx.ext.autosummary',   # generate summary tables
    'sphinx.ext.napoleon',      # Google / NumPy docstring styles
    'sphinx.ext.viewcode',      # add [source] links next to each item
    'sphinx.ext.intersphinx',   # cross-links to numpy / python docs
]

autosummary_generate = True

napoleon_google_docstring = False
napoleon_numpy_docstring = True

intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
    'numpy':  ('https://numpy.org/doc/stable', None),
}

# ---------------------------------------------------------------------------
# HTML output
# ---------------------------------------------------------------------------
html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']
