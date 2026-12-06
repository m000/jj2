"""Choosing between values."""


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


FILTERS = {
    'ternary': ternary,
}
