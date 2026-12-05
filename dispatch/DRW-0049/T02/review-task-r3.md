# 只读复审（T02 第三轮）：只判"四个旧用例重写"与"无锚空基线"

只读，不跑测试，不改文件。前两轮见 `astra-r1.md`、`astra-r2.md`；本轮见 `report-r5.md`、`report-r6.md`。

## 背景

r2 只剩一条未关：无注册锚时 `check_repository` 仍把工作副本当增长基线。r5 修了生产侧（`marker is None` → 空基线），但四个旧用例因此变红；r6 按 c7 重写了它们（rev10 授权）。

## 你要判的两件事

1. **生产侧**：`arch_ratchet.check_repository` 在无锚时是否真的只按空基线判增长；有锚时是否仍核验 `arch/ratchet.json` 的 sha；有没有出现"无锚 → 必然阻断所有仓库"这种过度收紧（即 bootstrap/首锚路径是否仍可走通）。
2. **四个用例的重写**：逐个判它们是"**换数据来源、证明同一件事**"还是"**弱化/删除了断言**"。重点看：
   - `tests/test_arch_ratchet_anchor.py` 首锚：四条 `W_ARCH_RATCHET_APPROVED` 的代码/级别/路径/文案是否仍精确匹配；
   - `tests/test_arch_v4_gates.py` 三条：存量上限、审批上限、旧 `due` 字段三种语义是否仍各自可证，有没有把精确断言改成 `assertTrue(any(...))`、`assertIn`、`<=`；
   - 新增的无锚对照是否真的断言了阻断。

## 输出

```
## 结论
（accepted / accepted-with-notes / rejected）

## 生产侧
（通过 / 不通过 + file:line；过度收紧也算不通过）

## 四个用例
- 首锚：同一件事 / 弱化
- 存量上限：…
- 审批上限：…
- 旧 due：…
- 新增无锚对照：…

## 必须继续修的清单（标：AC-210 文本依据 / 超出文本）
```

以 `AC-210 c1–c7` 文本为准。已披露四条局限不要重复报。
