import re

from ansible.errors import AnsibleActionFail, AnsibleError
from ansible.plugins.action import ActionBase
from ansible.plugins.loader import lookup_loader
from ansible.utils.display import Display

display = Display()

ARGUMENT_SPEC = dict(
    item_name=dict(type="str", required=True),
    attachment_filename=dict(type="str", required=True),
    collection_id=dict(type="str", required=False),
    enable_logging=dict(type="bool", required=False, default=False),
    dest=dict(type="str", required=True),
    owner=dict(type="str", required=True),
    group=dict(type="str", required=True),
    mode=dict(type="str", required=True),
)


class ActionModule(ActionBase):
    """
    see the stub module for documentation / options
    """

    def run(self, tmp=None, task_vars=None):
        _, params = self.validate_argument_spec(argument_spec=ARGUMENT_SPEC)
        if not re.fullmatch(r"0[0-7]{3}", params["mode"]):
            raise AnsibleActionFail('mode is not valid! example: "0755"')
        lookup_kwargs = {
            k: v
            for k, v in params.items()
            if k in ["item_name", "attachment_filename", "collection_id"]
        }
        lookup = lookup_loader.get(
            "unity.general.bitwarden_attachment_download",
            loader=self._loader,
            templar=self._templar,
        )
        try:
            lookup_result = lookup.run([], **lookup_kwargs)
        except AnsibleError as e:
            raise AnsibleActionFail(
                f"bitwarden_attachment_download({lookup_kwargs!r}) failed: {e!s}"
            ) from e
        display.v(
            f"bitwarden_copy_attachment: bitwarden_attachment_download result: {lookup_result!r}"
        )
        if len(lookup_result) != 1:
            raise AnsibleActionFail(
                f"expected lookup to return one value, but it returned {len(lookup_result)}"
            )
        attachment_download_path = lookup_result[0]

        copy_task = self._task.copy()
        del copy_task.args
        copy_task.args = {
            k: v
            for k, v in params.items()
            if k not in ["item_name", "attachment_filename", "collection_id", "enable_logging"]
        }
        copy_task.args["src"] = attachment_download_path
        copy_action_plugin = self._shared_loader_obj.action_loader.get(
            "unity.copy_multi_diff.copy",
            task=copy_task,
            connection=self._connection,
            play_context=self._play_context,
            loader=self._loader,
            templar=self._templar,
            shared_loader_obj=self._shared_loader_obj,
        )
        result = copy_action_plugin.run(task_vars=task_vars)
        if not params["enable_logging"]:
            result["_ansible_no_log"] = True
        return result
