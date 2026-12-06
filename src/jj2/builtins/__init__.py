"""Filters, tests and globals that jj2 adds to Jinja2.

Each module holds one theme, and defines FILTERS, and TESTS or GLOBALS when it has any.
"""

from . import envvars, lookup, shell, text, values

MODULES = (shell, envvars, values, text, lookup)

FILTERS = {name: func for m in MODULES for name, func in getattr(m, 'FILTERS', {}).items()}
TESTS = {name: func for m in MODULES for name, func in getattr(m, 'TESTS', {}).items()}
GLOBALS = {name: func for m in MODULES for name, func in getattr(m, 'GLOBALS', {}).items()}
