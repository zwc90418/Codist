"""DRW-0023 rev5：T06 改用既有 task.skipped(kind=deferred)，补登 ledger_shapes/ledger_core/ledger_view。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")
    t = t.replace('"revision": 4,', '"revision": 5,')
    t = t.replace('"at": "2026-11-23T15:20:00+08:00"', '"at": "2026-11-23T17:05:00+08:00"')
    t = t.replace('"`dispatch.skipped` 的事件形状（flow_model 的事件字段表）增可选 `resume_after`（依赖任务 id）',
                  '"沿用既有 `task.skipped`（`kind=deferred`）事件，在其形状表增**可选** `resume_after`（同图任务 id）")
    t = t.replace(
        '        "modified": [{"path": "src/codist/flow_model.py", "fields": [],\n'
        '                      "reason": "T06 给 dispatch.skipped 的事件形状增可选 resume_after（REQ-165）"}],',
        '        "modified": [{"path": "src/codist/flow_model.py", "fields": [],\n'
        '                      "reason": "T06 给 task.skipped 的事件形状增可选 resume_after（REQ-165）"},\n'
        '                     {"path": "src/codist/ledger_shapes.py", "fields": [],\n'
        '                      "reason": "T06 让 task.skipped 的 resume_after 进账本形状校验（只读兼容旧记录）"},\n'
        '                     {"path": "src/codist/ledger_core.py", "fields": [],\n'
        '                      "reason": "T06 事件闭集与校验允许 task.skipped 携带 resume_after"},\n'
        '                     {"path": "src/codist/ledger_view.py", "fields": [],\n'
        '                      "reason": "T06 让 L2 从 accepted 事实派生恢复提示（T05 只留了渲染接口）"}],')
    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched rev5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
