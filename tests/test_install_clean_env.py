"""T10 / C-16：真仓库字面 ``plan --check`` 与仓库外临时副本的干净安装复跑。

副本按 DEC-06 建 ``venv --system-site-packages``（离线可用：构建后端 setuptools
来自宿主解释器，不联网、不装第三方包），``pip install -e . --no-build-isolation``
后清空 ``PYTHONPATH``，在副本里先 ``plan --write`` 再 ``plan --check``。
副本的 ``docs/PROGRESS.md`` 是生成物，只用于副本内自洽，不回流真仓库。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# 副本刻意不带 ``docs/PROGRESS.md``：它是生成物，要由副本里的 --write 现生成。
COPY_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "PROGRESS.md")


def _environment(*, pythonpath: str | None) -> dict[str, str]:
    """子进程环境；``pythonpath=None`` 表示把 PYTHONPATH 整个清空。"""
    values = dict(os.environ)
    values.pop("PYTHONHOME", None)
    values.pop("VIRTUAL_ENV", None)
    if pythonpath is None:
        values.pop("PYTHONPATH", None)
    else:
        values["PYTHONPATH"] = pythonpath
    values["PYTHONIOENCODING"] = "utf-8"
    values["PYTHONUTF8"] = "1"
    values["PYTHONDONTWRITEBYTECODE"] = "1"
    values["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    return values


def _run(executable: str | Path, cwd: Path, args: tuple[str, ...], *,
         pythonpath: str | None,
         env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    values = _environment(pythonpath=pythonpath)
    if env_extra:
        values.update(env_extra)
    return subprocess.run(
        [str(executable), *args], cwd=cwd, env=values,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=600, check=False,
    )


def _detail(venv: Path, python: Path, result: subprocess.CompletedProcess[str]) -> str:
    return (f"venv={venv}\npython={python}\nexit={result.returncode}\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")


class RealRepoPlanCheckTest(unittest.TestCase):
    """第一段：真仓库跑字面 ``{python} -m codist.plan --check``，退 0 且一致。"""

    def test_plan_check_is_green(self) -> None:
        result = _run(sys.executable, ROOT, ("-m", "codist.plan", "--check"),
                      pythonpath="src")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("与派生结果一致", result.stdout)


class CleanEnvironmentInstallTest(unittest.TestCase):
    """第二段：仓库外副本 + venv + 可编辑安装，清空 PYTHONPATH 后 write→check。"""

    def test_editable_install_then_plan_write_and_check(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-t10-clean-") as name:
            workspace = Path(name)
            copy = workspace / "repo"
            shutil.copytree(ROOT, copy, ignore=COPY_IGNORE)
            venv = workspace / "venv"
            created = _run(sys.executable, workspace,
                           ("-m", "venv", "--system-site-packages", str(venv)),
                           pythonpath=None)
            python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            self.assertEqual(created.returncode, 0,
                             f"venv={venv}\nstdout:\n{created.stdout}\n"
                             f"stderr:\n{created.stderr}")
            self.assertTrue(python.is_file(), f"venv={venv}")
            backend = _run(python, workspace, ("-c", "import setuptools"), pythonpath=None)
            if backend.returncode:
                # §4.2：本机缺构建后端且不联网时允许跳过，但结论只能是“未证明”。
                self.skipTest("未证明：venv 里没有 setuptools，"
                              "``--no-build-isolation`` 的构建后端不可用（不联网）")
            installed = _run(python, copy,
                             ("-m", "pip", "install", "-e", ".", "--no-build-isolation"),
                             pythonpath=None, env_extra={"PIP_NO_INDEX": "1"})
            self.assertEqual(installed.returncode, 0, _detail(venv, python, installed))
            # 仓库外目录 + 清空 PYTHONPATH：导入必须来自副本里的可编辑安装。
            probe = _run(python, workspace,
                         ("-c", "import codist; print(codist.__file__)"), pythonpath=None)
            self.assertEqual(probe.returncode, 0, _detail(venv, python, probe))
            location = Path(probe.stdout.strip())
            self.assertTrue(location.is_file(), probe.stdout)
            self.assertTrue(location.is_relative_to(copy / "src"), probe.stdout)
            generated = copy / "docs" / "PROGRESS.md"
            self.assertFalse(generated.exists(), "副本不该自带生成物")
            wrote = _run(python, copy, ("-m", "codist.plan", "--write"), pythonpath=None)
            self.assertEqual(wrote.returncode, 0, _detail(venv, python, wrote))
            self.assertTrue(generated.is_file(), _detail(venv, python, wrote))
            checked = _run(python, copy, ("-m", "codist.plan", "--check"), pythonpath=None)
            self.assertEqual(checked.returncode, 0, _detail(venv, python, checked))
            self.assertIn("与派生结果一致", checked.stdout)
            # 同一份输入派生出的进度表应与真仓库提交的字节一致。
            self.assertEqual(generated.read_bytes(),
                             (ROOT / "docs" / "PROGRESS.md").read_bytes())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
