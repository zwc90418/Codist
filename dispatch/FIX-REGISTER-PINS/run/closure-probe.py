"""只读探针：复现 `closure check --milestone M6` 在当前工作树副本上的拒绝原因。"""

import contextlib
import io
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "src")
from codist import closure

root = Path(".").resolve()
with tempfile.TemporaryDirectory(prefix="codist-closure-probe-") as directory:
    copy = Path(directory) / "root"
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", ".lock"))
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = closure.main(["check", "--milestone", "M6", "--root", str(copy), "--json"])
    print("code:", code)
    print("stderr_head:", err.getvalue()[:600])
