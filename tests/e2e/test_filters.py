"""Built-in filters."""

import json
import subprocess

import pytest

from helpers import EXIT_ERROR, cases


@pytest.fixture
def render(jj2, tmp_path):
    """Render a template string with data from a dict."""

    def run(template, data=None, env=None):
        (tmp_path / 'template.j2').write_text(template)
        (tmp_path / 'data.json').write_text(json.dumps(data or {}))
        return jj2('template.j2', 'data.json', env=env).stdout

    return run


@pytest.mark.parametrize(
    ('value', 'expected'),
    cases(
        plain=('word', 'word'),
        space=('two words', "'two words'"),
        quote=("it's", """'it'"'"'s'"""),
    ),
)
def test_sh_quote(render, value, expected):
    assert render('{{ value|sh_quote }}', {'value': value}) == expected


def test_sh_which(render, tmp_path):
    bin_dir = tmp_path / 'bin'
    bin_dir.mkdir()
    tool = bin_dir / 'mytool'
    tool.write_text('#!/bin/sh\n')
    tool.chmod(0o755)
    template = '{{ "mytool"|sh_which }}|{{ "missing"|sh_which }}'
    assert render(template, env={'PATH': str(bin_dir)}) == f'{tool}|None'


@pytest.mark.parametrize('name', ['docker_link', 'ifelse', 'onoff', 'yesno'])
def test_removed_filter(jj2, tmp_path, name):
    """A removed filter is an error, with its name."""
    (tmp_path / 'template.j2').write_text(f'{{{{ value|{name} }}}}')
    (tmp_path / 'data.json').write_text('{"value": "tcp://172.17.0.5:5432"}')
    result = jj2('template.j2', 'data.json')
    assert result.exit_code == EXIT_ERROR
    assert f"No filter named '{name}'" in result.stderr


@pytest.mark.parametrize(
    ('template', 'expected'),
    cases(
        true=('{{ 1|ternary }}', 'true'),
        false=('{{ 0|ternary }}', 'false'),
        on_off=('{{ 1|ternary("on", "off") }}', 'on'),
        yes_no=('{{ 0|ternary("yes", "no") }}', 'no'),
        none=('{{ none|ternary("yes", "no") }}', 'no'),
        none_value=('{{ none|ternary("yes", "no", "unset") }}', 'unset'),
        any_value=('{{ [1]|ternary([2], [3]) }}', '[2]'),
        number_kept=('{{ 1|ternary(5, "auto")|tojson }}', '5'),
        none_kept=('{{ 0|ternary("x", none)|tojson }}', 'null'),
    ),
)
def test_ternary(render, template, expected):
    assert render(template) == expected


SH_DQUOTE_CASES = cases(
    plain=('abc', '"abc"', 'abc'),
    variable=('$HOME/go', '"$HOME/go"', '/home/test/go'),
    braces=('${HOME}/go', '"${HOME}/go"', '/home/test/go'),
    double_quote=('say "hi"', r'"say \"hi\""', 'say "hi"'),
    backslash=('a\\b', r'"a\\b"', 'a\\b'),
    backtick=('a`date`', r'"a\`date\`"', 'a`date`'),
    command=('$(date)', r'"\$(date)"', '$(date)'),
    lone_dollar=('5$', r'"5\$"', '5$'),
    single_quote=("it's", '"it\'s"', "it's"),
)


@pytest.mark.parametrize(('value', 'quoted', 'expanded'), SH_DQUOTE_CASES)
def test_sh_dquote(render, value, quoted, expanded):
    assert render('{{ value|sh_dquote }}', {'value': value}) == quoted


@pytest.mark.parametrize(('value', 'quoted', 'expanded'), SH_DQUOTE_CASES)
def test_sh_dquote_in_shell(value, quoted, expanded):
    """The shell expands $VAR in the quoted value, and nothing else."""
    result = subprocess.run(
        ['sh', '-c', f'printf %s {quoted}'],
        capture_output=True,
        text=True,
        check=True,
        env={'HOME': '/home/test', 'PATH': '/usr/bin:/bin'},
    )
    assert result.stdout == expanded
