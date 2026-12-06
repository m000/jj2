"""Jinja2 extensions enabled by default."""

import pytest

from helpers import EXIT_ERROR, cases


@pytest.fixture
def render(jj2, tmp_path):
    """Render a template string with empty data."""
    (tmp_path / 'data.json').write_text('{}')

    def run(template):
        (tmp_path / 'template.j2').write_text(template)
        return jj2('template.j2', 'data.json')

    return run


@pytest.mark.parametrize(
    ('template', 'expected'),
    cases(
        do=('{% set items = [] %}{% do items.append(1) %}{{ items }}', '[1]'),
        loopcontrols=(
            '{% for i in range(5) %}{% if i == 2 %}{% break %}{% endif %}{{ i }}{% endfor %}',
            '01',
        ),
    ),
)
def test_enabled(render, template, expected):
    assert render(template).stdout == expected


def test_i18n_not_enabled(render):
    """jj2 installs no translations, so the trans tag is not available."""
    result = render('{% trans %}Hello{% endtrans %}')
    assert result.exit_code == EXIT_ERROR
    assert "unknown tag 'trans'" in result.stderr
