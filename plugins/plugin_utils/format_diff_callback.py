import re
import shlex
import shutil
import subprocess
import tempfile

from ansible.plugins.callback import CallbackBase
from ansible.utils.display import Display

display = Display()

ANSI_REGEX = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


class FormatDiffCallback(CallbackBase):
    def _get_diff(self, difflist: dict | list[dict]) -> str:
        """
        your CallbackModule must extend the unity.general.format_diff documentation fragment
        """
        normal_diff = super()._get_diff(difflist)
        formatter = self.get_option("diff_formatter")
        if formatter.lower() == "none":
            return normal_diff
        formatter_argv = shlex.split(formatter)
        if shutil.which(formatter_argv[0]) is None:
            display.warning(f"diff formatter {formatter_argv[0]!r} not found")
            return normal_diff
        timeout_s = self.get_option("diff_formatter_timeout_s")
        argv = ["timeout", "-v", "--kill-after=1s", f"{timeout_s}s"] + formatter_argv
        monochrome_diff = re.sub(ANSI_REGEX, "", normal_diff)
        # Popen.communicate() and subprocess.run() were having deadlock issues
        with (
            tempfile.TemporaryFile(mode="w+") as tmp_in,
            tempfile.TemporaryFile(mode="w+") as tmp_out,
        ):
            tmp_in.write(monochrome_diff)
            tmp_in.seek(0)
            with subprocess.Popen(
                argv,
                shell=False,
                text=True,
                stdin=tmp_in,
                stdout=tmp_out,
                stderr=subprocess.STDOUT,
            ) as formatter_proc:
                formatter_proc.wait()
                tmp_out.seek(0)
                output = tmp_out.read()
                if formatter_proc.returncode != 0:
                    display.warning(
                        f"diff formatter {argv} returned nonzero exit code {formatter_proc.returncode}\ninput={monochrome_diff!r}\n{output=}"
                    )
                    return normal_diff
                return output.strip()
