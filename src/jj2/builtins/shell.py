"""Shell: quoting, paths and command lines."""

import os
from shlex import quote as sh_quote
from shutil import which


def sh_opt(text, name, delim=' ', quote=False):
    """Format text as a command line option."""
    if not text:
        return ''
    if quote:
        text = sh_quote(text)
    return f'{name}{delim}{text}'


def sh_optq(text, name, delim=' '):
    """Quote text and format as a command line option."""
    return sh_opt(text, name, delim, quote=True)


FILTERS = {
    'sh_quote': sh_quote,
    'sh_which': which,
    # NB: These filters work on strings. Path would change some values: 'a/' -> 'a'.
    'sh_expand': lambda s: os.path.expandvars(os.path.expanduser(s)),  # noqa: PTH111
    'sh_expanduser': os.path.expanduser,
    'sh_expandvars': os.path.expandvars,
    'sh_realpath': os.path.realpath,
    'sh_opt': sh_opt,
    'sh_optq': sh_optq,
}
