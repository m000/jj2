## Filters

### `ternary(true_value='true', false_value='false', none_value=None)`

Choose a value by the truth of the input, as Ansible's `ternary` filter does.

``` jinja2
gzip {{ compress | ternary("on", "off") }};
PermitRootLogin {{ allow_root | ternary("yes", "no") }}
enabled = {{ feature | ternary }}
log_level = {{ debug | ternary(7, 3) }}
worker_processes {{ big_host | ternary(8, "auto") }};
"retries": {{ flaky | ternary(5, 0) | tojson }}
```

The two values can have any type, also mixed: numbers, strings, lists, `none`.
They keep their type, which matters with `tojson`: `retries` above gives `5`,
not `"5"`. The input can be any value; `0`, an empty string and an empty list
count as false. Without arguments, it gives `true` or `false`. With
`none_value`, a `None` input gives `none_value` instead of `false_value`. An
inline condition does the same: `{{ "on" if compress else "off" }}`.

### `sh_dquote`

Quote a value for the shell in double quotes, so that `$VAR` and `${VAR}` still
expand. Use it for values that refer to shell variables, such as paths in a
config file:

``` jinja2
export GOPATH={{ path.golang_workspace | sh_dquote }}
```

With `"golang_workspace": "$HOME/go"`, this gives `export GOPATH="$HOME/go"`.

The filter escapes `"`, `\`, the backtick, and a `$` that does not start a
variable name or `${`, such as `$(...)`. The text inside `${...}` reaches the
shell unchanged, so use the filter only for values that you trust. For values
that must stay literal, use `sh_quote`, which quotes with single quotes.

### `env(varname, default=None)`

Use an environment variable's value inside your template.

This filter is available even when your data source is something other that the
environment.

Example:

``` jinja2
User: {{ user_login }}
Pass: {{ "USER_PASSWORD"|env }}
```

You can provide the default value:

``` jinja2
Pass: {{ "USER_PASSWORD"|env("-none-") }}
```

For your convenience, it's also available as a function:

``` jinja2
User: {{ user_login }}
Pass: {{ env("USER_PASSWORD") }}
```

Notice that there must be quotes around the environment variable name
