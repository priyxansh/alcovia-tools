"""The dataset, held in memory, plus the action log.

One store per process. Reads come from memory; the three action tools mutate it
so that a change is visible to the next call. `reset()` puts the original files
back and empties the log, which is what POST /reset does.
"""

import json
import os
from datetime import datetime

from . import normalize

DATA_FILES = (
    "students",
    "parents",
    "coaches",
    "roadmaps",
    "sessions",
    "progress_logs",
    "faqs",
    "meta",
)


class Store:
    def __init__(self, data_dir, log_path):
        self.data_dir = data_dir
        self.log_path = log_path
        self.reset()

    # -- loading ---------------------------------------------------------

    def _read(self, name):
        with open(os.path.join(self.data_dir, f"{name}.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def reset(self):
        students = self._read("students")
        parents = self._read("parents")
        coaches = self._read("coaches")
        roadmaps = self._read("roadmaps")
        sessions = self._read("sessions")
        progress = self._read("progress_logs")
        self.faqs = self._read("faqs")
        meta = self._read("meta")

        self.students = students
        self.students_by_id = {row["student_id"]: row for row in students}
        self.parents_by_id = {row["parent_id"]: row for row in parents}
        self.coaches_by_id = {row["coach_id"]: row for row in coaches}
        self.roadmaps_by_id = {row["student_id"]: row for row in roadmaps}

        # S057 is in the file twice. Same session, so it is one session.
        self.sessions = []
        self.sessions_by_id = {}
        for row in sessions:
            if row["session_id"] in self.sessions_by_id:
                continue
            self.sessions.append(row)
            self.sessions_by_id[row["session_id"]] = row
        self.sessions_by_student = {}
        for row in self.sessions:
            self.sessions_by_student.setdefault(row["student_id"], []).append(row)

        # One progress row is filed under 'st003'.
        self.progress_by_student = {}
        for row in progress:
            student_id = normalize.clean_id(row["student_id"], "student_id")
            entry = {
                "log_id": row["log_id"],
                "student_id": student_id,
                "date": normalize.parse_date(row["date"], "date"),
                "text": row["text"],
            }
            self.progress_by_student.setdefault(student_id, []).append(entry)
        for entries in self.progress_by_student.values():
            entries.sort(key=lambda entry: (entry["date"], entry["log_id"]))

        self.now = normalize.parse_datetime(meta["now"], "meta.now")
        self.timezone = meta.get("timezone", "Asia/Kolkata")

        # Values that must never leave the service, used by the response guard.
        self.private_values = set()
        for row in students:
            self.private_values.add(row.get("phone", ""))
        for row in parents:
            self.private_values.add(row.get("phone", ""))
            self.private_values.add(row.get("email", ""))
        for row in coaches:
            self.private_values.add(row.get("email", ""))
        self.private_values.discard("")

        self._counters = {}
        self._clear_log()

    # -- lookups ---------------------------------------------------------

    def sessions_for(self, student_id):
        rows = self.sessions_by_student.get(student_id, [])
        return sorted(rows, key=lambda row: (normalize.parse_datetime(row["start"]), row["session_id"]))

    def progress_for(self, student_id):
        return list(self.progress_by_student.get(student_id, []))

    def next_id(self, prefix):
        count = self._counters.get(prefix, 0) + 1
        self._counters[prefix] = count
        return f"{prefix}-{count:04d}"

    # -- action log ------------------------------------------------------

    def _clear_log(self):
        with open(self.log_path, "w", encoding="utf-8"):
            pass

    def log_action(self, tool, caller, args, result):
        entry = {
            "at": normalize.format_datetime(self.now),
            "tool": tool,
            "caller_id": caller.caller_id,
            "role": caller.role,
            "args": args,
            "result": result,
        }
        with open(self.log_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def read_log(self):
        if not os.path.exists(self.log_path):
            return []
        with open(self.log_path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def now_iso(self):
        return normalize.format_datetime(self.now)


def default_paths():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "data"), os.path.join(root, "actions_log.jsonl")


