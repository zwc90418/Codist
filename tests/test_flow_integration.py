"""T05 / C-01：状态机 → 四档 → 派工 → note 的离线集成链。

不启 LLM、不取墙钟：派工用注入时钟与假 runner，note 的发布/接手时间也由用例给出。
这条链子把 T01/T02 的纯判定、T03 的事件对与 T04 的 inbox 放在同一个临时根上跑，
证明它们能接起来，而不是各自单测通过。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import dispatch, flow_model as fm, note, worker_runtime
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]


class Clock:
    def __init__(self, *values: str) -> None:
        self.values = list(values)
        self.index = 0

    def __call__(self) -> str:
        value = self.values[min(self.index, len(self.values) - 1)]
        self.index += 1
        return value


class IntegrationChainTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "prompt.md").write_text("集成链提示词\n", encoding="utf-8")

    def spec(self, **overrides) -> dispatch.DispatchSpec:
        data = {
            "schema": dispatch.SCHEMA,
            "dispatch_id": "D-INT-0001",
            "kind": "worker",
            "target": "T03",
            "runner": {"channel": "local", "vendor": "offline", "model": "integration"},
            "timeout_s": 30,
            "prompt": {"path": "prompt.md"},
            "command": ["{python}", "-c", "print('integration')"],
        }
        data.update(overrides)
        return dispatch.parse_spec(data, self.root)

    def test_state_machine_to_dispatch_to_note_chain(self) -> None:
        # T01/T02：状态机无死路；上游 completed 时依赖门保持 pending。
        self.assertEqual(fm.dead_ends(), ())
        self.assertEqual(fm.dependency_gate(("completed",)), "pending")
        # T02：档 4 才产生 blocked，且码在闭集内。
        blocked = fm.handle_failure(fm.LadderCase("施工", "auth", 4, "BLOCK_AUTH_REQUIRED"))
        self.assertTrue(blocked.blocked)
        self.assertIn(blocked.code, fm.BLOCKED_CODES)

        # T03：一次失败派工落一对事件，tier=4 但不直接写 task.blocked。
        spec = self.spec(classify={"2": "auth"})
        result = dispatch.once(
            self.root, spec=spec,
            runner=lambda _spec, _root: dispatch.RawResult(2, "provider denied"),
            now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:00.000Z", "2026-11-05T00:00:02.000Z"),
        )
        self.assertEqual(result.exit_code, 1)
        requested, started, ended = Ledger(self.root).events()
        self.assertEqual((requested["type"], ended["type"]),
                         (dispatch.REQUESTED, dispatch.ENDED))
        self.assertEqual(ended["payload"]["tier"], 4)
        self.assertEqual(ended["payload"]["blocked_code"], "BLOCK_AUTH_REQUIRED")
        self.assertEqual(worker_runtime.dispatch_duration(started, ended, anchor=dispatch.STARTED), 2.0)

        # T04：worker 写 note 后自己的下一 step 照跑；督导用假时钟 5 秒接手。
        steps: list[str] = []
        steps.append("step-1")
        note.post(self.root, note.Note(
            "N-INT-0001", "2026-11-05T00:00:03.000Z", "risk", True, "provider 鉴权失败",
        ))
        steps.append("step-2")
        self.assertEqual(steps, ["step-1", "step-2"])
        self.assertEqual(note.pending(self.root), ())
        polled = note.poll(self.root)
        self.assertEqual([item.note_id for item in polled.wake], ["N-INT-0001"])
        handoff = note.handoff(self.root, "2026-11-05T00:00:08.000Z")
        assert handoff is not None
        self.assertEqual(handoff.latency_s, 5.0)
        self.assertTrue(handoff.within_5s)
        self.assertEqual(handoff.note_id, "N-INT-0001")
        self.assertTrue((self.root / note.HANDOFF_LOG).is_file())
        self.assertEqual(len(Ledger(self.root).events()), 3, "note 不写账本，只有 requested/started/ended 三事件")

    def test_successful_dispatch_pair_and_note_poll_idempotence(self) -> None:
        result = dispatch.once(
            self.root, spec=self.spec(),
            runner=lambda _spec, _root: dispatch.RawResult(0, "done\n"),
            now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:00.000Z", "2026-11-05T00:00:12.500Z"),
        )
        self.assertEqual((result.status, result.duration_s), ("recorded", 12.5))
        events = Ledger(self.root).events()
        self.assertEqual(len(events), 3)
        self.assertNotIn("duration", json.dumps(events, ensure_ascii=False))

        note.post(self.root, note.Note(
            "N-INT-0002", "2026-11-05T00:00:20.000Z", "improvement", True, "收口建议",
        ))
        self.assertEqual(len(note.poll(self.root).notes), 1)
        self.assertEqual(len(note.poll(self.root).notes), 0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()



