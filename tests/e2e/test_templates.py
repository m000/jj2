"""Template search: the -T directories, then the directory of the main template."""

import pytest

from helpers import EXIT_ERROR, cases


@pytest.fixture
def files(tmp_path):
    """A template in tpl/ that includes part.j2, a library in lib/, and data."""
    (tmp_path / 'tpl').mkdir()
    (tmp_path / 'lib').mkdir()
    (tmp_path / 'more').mkdir()
    (tmp_path / 'data.json').write_text('{}')
    (tmp_path / 'tpl' / 'main.j2').write_text('{% include "part.j2" %}')
    (tmp_path / 'tpl' / 'part.j2').write_text('tpl')
    return tmp_path


def test_template_directory(jj2, files):
    """Includes are found next to the main template, wherever jj2 runs."""
    assert jj2('tpl/main.j2', 'data.json').stdout == 'tpl'


def test_nested_include(jj2, files):
    """An include inside an include is also found in the template directory."""
    (files / 'tpl' / 'part.j2').write_text('{% include "inner.j2" %}')
    (files / 'tpl' / 'inner.j2').write_text('inner')
    assert jj2('tpl/main.j2', 'data.json').stdout == 'inner'


def test_import(jj2, files):
    (files / 'lib' / 'macros.j2').write_text('{% macro hi(n) %}hi {{ n }}{% endmacro %}')
    (files / 'tpl' / 'main.j2').write_text('{% import "macros.j2" as m %}{{ m.hi("x") }}')
    assert jj2('-T', 'lib', 'tpl/main.j2', 'data.json').stdout == 'hi x'


@pytest.mark.parametrize(
    ('options', 'expected'),
    cases(
        library=(['-T', 'lib'], 'lib'),
        long_option=(['--template-dir', 'lib'], 'lib'),
        first_directory_wins=(['-T', 'more', '-T', 'lib'], 'more'),
    ),
)
def test_template_dirs(jj2, files, options, expected):
    """A -T directory comes before the template directory, so it can replace a file."""
    (files / 'lib' / 'part.j2').write_text('lib')
    (files / 'more' / 'part.j2').write_text('more')
    assert jj2(*options, 'tpl/main.j2', 'data.json').stdout == expected


def test_main_template_not_replaced(jj2, files):
    """The main template is the file given, even if a -T directory has its name."""
    (files / 'lib' / 'tpl').mkdir()
    (files / 'lib' / 'tpl' / 'main.j2').write_text('wrong')
    (files / 'lib' / 'main.j2').write_text('wrong')
    assert jj2('-T', 'lib', 'tpl/main.j2', 'data.json').stdout == 'tpl'


def test_current_directory_not_searched(jj2, files):
    """Only -T . adds the current directory."""
    (files / 'top.j2').write_text('top')
    (files / 'tpl' / 'main.j2').write_text('{% include "top.j2" %}')
    result = jj2('tpl/main.j2', 'data.json')
    assert result.exit_code == EXIT_ERROR
    assert 'top.j2: template not found' in result.stderr
    assert jj2('-T', '.', 'tpl/main.j2', 'data.json').stdout == 'top'
