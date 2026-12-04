"""Sphinx settings for the Civora documentation."""
import os
import sys

sys.path.insert(0, os.path.abspath("../.."))

project = "Civora"
author = "Muhammad Rehan (UP2601150)"
copyright = "2026, Muhammad Rehan"
extensions = ["sphinx.ext.autodoc", "sphinx.ext.napoleon", "sphinx.ext.viewcode", "myst_parser"]
html_theme = "sphinx_rtd_theme"
suppress_warnings = ["myst.header"]
