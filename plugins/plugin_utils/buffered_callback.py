import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

from ansible.plugins.callback import CallbackBase
from ansible.utils.display import Display


def capture(func, *args, **kwargs):
    "redirect stdout and stderr to a StringIO and return the contents of that pipe as a string"
    if isinstance(sys.stdout, StringIO):
        # if it's already captured, don't redirect
        func(*args, **kwargs)
        return ""
    buffer = StringIO()
    with redirect_stdout(buffer), redirect_stderr(buffer):
        func(*args, **kwargs)
    buffer.flush()
    buffer.seek(0)
    return buffer.read()


class Display2Buffer:
    """
    overloads the Display class to capture what would be stdout/stderr output into a buffer
    this can't be done with normal inheritance because Display is a Singleton and this can't
    be a Singleton
    """

    def __init__(self):
        self._display = Display()
        self.buffer = ""
        functions_to_capture = [
            # this needs to be manually maintained
            # curl -s https://raw.githubusercontent.com/ansible/ansible/refs/tags/v2.19.15/lib/ansible/utils/display.py | grep '^    def' | sed -E 's/.*def (.*?)\(.*/"\1",/'
            "display",
            "_log",
            "v",
            "vv",
            "vvv",
            "vvvv",
            "vvvvv",
            "vvvvvv",
            "verbose",
            "_verbose_display",
            "_verbose_log",
            "debug",
            "deprecated",
            "_deprecated_with_plugin_info",
            "_deprecated",
            "warning",
            "_warning",
            "system_warning",
            "banner",
            "banner_cowsay",
            "error_as_warning",
            "error",
            "_error",
        ]
        for attr_name in dir(self._display):
            if attr_name.startswith("__"):
                continue
            if callable(getattr(self._display, attr_name)):
                if attr_name in functions_to_capture:
                    self._make_captured_wrapper_function(attr_name)
                else:
                    self._make_wrapper_function(attr_name)
            else:
                self._make_property(attr_name)

    def _make_captured_wrapper_function(self, attr_name):
        def _wrapper_function(*args, **kwargs):
            self.buffer += capture(getattr(self._display, attr_name), *args, **kwargs)

        setattr(self, attr_name, _wrapper_function)

    def _make_wrapper_function(self, attr_name):
        def _wrapper_function(*args, **kwargs):
            return getattr(self._display, attr_name)(*args, **kwargs)

        setattr(self, attr_name, _wrapper_function)

    def _make_property(self, attr_name):
        setattr(
            self.__class__,
            attr_name,
            property(lambda _self: getattr(_self._display, attr_name)),
        )


class BufferedCallback(CallbackBase):
    """
    output is added to an internal buffer rather than printed to stdout/stderr
    be sure to call self.display_buffer()
    """

    def __init__(self):
        super().__init__()
        assert isinstance(self._display, Display)
        self._real_display: Display = self._display
        self._display: Display2Buffer = Display2Buffer()

    def display_buffer(self):
        self._real_display.display(self._display.buffer)
        self._display.buffer = ""
