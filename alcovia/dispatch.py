"""One call in, one envelope out.

The envelope, the argument check, the identity check and the response guard all
live here, so no tool has to remember them and none of them can be skipped.
"""

import threading

from . import catalog, errors, permissions, shapes
from .store import Store, default_paths

INTERNAL_ERROR = "internal_error"


class Service:
    def __init__(self, data_dir=None, log_path=None):
        default_data, default_log = default_paths()
        self.store = Store(data_dir or default_data, log_path or default_log)
        self._lock = threading.Lock()

    def tools(self):
        return {"ok": True, "data": {"tools": catalog.listing()}}

    def reset(self):
        with self._lock:
            self.store.reset()
        return {"ok": True, "data": {"reset": True}}

    def call(self, tool_name, payload):
        with self._lock:
            try:
                return self._call(tool_name, payload)
            except errors.ToolError as refusal:
                return {
                    "ok": False,
                    "error": {"code": refusal.code, "message": refusal.message},
                }
            except shapes.ResponseLeak:
                # A response that would carry private data is withheld. This can
                # only happen if a tool builds its output outside shapes.py.
                return {
                    "ok": False,
                    "error": {
                        "code": INTERNAL_ERROR,
                        "message": "The response was withheld because it would have "
                        "carried private data. Nothing was changed.",
                    },
                }

    def _call(self, tool_name, payload):
        spec = catalog.BY_NAME.get(tool_name)
        if spec is None:
            raise errors.not_found(
                f"There is no tool called {tool_name!r}. GET /tools lists the eight tools."
            )
        if not isinstance(payload, dict):
            raise errors.invalid_request("The request body must be a JSON object.")

        args = payload.get("args")
        if args is None:
            args = {}
        if not isinstance(args, dict):
            raise errors.invalid_request("args must be a JSON object.")
        allowed = set(spec["input_schema"]["properties"])
        unexpected = sorted(set(args) - allowed)
        if unexpected:
            raise errors.invalid_request(
                f"{tool_name} does not take {', '.join(unexpected)}. "
                f"It takes: {', '.join(sorted(allowed)) or 'no arguments'}."
            )

        caller = permissions.resolve(self.store, payload.get("caller_id"), payload.get("role"))
        data = spec["handler"](self.store, caller, args)
        shapes.guard(data, self.store.private_values)
        return {"ok": True, "data": data}
