"""Shell: quoting, paths and command lines."""

import os
import re
from shlex import quote as sh_quote
from shutil import which

# NB: In double quotes, the shell still treats ", \, ` and $ specially. A $ is kept
#   only before a name or {, so that $VAR and ${VAR} expand; before anything else,
#   such as $(...) or $$, it is escaped.
SH_DQUOTE_SPECIAL = re.compile(r'["\\`]|\$(?![A-Za-z_{])')


def sh_dquote(value):
    """Quote value for the shell in double quotes, so that $VAR still expands.

    Use it for values that refer to shell variables, such as paths from a config
    file: `{{ "$HOME/go"|sh_dquote }}` gives `"$HOME/go"`. Use sh_quote for values
    that must stay literal.
    """
    return '"' + SH_DQUOTE_SPECIAL.sub(lambda m: '\\' + m.group(), str(value)) + '"'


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
    'sh_dquote': sh_dquote,
    'sh_which': which,
    # NB: These filters work on strings. Path would change some values: 'a/' -> 'a'.
    'sh_expand': lambda s: os.path.expandvars(os.path.expanduser(s)),  # noqa: PTH111
    'sh_expanduser': os.path.expanduser,
    'sh_expandvars': os.path.expandvars,
    'sh_realpath': os.path.realpath,
    'sh_opt': sh_opt,
    'sh_optq': sh_optq,
}
