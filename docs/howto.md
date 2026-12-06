# How-to recipes

Short recipes for common tasks. Each recipe shows the options side by side.

## Booleans and choices

A boolean in the data often has to become a word in the output: `on` or `off`
for nginx, `yes` or `no` for sshd, `true` or `false` for an ini file. Without a
filter, Jinja writes Python's `True` and `False`.

The examples use this data:

``` json
{"compress": true, "allow_root": false, "debug": true, "big_host": false,
 "replicas": 3, "flaky": true, "use_proxy": false,
 "proxy_url": "http://proxy:3128", "hosts": ["web1", "web2"]}
```

An inline condition chooses between any two values:

``` jinja
gzip {{ "on" if compress else "off" }};
```

The `ternary` filter does the same as a filter, which also works in a chain of
filters:

``` jinja
gzip {{ compress | ternary("on", "off") }};
PermitRootLogin {{ allow_root | ternary("yes", "no") }}
```

Without arguments, `ternary` gives `true` or `false`, for ini files, systemd
units or git configuration:

``` jinja
enabled = {{ compress | ternary }}
```

The two values can be numbers, strings, lists or `none`, also mixed:

``` jinja
log_level = {{ debug | ternary(7, 3) }}
worker_processes {{ big_host | ternary(8, "auto") }};
```

The input does not have to be a boolean. `0`, an empty string and an empty list
count as false, and a comparison gives a boolean:

``` jinja
# {{ replicas }} replica{{ (replicas != 1) | ternary("s", "") }}
```

For JSON or YAML output, use Jinja's `tojson` filter. It writes `true` or
`false`, quotes strings and writes lists. The values of `ternary` keep their
type, so `5` stays a number and `none` becomes `null`:

``` jinja
"compress": {{ compress | tojson }}, "hosts": {{ hosts | tojson }},
"retries": {{ flaky | ternary(5, 0) | tojson }},
"proxy": {{ use_proxy | ternary(proxy_url, none) | tojson }}
```

The result:

```text
gzip on;
PermitRootLogin no
enabled = true
log_level = 7
worker_processes auto;
# 3 replicas
"compress": true, "hosts": ["web1", "web2"],
"retries": 5,
"proxy": null
```

> [!NOTE]
> `tojson` escapes `<`, `>`, `&` and `'` in strings, because it is made for JSON
> inside HTML: `a<b` becomes `"a\u003cb"`. JSON and YAML parsers read the
> escapes correctly, but they look odd in a file that people read.
