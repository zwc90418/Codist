"""按第二轮干跑的 10 条 P1 改 v3 生成器（只改可机检的落点，不新增模块）。"""

from __future__ import annotations

import re
from pathlib import Path

P = Path(r"F:\codist\dispatch\M8\tools\build_drw0023_v3.py")


def main() -> int:
    t = P.read_text(encoding="utf-8")

    # ① 自审轮次的裁决点在 review run 的入口模块，不在 review_checks。
    t = t.replace('"name": "src/codist/review_checks.py"', '"name": "src/codist/review.py"')
    t = t.replace('"path": "src/codist/review_checks.py"', '"path": "src/codist/review.py"')
    t = t.replace('"review run 在**调用通道之前**裁决自审轮次',
                  '"`codist.review run` 在**调用通道之前**裁决自审轮次')
    t = t.replace('"reason": "T01 为 AC-193/c3 增裁决点"', '"reason": "T01 为 AC-193/c3 在 run 入口增裁决点"')
    t = t.replace('"reason": "T01 增「第 N+1 轮在调通道前拒绝」的裁决点（AC-193/c3）"',
                  '"reason": "T01 在 review.run 调通道前增「第 N+1 轮拒绝并落 max_rounds_reached」（AC-193/c3）"')
    t = t.replace('"produces": [{"kind": "symbol", "ref": "review_checks#self_review_round_limit"}]',
                  '"produces": [{"kind": "symbol", "ref": "review#self_review_round_limit"}]')

    # ② skip 事件的 resume_after 落在事件形状层，不在 dispatch。
    t = t.replace('"name": "src/codist/dispatch.py"', '"name": "src/codist/flow_model.py"')
    t = t.replace('"path": "src/codist/dispatch.py"', '"path": "src/codist/flow_model.py"')
    t = t.replace('"`dispatch.skipped` 事件 payload 增可选 `resume_after`（依赖任务 id）',
                  '"`dispatch.skipped` 的事件形状（flow_model 的事件字段表）增可选 `resume_after`（依赖任务 id）')
    t = t.replace('"produces": [{"kind": "symbol", "ref": "dispatch#skip"}]',
                  '"produces": [{"kind": "symbol", "ref": "flow_model#resume_after"}]')
    t = t.replace('"reason": "T06 给 dispatch.skipped 增可选 resume_after（REQ-165）"',
                  '"reason": "T06 给 dispatch.skipped 的事件形状增可选 resume_after（REQ-165）"')

    # ③ config 现在由 worker 真实消费，不再豁免。
    t = t.replace('    "config": "config 是 cli 入口，由人/督导直接执行，仓内没有消费者",\n', "")
    t = t.replace('"T07": ["agents_config", "channel_adapter", "worker_status", "worker_notifier",',
                  '"T07": ["agents_config", "config", "channel_adapter", "worker_status", "worker_notifier",')

    # ④ 生产消费者：worker 的源文件交付物自己 consumes，而不是只有测试 consume。
    t = t.replace(
        '            if mid in NOT_CONSUMED:',
        '            if tid == "T07":\n'
        '                item["consumes"] = [{"kind": "symbol", "ref": SYMBOLS[m]}\n'
        '                                     for m in ["agents_config", "config", "channel_adapter",\n'
        '                                               "worker_status", "worker_notifier",\n'
        '                                               "ledger_view", "deferred_resume"]]\n'
        '            if mid in NOT_CONSUMED:')

    # ⑤ assert 只取 criterion 的第一句，避免 300 字硬顶把断言截断。
    t = t.replace(
        '"assert": f"{ac_id}/{case}：{acs[ac_id].get(\'criterion\', \'\')[:285]}"',
        '"assert": f"{ac_id}/{case}：" + str(acs[ac_id].get("criterion", "")).split("；")[0][:240]',
    )

    P.write_text(t, encoding="utf-8", newline="")
    compile(t, str(P), "exec")
    print("patched")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
