"""AC-128 / T04：离线安装后的 console script 与 ``-m codist`` 等价。

不联网：``pip install -e . --no-build-isolation --no-index``，构建后端 setuptools
来自宿主解释器（venv 用 ``--system-site-packages``）。安装后清空 ``PYTHONPATH``、
离开仓库根，比较 ``codist --help`` 与 ``python -m codist --help`` 的首行与退出码。

如果宿主 venv 里没有 setuptools（离线环境装不出构建后端），测试按失败处理：
"未证明"不能冒充通过，也不能以 skip 换绿。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def _environment() -> dict[str, str]:
    values = dict(os.environ)
    values.pop("PYTHONHOME", None)
    values.pop("VIRTUAL_ENV", None)
    values.pop("PYTHONPATH", None)
    values["PYTHONIOENCODING"] = "utf-8"
    values["PYTHONUTF8"] = "1"
    values["PYTHONDONTWRITEBYTECODE"] = "1"
    values["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    values["PIP_NO_INDEX"] = "1"
    return values


def _run(
    executable: str | Path, cwd: Path, args: tuple[str, ...]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(executable), *args],
        cwd=cwd,
        env=_environment(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
        check=False,
    )


def _detail(result: subprocess.CompletedProcess[str]) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


class ConsoleScriptDeclaredTest(unittest.TestCase):
    def test_pyproject_declares_console_script(self) -> None:
        data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = data.get("project", {}).get("scripts", {})
        self.assertEqual(scripts.get("codist"), "codist.__main__:main")


class CleanInstallEquivalenceTest(unittest.TestCase):
    def test_offline_install_then_console_script_matches_module_entry(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-cli-install-") as name:
            workspace = Path(name)
            copy = workspace / "repo"
            (copy / "src").mkdir(parents=True)
            shutil.copytree(
                ROOT / "src" / "codist", copy / "src" / "codist", ignore=COPY_IGNORE
            )
            shutil.copy2(ROOT / "pyproject.toml", copy / "pyproject.toml")

            venv = workspace / "venv"
            created = _run(
                sys.executable, workspace, ("-m", "venv", "--system-site-packages", str(venv))
            )
            self.assertEqual(created.returncode, 0, _detail(created))
            python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            self.assertTrue(python.is_file())

            backend = _run(python, workspace, ("-c", "import setuptools"))
            if backend.returncode:
                self.fail(
                    "未证明：venv 里没有 setuptools，--no-build-isolation 的构建后端不可用；"
                    "安装等价测试不能以 skip 代替通过"
                )
            installed = _run(
                python,
                copy,
                ("-m", "pip", "install", "-e", ".", "--no-build-isolation", "--no-index"),
            )
            self.assertEqual(installed.returncode, 0, _detail(installed))

            metadata = _run(
                python,
                workspace,
                (
                    "-c",
                    "import importlib.metadata as m;"
                    "print([e.value for e in m.entry_points(group='console_scripts')"
                    " if e.name == 'codist'])",
                ),
            )
            self.assertEqual(metadata.returncode, 0, _detail(metadata))
            self.assertIn("codist.__main__:main", metadata.stdout)

            script = venv / ("Scripts/codist.exe" if os.name == "nt" else "bin/codist")
            self.assertTrue(script.is_file(), f"console script 不存在：{script}")

            outside = workspace / "outside"
            outside.mkdir()
            console = _run(script, outside, ("--help",))
            module = _run(python, outside, ("-m", "codist", "--help"))
            self.assertEqual(console.returncode, 0, _detail(console))
            self.assertEqual(module.returncode, 0, _detail(module))
            self.assertEqual(console.stdout, module.stdout)
            self.assertEqual(console.stderr, module.stderr)

            # 安装后的实际子命令与使用错误也必须同码同输出。
            console_next = _run(script, outside, ("next",))
            module_next = _run(python, outside, ("-m", "codist", "next"))
            self.assertEqual(console_next.returncode, 0, _detail(console_next))
            self.assertEqual(console_next.stdout, module_next.stdout)
            self.assertEqual(console_next.returncode, module_next.returncode)

            console_bad = _run(script, outside, ("nope",))
            module_bad = _run(python, outside, ("-m", "codist", "nope"))
            self.assertEqual(console_bad.returncode, 2)
            self.assertEqual(console_bad.returncode, module_bad.returncode)

            console_confirm = _run(script, outside, ("prd", "confirm"))
            module_confirm = _run(python, outside, ("-m", "codist", "prd", "confirm"))
            self.assertEqual(console_confirm.returncode, 2)
            self.assertEqual(console_confirm.returncode, module_confirm.returncode)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
