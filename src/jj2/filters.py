"""Additional Jinja2 filters"""

import os
from shlex import quote as sh_quote
from shutil import which

from jinja2 import pass_context


def env(varname, default=None):
    """Use an environment variable's value inside your template.

    This filter is available even when your data source is something other that the environment.

    Example:

    ```jinja2
    User: {{ user_login }}
    Pass: {{ "USER_PASSWORD"|env }}
    ```

    You can provide the default value:

    ```jinja2
    Pass: {{ "USER_PASSWORD"|env("-none-") }}
    ```

    For your convenience, it's also available as a function:

    ```jinja2
    User: {{ user_login }}
    Pass: {{ env("USER_PASSWORD") }}
    ```

    Notice that there must be quotes around the environment variable name
    """
    if default is None:
        # Raise KeyError when not provided
        return os.environ[varname]

    # With the default, there's never an error
    return os.getenv(varname, default)


def ternary(value, true_value='true', false_value='false', none_value=None):
    """Choose a value by the truth of the input, as Ansible's ternary filter does.

    ```jinja2
    gzip {{ compress|ternary("on", "off") }};
    enabled = {{ feature|ternary }}
    ```

    Without arguments, gives `true` or `false`. With `none_value`, a `None` input gives
    `none_value` instead of `false_value`.
    """
    if value is None and none_value is not None:
        return none_value
    return true_value if value else false_value


def align_suffix(text, delim, column=None, spaces_after_delim=1):
    """Align the suffixes of lines in text, starting from the specified delim.

    Example: XXX
    """
    s = ''

    if column is None or column == 'auto':
        column = max(line.find(delim) for line in text.splitlines())
    elif column == 'previous':
        column = align_suffix.column_previous

    for line in text.splitlines():
        before, found, after = line.partition(delim)
        if not found:
            # no delimiter occurs
            s += before.rstrip() + os.linesep
        elif before.strip() == '':
            # no content before delimiter - leave as-is
            s += before + delim + after + os.linesep
        else:
            # align
            s += (
                before.rstrip().ljust(column)
                + delim
                + spaces_after_delim * ' '
                + after.strip()
                + os.linesep
            )

    align_suffix.column_previous = column
    return s


align_suffix.column_previous = None


@pass_context
def ctxlookup(context, key):
    """Lookup the value of a key in the template context."""
    v = context
    try:
        for k in key.split('.'):
            v = v[k]
        return v
    except KeyError:
        return context.environment.undefined(name=key)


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


# Filters to be loaded
EXTRA_FILTERS = {
    'sh_quote': sh_quote,
    'sh_which': which,
    # NB: These filters work on strings. Path would change some values: 'a/' -> 'a'.
    'sh_expand': lambda s: os.path.expandvars(os.path.expanduser(s)),  # noqa: PTH111
    'sh_expanduser': os.path.expanduser,
    'sh_expandvars': os.path.expandvars,
    'sh_realpath': os.path.realpath,
    'sh_opt': sh_opt,
    'sh_optq': sh_optq,
    'ternary': ternary,
    'env': env,
    'align_suffix': align_suffix,
    'ctxlookup': ctxlookup,
}
