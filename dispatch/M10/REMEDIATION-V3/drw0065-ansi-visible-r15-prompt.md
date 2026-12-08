# DRW-0065 第十五轮 ANSI 可见文本修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修正授权文件损坏控制字节并完善 ANSI 可见文本规范化；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 已证实根因

保留流 `C:\Users\Administrator\AppData\Local\Temp\codist-drw0065-failed-eew0y7m2.stream.jsonl` 的唯一失败段是 `dispatch/M10/operator-authorizations.md` 的 `[16384, 24576)`。原材料含字节 `\x1bffort high`：ESC 后紧跟 `ffort`，其中 `ESC f` 是终端两字节 escape 序列；agy 将整个序列滤为 `fort high`。第十四轮只删除 ESC，规范化后仍为 `ffort high`，因此保留流仍被正确拒绝。

## 必做

1. 修正 `dispatch/M10/operator-authorizations.md` 中唯一损坏字节：把该处 `\x1bffort high` 恢复为可见文本 `effort high`。修改前断言全文件该字节序列恰出现一次，修改后断言 ESC 字节数为零；不得改写其它授权内容。
2. 完善 `.tmp/register_drw0065.py` 的 agy 正文规范化：先移除完整 ANSI escape 序列（至少覆盖 CSI、OSC、DCS/PM/APC 和两字节 escape，包括 `ESC f`），再移除剩余 C0 控制字符（保留 TAB/LF/CR）和 DEL。期望与实际使用同一函数，规范化后逐行完全相等。回执 JSON、区间、总长和 SHA-256 仍在规范化前绑定原始材料字节。Codex 路径保持原口径。
3. 补离线测试：`ESC f` 两字节序列、CSI 颜色序列、OSC 序列在终端被整体过滤时可通过；原始回执哈希错误仍拒绝；规范化后可见文字增删或行变化仍拒绝；不得用规范化后的哈希替代原始哈希。
4. 用修复后的解析器重新验证保留流对修复前 67 份材料快照 `C:\Users\Administrator\AppData\Local\Temp\codist-drw0065-pre-r14-qsuh4hk0` 的覆盖。预期 67 份全部通过；记录终态答案 gaps 数量。该验证仅诊断旧运行，不得生成候选绑定或冒充新官方干跑。
5. 同步 `dispatch/M10/REMEDIATION-V3/status.md` 和干跑提示词说明，准确记录损坏字节修复与 ANSI 规范化边界。重建上游证据和干跑提示词。
6. 运行两份离线测试全量 `-v`、AST、候选解析、候选正文与机器块哈希一致、forbidden 数量/唯一性、67 份材料、69 项上游文件事实、13 段源码摘录、提示词清单和批准 bootstrap 哈希检查。

## 硬边界

- 不修改 `drawings/DRW-0065.md`，不修改 `AUTHOR_LOGS` 或作者夹具数量。本班没有修改候选，不新增候选作者。
- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不运行官方干跑、真实首钉评审、注册、impact r2、bootstrap、督导派工或 Git 写操作。
- 不手改账本、注册表、评审报告或历史报告；候选保持未签字。

## 报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-ansi-visible-r15.md`，列出损坏字节修复、规范化边界、保留流全量诊断、测试结果、材料清单摘要、上游证据与提示词哈希及未执行项。
