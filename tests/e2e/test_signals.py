"""Ctrl-C and a closed pipe: jj2 ends quietly, as the signal would have ended it."""

import signal
import subprocess
import sys

import pytest

# NB: These tests run jj2 in a child process. In the jj2 fixture, the signal would
#   reach pytest, and the closed pipe needs a real file descriptor.
pytestmark = pytest.mark.skipif(sys.platform == 'win32', reason='POSIX signals')


@pytest.fixture
def files(tmp_path):
    """Data, and a filter that interrupts jj2 as Ctrl-C does."""
    (tmp_path / 'data.json').write_text('{}')
    (tmp_path / 'filters.py').write_text(
        'import signal\n\n\ndef interrupt(value):\n    signal.raise_signal(signal.SIGINT)\n'
    )
    return tmp_path


def start_jj2(files, template, *args):
    (files / 'main.j2').write_text(template)
    return subprocess.Popen(
        [sys.executable, '-m', 'jj2', *args, 'main.j2', 'data.json'],
        cwd=files,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def test_ctrl_c(files):
    """No traceback, and the shell sees SIGINT, so that a script or a loop stops."""
    proc = start_jj2(files, '{{ "x"|interrupt }}', '--filters', 'filters.py')
    stdout, stderr = proc.communicate()
    assert (proc.returncode, stdout, stderr) == (-signal.SIGINT, '', '')


def test_closed_pipe(files):
    """No traceback, and exit code 141 (128 + SIGPIPE), as in `jj2 ... | head -1`."""
    # NB: The output is larger than a pipe buffer, so the write fails also if jj2
    #   writes before the pipe is closed.
    proc = start_jj2(files, '{{ "x\n" * 1000000 }}')
    proc.stdout.close()
    stderr = proc.stderr.read()
    proc.wait()
    assert (proc.returncode, stderr) == (128 + signal.SIGPIPE, '')
