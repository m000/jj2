import importlib.util
import inspect
import sys
from pathlib import Path

import jinja2
import jinja2.loaders
import jinja2.meta

from . import filters
from .defaults import JINJA2_ENABLED_EXTENSIONS


def load_python_file(path, name):
    """Load a Python file as a new module, and return the module.

    The module is executed again on each call, also when a module with the
    same name has been loaded before.
    """
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f'Cannot load Python file: {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class TemplateLoader(jinja2.BaseLoader):
    """Loads the main template from its path, and the templates it includes, imports or
    extends from the search path: the template directories, then the directory of the
    main template.
    """

    def __init__(self, main, template_dirs=(), encoding='utf-8'):
        self.main = main
        self.encoding = encoding
        # NB: FileSystemLoader looks up a name in each directory of its search path, in
        #   order, and rejects names that leave the directory (../).
        self.search = jinja2.FileSystemLoader(
            [*template_dirs, Path(main).parent], encoding=encoding
        )

    def get_source(self, environment, template):
        # The main template is the file given, even if a template directory has a file
        # with the same name.
        if template == self.main:
            try:
                contents = Path(template).read_text(encoding=self.encoding)
            except OSError as e:
                raise jinja2.TemplateNotFound(template) from e
            return contents, template, lambda: False
        return self.search.get_source(environment, template)


class Jinja2TemplateRenderer:
    """Template renderer"""

    UNDEFINED = {
        'strict': jinja2.StrictUndefined,  # raises errors for undefined variables
        'normal': jinja2.Undefined,  # can be printed/iterated - error on other operations
        'debug': jinja2.DebugUndefined,  # return the debug info when printed
    }

    def __init__(
        self, template, template_dirs=(), undefined='strict', no_compact=False, j2_env_params=None
    ):
        # Custom env params
        j2_env_params = j2_env_params if j2_env_params is not None else {}
        j2_env_params.setdefault('keep_trailing_newline', True)
        j2_env_params.setdefault('undefined', self.UNDEFINED[undefined])
        j2_env_params.setdefault('trim_blocks', not no_compact)
        j2_env_params.setdefault('lstrip_blocks', not no_compact)
        j2_env_params.setdefault('extensions', JINJA2_ENABLED_EXTENSIONS)
        j2_env_params.setdefault('loader', TemplateLoader(template, template_dirs))

        # Environment
        self._env = jinja2.Environment(**j2_env_params)
        self._env.globals.update({'env': filters.env})

    def register_filters(self, filters):
        self._env.filters.update(filters)

    def register_tests(self, tests):
        self._env.tests.update(tests)

    def import_filters(self, filename):
        self.register_filters(self._import_functions(filename))

    def import_tests(self, filename):
        self.register_tests(self._import_functions(filename))

    def _import_functions(self, filename):
        m = load_python_file(filename, 'imported-funcs')
        return {name: func for name, func in inspect.getmembers(m) if inspect.isfunction(func)}

    def render(self, template_path, context):
        """Render a template
        :param template_path: Path to the template file
        :type template_path: basestring
        :param context: Template data
        :type context: dict
        :return: Rendered template
        :rtype: basestring
        """
        return self._env.get_template(template_path).render(context).encode('utf-8')
