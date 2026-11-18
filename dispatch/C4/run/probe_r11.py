"""Refresh C4-r11 evidence from the repo root with PYTHONPATH=src;."""

from pathlib import Path
from tempfile import TemporaryDirectory

from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch
from tests.test_arch_v4_gates import put

from probe_r4 import ROOT, RUN
from probe_r7 import clock_probe
from probe_r10 import main as refresh_previous_evidence


def relative_submodule_probes():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = write_arch(root, case(root))
        initializer = "src/codist/probe_pkg/__init__.py"
        leaf = "src/codist/probe_pkg/leaf.py"
        put(root, "src/codist/checklist.py", "from . import probe_pkg\n")
        put(root, initializer, "from . import leaf\n")
        put(root, leaf, "from datetime import date\ncheck = date.today()\n")
        yield clock_probe("r11-1 relative-leaf-present", path, root, [f"{leaf}:2"], "date.today()")
        (root / leaf).unlink()
        yield clock_probe("r11-2 relative-leaf-missing", path, root, [], "")
        put(root, initializer, "from .leaf import check\n")
        put(root, leaf, "check = None\n")
        yield clock_probe("r11-3 explicit-leaf-present", path, root, [], "")
        (root / leaf).unlink()
        yield clock_probe("r11-3 explicit-leaf-missing", path, root, [], "")


def main():
    rows = list(relative_submodule_probes())
    status = refresh_previous_evidence(refresh_clock=False)
    output = RUN / "05-clock-scan.out"
    history = output.read_bytes().partition(b"r11-1 relative-leaf-present:")[0]
    output.write_bytes(history + ("\n".join(rows) + "\n").encode("utf-8"))
    print("\n".join(rows))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
