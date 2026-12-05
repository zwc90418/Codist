from __future__ import annotations

import re
import sys

from run_steps import RUN, block, execute, write_summary


def main() -> int:
    summary = {}
    out = RUN / "negatives"
    for edge in block()["architecture"]["wiring"]:
        key, negative = edge["id"], edge["negative"]
        command, declared = negative["cmd"], negative["error_code"]
        code, body = execute(command, out / f"{key}.out")
        if "probe.py test " in command:
            observed = set(re.findall(r"^\[asserted actual\] ([EW]_[A-Z0-9_]+)$", body, re.M))
        else:
            observed = set(re.findall(r"\b[EW]_[A-Z0-9_]+\b", body))
        summary[key] = {
            "cmd": command, "declared_code": declared,
            "observed_code": declared if declared in observed else None,
            "observed_codes": sorted(observed), "exit": code, "expect_exit": negative["expect_exit"],
            "ok": code == negative["expect_exit"] and declared in observed,
        }
    return write_summary(out / "summary.json", summary)


if __name__ == "__main__":
    sys.exit(main())
