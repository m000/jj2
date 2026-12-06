"""Looking up values in the template context."""

from jinja2 import pass_context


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


FILTERS = {
    'ctxlookup': ctxlookup,
}
