# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

import os
import sys

sys.path.insert(0, os.path.abspath(".."))


# -- Project information -----------------------------------------------------

project = "lruheap"
copyright = "2020–2026, Ryan Febriansyah"
author = "Ryan Febriansyah"


# -- General configuration ---------------------------------------------------

extensions = [
    "sphinx.ext.autodoc",
]

templates_path = ["_templates"]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]


# -- Options for HTML output -------------------------------------------------

html_theme = "shibuya"
html_title = "lruheap"

html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_js_files = [("lru-visualizer.js", {"defer": "defer"})]

html_theme_options = {
    "accent_color": "red",
    "color_mode": "auto",
    "github_url": "https://github.com/sodrooome/lru-cache",
    "nav_links": [
        {"title": "Guide", "url": "guides"},
        {"title": "Usage", "url": "usage"},
        {"title": "Examples", "url": "example"},
        {"title": "API", "url": "references"},
        {"title": "Releases", "url": "releases"},
    ],
}
