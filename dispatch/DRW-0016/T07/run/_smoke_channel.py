"""T07 人工冒烟：用假的 ``review_channel`` 验证 run/tick 的消费合同。"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from codist import review  # noqa: E402
from tests.test_ledger_split import seed  # noqa: E402

ARTIFACT = REPO / "tests" / "fixtures" / "review" / "drawing" / "DRW-9901.md"
RELATIVE = "tests/fixtures/review/drawing/DRW-9901.md"


def call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


def fake(**overrides):
    base = {
        "probe": lambda **kwargs: {
            "ok": True, "code": "", "message": "",
            "payload": {"channel": "fake", "probe": {"ok": True}, "seen": sorted(kwargs)},
        },
        "reuse": lambda **kwargs: {
            "ok": True, "code": "", "message": "",
            "payload": {"reused": True, "seen": sorted(kwargs)},
        },
        "backoff": lambda **kwargs: {
            "ok": True, "code": "", "message": "",
            "payload": {"due": ["RV-1", "RV-2"], "retry_after": [900, 3600, 10800],
                        "seen": sorted(kwargs)},
        },
    }
    base.update(overrides)
    return types.SimpleNamespace(**base)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        seed(root)
        before = ARTIFACT.read_bytes()
        with mock.patch.object(review.importlib, "import_module", return_value=fake()):
            code, out, err = call([
                "run", "--type", "drawing", "--artifact", RELATIVE, "--root", str(root),
                "--at", "2026-11-14T00:00:00+08:00",
            ])
            print("run exit=", code, err.strip()[:120])
            assert code == 0, err
            reports = list((root / "reviews").glob("DRW-9901.*.report.md"))
            assert len(reports) == 1, reports
            report = reports[0]
            body = report.read_text(encoding="utf-8")
            assert "artifact_sha256: " in body and "fake" in body
            assert ARTIFACT.read_bytes() == before
            first = body
            # 同参数重跑：报告逐字节一致（确定性；不读墙钟）
            code, _out, err = call([
                "run", "--type", "drawing", "--artifact", RELATIVE, "--root", str(root),
                "--at", "2026-11-14T00:00:00+08:00",
            ])
            assert code == 0, err
            assert report.read_text(encoding="utf-8") == first
            code, out, err = call(["tick", "--root", str(root),
                                   "--at", "2026-11-14T00:00:00+08:00"])
            print("tick exit=", code, out.strip()[:120], err.strip()[:120])
            assert code == 0, err
            assert "due=2" in out and "landed=2" in out
        refused = fake(probe=lambda **kwargs: {
            "ok": False, "code": "E_FIELD_OUT_OF_RANGE",
            "message": "通道配置 6 组（闭集 1–5）", "payload": {},
        })
        with mock.patch.object(review.importlib, "import_module", return_value=refused):
            code, _out, err = call([
                "run", "--type", "drawing", "--artifact", RELATIVE,
                "--root", str(root),
            ])
            print("refused exit=", code, err.strip().splitlines()[0])
            assert code == 2
            assert err.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE: "), err
        with mock.patch.object(review.importlib, "import_module", return_value=fake()):
            code, out, err = call([
                "run", "--type", "drawing", "--artifact", RELATIVE,
                "--root", str(root), "--json",
                "--at", "2026-11-14T00:00:00+08:00",
            ])
            print("json run exit=", code, "stderr=", repr(err.strip()[:40]))
            assert code == 0, err
            parsed = json.loads(out)
            assert sorted(parsed) == ["artifact", "channel", "report", "sha256", "type"], parsed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
