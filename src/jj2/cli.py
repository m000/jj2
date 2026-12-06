import argparse
import logging
import os
import signal
import sys
import traceback
from functools import reduce
from pathlib import Path

import jinja2
import jinja2.loaders
import jinja2.meta

from . import __version__, builtins, parsers
from .context import dict_squash
from .customize import CustomizationModule
from .defaults import CONTEXT_FORMATS
from .errors import error_message
from .render import Jinja2TemplateRenderer, load_python_file

# available log levels, adjusted with -v at command line
LOGLEVELS = [logging.ERROR, logging.WARNING, logging.INFO, logging.DEBUG]

# format to use for logging
LOGFORMAT = '%(levelname)s: %(message)s'

# Printed after the traceback of an exception that jj2 does not know.
UNEXPECTED_ERROR = (
    'jj2: unexpected error. If the traceback above does not point to your own code '
    '(--filters, --tests, --customize), this is a bug in jj2: please report it, with '
    'the traceback, at https://github.com/m000/jj2/issues'
)


def comma_list(value):
    """Splits an option value at commas: 'a.py,b.py' -> ['a.py', 'b.py']."""
    return [item for item in value.split(',') if item]


def render_command(argv):
    """Pure render command
    :param argv: Command-line arguments
    :type argv: list
    :return: Rendered template
    :rtype: basestring
    """
    parser = argparse.ArgumentParser(
        prog='jj2',
        description='Renders Jinja2 templates from the command line.',
        epilog='',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p_input = parser.add_argument_group('input options')
    p_output = parser.add_argument_group('output options')
    p_custom = parser.add_argument_group('customization options')

    ### optional arguments ##########################################
    parser.add_argument(
        '-V',
        '--version',
        action='version',
        version=f'jj2 {__version__}, Jinja2 {jinja2.__version__}',
    )
    parser.add_argument('-v', '--verbose', action='count', default=0, help='Increase verbosity.')
    ### input options ###############################################
    p_input.add_argument('template', help='Template file to process.')
    p_input.add_argument(
        '-T',
        '--template-dir',
        action='append',
        default=[],
        metavar='DIR',
        dest='template_dirs',
        help='Look for included templates in DIR, before the directory of the template. '
        'Repeat the option for more directories, in order.',
    )
    p_input.add_argument(
        'data',
        nargs='+',
        default=[],
        type=parsers.InputDataType(),
        help='Input data specification: [<dest>=]<source>[:<format>]. '
        'Multiple sources in different formats can be specified. '
        'They are squashed into one context, from left to right. '
        '<source> is a file, or - or nothing for stdin. '
        '<format> overrides the format given by the file extension. '
        '<dest> puts the data under a key, or a dotted key path (app.host=host.yaml).',
    )
    p_input.add_argument(
        '-U',
        '--undefined',
        default='strict',
        dest='undefined',
        choices=Jinja2TemplateRenderer.UNDEFINED,
        help='What Jinja2 does with undefined variables.',
    )
    p_input.add_argument(
        '-I', '--ignore-missing', action='store_true', help='Ignore any missing data files.'
    )
    p_input.add_argument(
        '-f',
        '--fallback-format',
        default='ini',
        choices=CONTEXT_FORMATS,
        help='Specify fallback data format. '
        'Used for data with no specified format and no appropriate extension.',
    )
    ### output options ##############################################
    p_output.add_argument(
        '-o', metavar='outfile', dest='output_file', help='Output to a file instead of stdout.'
    )
    p_output.add_argument(
        '--no-compact',
        action='store_true',
        dest='no_compact',
        help='Do not compact space around Jinja2 blocks.',
    )
    ### customization ###############################################
    # NB: Each option takes one argument, a comma-separated list, so that it never
    #   takes the template and data that follow it. action='extend' collects the
    #   lists of repeated options into one list.
    p_custom.add_argument(
        '--filters',
        type=comma_list,
        action='extend',
        default=[],
        metavar='python-file[,...]',
        dest='filters',
        help='Load the top-level functions of Python files as Jinja2 filters. '
        'Give a comma-separated list, or repeat the option.',
    )
    p_custom.add_argument(
        '--tests',
        type=comma_list,
        action='extend',
        default=[],
        metavar='python-file[,...]',
        dest='tests',
        help='Load the top-level functions of Python files as Jinja2 tests. '
        'Give a comma-separated list, or repeat the option.',
    )
    p_custom.add_argument(
        '--customize',
        default=None,
        metavar='python-file',
        dest='customize',
        help='Load custom jj2 behavior from a Python file.',
    )

    args = parser.parse_args(argv[1:])
    # NB: stdin can be read only once. A second data spec would read an empty stream,
    #   which gives a confusing error, or for YAML, no data and no error.
    if sum(d.reads_stdin for d in args.data) > 1:
        parser.error('stdin (-) can be used only once')
    logging.basicConfig(format=LOGFORMAT, level=LOGLEVELS[min(args.verbose, len(LOGLEVELS) - 1)])
    logging.debug('PARSED_ARGS render_command: %s', args)

    # Customization
    if args.customize is not None:
        customize = CustomizationModule(load_python_file(args.customize, 'customize-module'))
    else:
        customize = CustomizationModule(None)

    # Read data based on specs.
    data = [
        d.parse(
            ignore_missing=args.ignore_missing,
            fallback_format=CONTEXT_FORMATS[args.fallback_format],
        )
        for d in args.data
    ]

    # Squash data into a single context.
    context = reduce(dict_squash, data, {})

    # Apply final customizations.
    context = customize.alter_context(context)

    # Renderer
    renderer = Jinja2TemplateRenderer(
        args.template,
        args.template_dirs,
        args.undefined,
        args.no_compact,
        j2_env_params=customize.j2_environment_params(),
    )
    customize.j2_environment(renderer._env)  # pylint: disable=protected-access

    # Filters, Tests
    renderer.register_filters(builtins.FILTERS)
    renderer.register_tests(builtins.TESTS)
    for fname in args.filters:
        renderer.import_filters(fname)
    for fname in args.tests:
        renderer.import_tests(fname)

    renderer.register_filters(customize.extra_filters())
    renderer.register_tests(customize.extra_tests())
    result = renderer.render(args.template, context)

    # -o
    if args.output_file:
        Path(args.output_file).write_text(result.decode('utf-8'), encoding='utf-8')
        return b''

    # Finish
    return result


def write_stdout(output):
    """Writes the output to stdout, and returns the exit code."""
    outstream = getattr(sys.stdout, 'buffer', sys.stdout)
    try:
        outstream.write(output)
        outstream.flush()
    except BrokenPipeError:
        # NB: The reader closed the pipe, as `head` does. Python flushes stdout again
        #   on exit, which would fail and print an error, so stdout is pointed to
        #   /dev/null first. The exit code is the one a shell shows for SIGPIPE.
        #   See: https://docs.python.org/3/library/signal.html#note-on-sigpipe
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 128 + signal.SIGPIPE
    return 0


def exit_by_sigint():
    """Ends jj2 by SIGINT, as an uncaught KeyboardInterrupt would, but quietly."""
    # NB: A shell stops a script or a loop on Ctrl-C only if the command was ended by
    #   SIGINT. An exit code of 130 tells the shell that the command handled Ctrl-C
    #   itself, and the loop goes on. So the default handler is restored and the
    #   signal sent again. On Windows, os.kill() ends the process with any signal,
    #   so 130 is returned there.
    #   See: https://www.cons.org/cracauer/sigint.html
    if sys.platform != 'win32':
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        os.kill(os.getpid(), signal.SIGINT)
    return 128 + signal.SIGINT  # pragma: nocover


def render():
    """CLI entry point for rendering templates."""
    # NB: argparse ends the run with SystemExit for -h, --version (code 0) and
    #   usage errors (code 2). It is not caught, so the code reaches the shell.
    try:
        output = render_command(sys.argv)
    except KeyboardInterrupt:
        return exit_by_sigint()
    except Exception as e:
        if (message := error_message(e)) is None:
            traceback.print_exc()
            print(UNEXPECTED_ERROR, file=sys.stderr)
            return 1
        logging.debug('Traceback of the error:', exc_info=True)
        print(f'jj2: error: {message}', file=sys.stderr)
        return 1
    try:
        return write_stdout(output)
    except KeyboardInterrupt:
        return exit_by_sigint()
