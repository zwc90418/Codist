# DRW-0016 / T07 自评审 r12（只读，不跑测试套件）

只读评审者。r11 给出 `P0=0 P1=0 P2=1`，worker 已修该 P2。请只信源码与合同原文，
重核该 P2 与六问。**不要修改文件，不跑测试套件。**

## r11 → 本轮修法

1. `_ledger_exists()` 不再让 `Path.is_file()` 的 `PermissionError` 穿出，也**不把查询失败
   当成“没有账本”**：`OSError` → 返回 `True`，让真实写入路径暴露错误并经
   `_ledger_refusal()` 映射为 `E_INTERNAL` / 3。`request`（`_land`）、`tick`、`argue`
   的存在性检查因此都不再产生裸异常。
2. 回归：`test_c3` 新增
   - fake ledger 的 `path.is_file()` 抛 `PermissionError` → `_ledger_exists()` 返回
     `True`（不是 False）；
   - 授权后的 `request` 在 `_append_event` 抛 `PermissionError` 时 → 退 3、首行
     `E_INTERNAL:`、stdout 是合法 JSON 数组。
3. 其余写入链保持 r11 状态：报告/antic 独占创建、硬链接 no-clobber、无
   `unlink`/`os.remove`/`rmtree`/`os.replace` 调用；audit 失败不掩盖原 `E_CAPABILITY`。

## 请核

- r11 的 P2：存在性检查是否还会抛裸异常；查询失败是否被误判成“没有账本”；真实写入
  故障是否稳定映射到 3 且 `--json` 有输出。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读（无删除/覆盖）；基线 24 条/390/
  摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r11 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
