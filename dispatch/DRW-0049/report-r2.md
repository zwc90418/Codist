# DRW-0049 rev1 第二轮回执

**候选已修，T01 → T02 → T03 不变；两次 list 均仅剩 `E_PLACEHOLDER_MISSING`，未登记。**

## 改动清单

- `run/m11/build_drw0049.py`（227 行）：重钉 ARCH rev54、保留 PRD rev51；三任务补同一 trace 和逐阶段证据，T03 的七条原 PRD 命令不变。
- `dispatch/DRW-0049/draft/DRAW-0049.md`（917 行）、`drawings/DRW-0049.rev1.json`（888 行）：同一候选机器块；T01 写明 `ratchet.allocated` 的账本闭集、深验与棘轮消费，移除测试模块并将 T03 权威接到 `arch_ratchet#allocation_valid`。
- `dispatch/DRW-0049/self-review.md`（8 行）：仅本地自评；`dispatch/DRW-0049/report-r2.md`（48 行）：本回执。未改生产代码、PRD、ARCH、账本或评审记录。
- `declarations.modified` 逐文件说明督导入账及唯一增长理由。当前工作树按 `splitlines()` 实测：`ledger_core.py` 979→994（+15）、`ledger_shapes.py` 540→552（+12）、`agents_config.py` 400→405（+5）。裁决给的前两项 914 / 517 与当前工作树不符；保留指定增量，不把差额归本图。实际额度入账前复量，不在候选写授权号或分配 seq。

## 命令与原始结果

本机原生 `py` 未识别安装，沿用首轮方式：会话内 `py` 函数调用已安装的 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`，不改环境配置文件。

```text
py -X utf8 run/m11/build_drw0049.py
rendered DRW-0049 rev1: 3 tasks, 7 cases
exit=0
```

```text
py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0049/draft/DRAW-0049.md
E_PLACEHOLDER_MISSING /: DRW-0049 rev1 既没有占位（DRW-0049.rev1.placeholder.json）也没有评审记录（DRW-0049.rev1.review.json）：注册前必须落一条
  fix: 写 reviews/<id>.rev<n>.placeholder.json（用 codist.review_placeholder），或补该版本的评审记录
exit=2
```

```text
py -X utf8 -m codist.drawing check --stage list --json dispatch/DRW-0049/draft/DRAW-0049.md
[
  {
    "code": "E_PLACEHOLDER_MISSING",
    "severity": "block",
    "path": "/",
    "message": "DRW-0049 rev1 既没有占位（DRW-0049.rev1.placeholder.json）也没有评审记录（DRW-0049.rev1.review.json）：注册前必须落一条"
  }
]
exit=2
```

自查 0：3/3 追溯、7/7 原验收命令、7/7 权威被接线消费；Markdown 与 JSON 相等，最终 `drawing_hash=77a00ec0e09e95d1fe877c4574dc73e7a0f9c7f20f1b6ff0abddd3b4885088c1`，独立复算一致。

## 剩余已知项与交督导

1. **唯一 list 阻断**：按上述最终哈希生成 `reviews/DRW-0049.rev1.placeholder.json`（或对应评审记录），再跑清单门禁。本轮未代写，未标为已修。
2. **独立评审**由督导发起；本轮没跑 `scripts/review.py`。重点核对 T01 真实账本和棘轮接缝、`c5` 临时映射的独立落账、用额拆分债与收口冻结，不用本地自评代替。
3. **逐笔批准**：T01 载体落地后，由督导按 `ratchet_headroom@1` 和实测起点/目标逐文件记录 `ratchet.allocated`，worker 不自批。
