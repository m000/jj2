"""Customization from Python files: --filters, --tests, --customize."""

import pytest

from helpers import cases


@pytest.fixture
def render(jj2, resources, tmp_path):
    """Render a template string with one option that loads a Python file."""
    (tmp_path / 'data.json').write_text('{"a": "1"}')

    def run(option, resource, template):
        (tmp_path / 'template.j2').write_text(template)
        # The option comes before the positionals, where it must not take them.
        return jj2(option, str(resources / resource), 'template.j2', 'data.json').stdout

    return run


def test_filters(render):
    assert render('--filters', 'custom_filters.py', '{{ a|parentheses }}') == '(1)'


@pytest.mark.parametrize(
    'options',
    cases(
        comma_list=['--filters', '{a},{b}'],
        repeated=['--filters', '{a}', '--filters', '{b}'],
        equals_sign=['--filters={a}', '--filters={b}'],
    ),
)
def test_filters_several_files(jj2, resources, tmp_path, options):
    """Several filter files: as a comma-separated list, or with the option repeated."""
    (tmp_path / 'brackets.py').write_text("def brackets(t):\n    return '[' + t + ']'\n")
    (tmp_path / 'template.j2').write_text('{{ a|parentheses|brackets }}')
    (tmp_path / 'data.json').write_text('{"a": "1"}')
    files = {'a': resources / 'custom_filters.py', 'b': tmp_path / 'brackets.py'}
    options = [option.format(**files) for option in options]
    assert jj2(*options, 'template.j2', 'data.json').stdout == '[(1)]'


def test_tests(render):
    template = '{% if a|int is custom_odd %}odd{% endif %}'
    assert render('--tests', 'custom_tests.py', template) == 'odd'


@pytest.mark.parametrize(
    ('template', 'expected'),
    # The ids are hook names, so they keep their `_`.
    cases(
        {
            'j2_environment_params': ('<% if 1 %>1<% else %>2<% endif %>', '1'),
            'j2_environment': ('<< my_function("hey") >>', 'my function says "hey"'),
            'alter_context': ('<< ADD >>', '127'),
            'extra_filters': ('<< ADD|parentheses >>', '(127)'),
            'extra_tests': ('<% if ADD|int is custom_odd %>odd<% endif %>', 'odd'),
        }
    ),
)
def test_customize(render, template, expected):
    assert render('--customize', 'customize.py', template) == expected


def test_customize_without_hooks(render):
    """A file without hooks keeps the default behaviour."""
    assert render('--customize', 'custom_filters.py', '{% if 1 %}{{ a }}{% endif %}') == '1'
