# 任务：独立评审 ARCH-0001 **rev31**（第 2 轮；只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev31**：M8 收口批的棘轮重冻 + 3 模块转正 + gaps 处置。
**第 1 轮你判了 fail（3 P1 + 若干 P2）**，这一稿是按你的判定改的。请核"改得对不对、有没有新问题"。

## 硬约束

- **只读**：不许改文件，不许跑全量套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`、只读 `git`。
- 每条判定指到具体字段路径或行号；说不清触发条件的"假设性风险"不要写。

## 本轮针对 r1 的处置（逐条核"是否真的改对了"）

| r1 判定 | 本稿处置 | 你要核的证据 |
|---|---|---|
| **P1 `DRAWING-STALE-ORDER`**：rev2 命中"注册早于最新 ARCH"豁免，不会报 `E_ARCH_STALE`；正文"必须重钉"是误判，且把消费边写成 EP-06 | 正文改为按 `drawing_arch_pin` 的实际判定陈述：rev2 **不会**因 rev31 报 stale，"必须重钉"不成立；rev3 仍做，但理由改成**卫生**（不留靠豁免活着的图），消费边写 **EP-02** | `arch/ARCH-0001.md` 里"对在建图纸的影响"整段；`src/codist/drawing_arch_pin.py` 的 `_stale_applies` |
| **P1 `R14-DUE-BLIND-SPOT`**：删掉 `due` 后到期门无条目可查，`G-DEBT-OWNERSHIP-SIZE`（1206 行）会没人管 | gaps 里**据实顺延**：`from` 写"M8 收口批实测 1206 行、M8 未清偿"、`to` 写"M9 前降到 400 以内、期间只许降不许增（上限 1206）"、`retire_at=M9`；正文明确"本版不把这条债标成完成" | 机器块 `gaps[]` 里那条；正文"为什么删掉 `due` 不是逃债"整段 |
| **P1 `PARENT-SNAPSHOT-BYTES`**：干净签出复核父锚会挂（快照被按 LF 入库） | **注册前先落了字节库提交**：`.gitattributes` 给 `arch/ARCH-0001*.md` 加 `-text`，rev21/rev29/rev30 快照按 CRLF 原始字节重新入库 | `git cat-file blob HEAD:arch/ARCH-0001.rev30.md` 的 sha256 是否等于 `arch.registered` #394 的 `snapshot.sha256`；`.gitattributes` 的 `-text` 行 |
| **P2 `RESOLVED-GAPS`**：4 条 gap 已失真 | 关掉 `G-ARCH-LAYER-SCAN`、`G-LAYER-EDGE-1/2/3`；正文逐条给出取代位置 | `arch_register.py` 是否调 `arch_layers.check_imports`；`drawing_checks`/`review_channel` 是否走 `codes.is_known`；`arch_clock` 是否不再导入 `CHANGED_MODULES` |
| **P2 `SERVICE-IO-BOUNDARY`**：`review_report`（service）直接做文件系统操作 | 新增 gap `G-LAYER-IO-REVIEW-REPORT`（owner=supervisor，retire_at=M9） | 机器块 `gaps[]` 与新正文 |
| **P3 `TARGET-DIFF`**：正文说 target_state"一字不改"与差分不符 | 变更范围第 3 条显式列出 `target_state/3/statement` 的改动，并说明 `modules`/`req_refs` 不动 | 正文"变更范围"1–5 条 |
| **P3 `GRANT-ACCOUNTING`**：4 处只是等额 approval 折进 lines | 正文把这 4 个文件单列"额度不变"，不计入净额；`grant.recorded` 不重发（reason 与 #407 逐字相同，因为 _reason 只看基线 sha/父 sha/_changes） | 正文额度表下方那句话；`ledger/current.jsonl` #407 的 `payload.reason` |
| **P2 `HISTORY-EOL`**：候选曾有 950 个 `CRCRLF` | 重建脚本先归一化再转 CRLF；本稿 `\r\r\n` 计数为 0 | 自己数一遍文件字节（`\r\r\n` 应为 0） |

## 你要回答的问题（逐条，别合并）

1. r1 的 3 个 P1 是否**真的**清了？有没有只是改措辞、判据没动的？
2. 22 处额度收紧 + 4 处等额折入：**零放宽**是否仍成立（`_allowance = max(lines, approval.lines)` 逐行复算）？
3. 4 条 gap 的关闭是否都有**现行代码**为证？`ownership` 那条顺延是否诚实（没有把未清偿写成清偿）？
4. 新增的 `G-LAYER-IO-REVIEW-REPORT` 是否指到了真实调用（`review_report.py` 里的目录/文件/硬链接操作）？
5. `target_state` 的 statement 改动会不会影响 `arch_model` 的 `E_ARCH_MODULE_GHOST` / `E_ARCH_MODULE_MISSING_FILE`？
6. 本稿有没有**新引入**的问题（例如正文与机器块不一致、gaps 计数错、变更范围漏项）？

## 输出（JSON，除它以外不要写别的）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这稿改了什么、你判它成立的理由",
  "coverage_req_refs": ["REQ-94", "REQ-12", "..."],
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么、为什么这样不成立", "fix": "可执行修法"}
  ]
}
```

口径：任何 P0/P1 → `fail`；只有 P2/P3 可 `pass` 但必须列全。没问题就给 `pass` 与空 `findings`。
`coverage_req_refs` 必须覆盖 `REQ-94` 与 16 条 M8 需求（`REQ-12/13/14/16/17`、`REQ-158..168`）。
