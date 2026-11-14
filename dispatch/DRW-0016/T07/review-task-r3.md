# DRW-0016 / T07 自评审 r3（只读，不跑测试套件）

只读评审者。上一轮（r2）给出 `P0=0 P1=3 P2=3`；worker 已逐条修。请**重新核**，
不要只信本说明；只读源码、测试、夹具与 `codex-r1.md` / `codex-r2.md`。
**不要修改文件，不要运行测试套件**（会挂死）。

## r2 → 本轮修法

1. **P1 相对 `--root` 重复拼接**：`report_path()`（`review.py`）现在返回基于
   `Path(root).resolve()` 的**绝对**路径，root 只拼一次；`check_report_target` 与
   `command_run` 不再二次拼 root。`test_c2` 新增“相对 root + 假通道成功写报告”
   断言（`tests/test_m6_review.py`，报告落在 `<root>/reviews/DRW-9901.report.md`）。
2. **P1 硬链接覆盖其它文件**：`check_report_target` 对已存在的报告目标检查
   `st_nlink > 1`（多硬链接拒），并保留 `samefile(artifact)`；写入改为同目录临时文件 +
   `os.replace`（不再原地 `write_text`），写前复检链接/nlink。`test_c3` 新增
   “报告目标是指向另一份文件的硬链接 → 2 + `E_CAPABILITY`，另一份不改”反例。
3. **P1 argue 事务/并发**：`command_argue` 现在把 `.F-01.md.pending` 写入、
   `Ledger.locked()` 内的 `find_event("finding.disputed", fid, review_id)` +
   `append(..., locked=True)` + `os.replace(pending, target)` 放在**同一临界区**；
   锁冲突保留 `.pending` 并退 4；重试按 `(fid, review_id)` 不重复追加，且反证文件
   跟随账本里**已记录**的 reason（不同理由重放不会把文件改成第三份说法）；
   发布失败保留 `.pending` 并点名恢复材料，退 3。
4. **P2 `--json` 账本/内部/用法错误**：`_internal(..., as_json=)`、
   `_ledger_refusal(..., as_json=)` 覆盖所有调用点；`ReviewParser.as_json` 由
   `main` 依据 argv 设置，用法错误也输出单个 JSON（stdout）且 stderr 首行
   `E_FIELD_MISSING:`。`request --json` 遇 `LedgerBusy` 现在 stdout 是一个 JSON 数组。
5. **P2 清理临时文件抛异常**：新增 `_discard()` 单独捕获 `OSError` 并只打印
   `E_INTERNAL:` 诊断；argue 的清理不再覆盖原始码/退出码。
6. **P2 异常分类**：`_ledger_refusal` 只对 `LedgerError` / `EnvelopeError` 且码在
   `code_registry.is_known_reject_code` 里时映射 2/4；其它异常（即使带 `.code`）走
   `E_INTERNAL` / 3。`test_c3` 用真实 `LedgerBusy`，另加“普通 Exception 带
   `.code=E_CAPABILITY` → 3 + `E_INTERNAL`”反例。
7. **argue 路径链接**：先对未 resolve 的 `raw_target` 做 `check_path_links`，
   再 resolve 做容器包含检查，最后才在锁内发布。

## 六问（同 r1，证据用当前行号）

1. 四个 case 是否逐条真判（custom 非零且报不支持 / 四 type 进入 / 写制品被拒 /
   skill 命令经 doctor 真实 parser 无漂移）？有无 skipTest、空断言、自我循环？
2. 能力表是否只在一处判定、越权写入是否拒、是否实际消费 `writes` / `ledger_event()`？
3. `run --type --artifact --root` / `tick --root` 是否符合 DRW-0019 §4.1；`--root` 唯一
   读取基、缺省 `"."`；`--artifact` 不从 root 解析？**相对 root** 是否可用？
4. 惰性导入缺接口是否 exit 2 并点名；签名/返回结构不符；有无裸 ImportError/Traceback/
   静默放行？
5. 有没有让评审写制品/账本？`run` 只写 `<root>/reviews/` 吗？链接/junction/硬链接
   是否还能逃逸？argue 失败是否还可能覆盖既有反证或产生“事件与文件不一致”？
6. 能力基线是否只追加 24 条、既有条目/顺序未变、`ratchet.total=390`、冻结摘要与
   两个计数断言一致？

## 额外检查

- 退出码：拒绝 2 / 内部 3 / 账本锁 4 / 用法 2；首行统一 `E_<CODE>:`。
- `request/argue/waive` payload 过既有 `ledger_shapes` / `ledger_core`；`waive` 要
  operator 授权来源；`tick` 三段 `retry_after` 必须被要求。
- 夹具只新增六个子目录；custom 无合法占位；p2-debt 未动。
- 未碰 `prd/ arch/ drawings/ ledger/ reviews/ skills/`；未对真实根跑 closure。
- 未引入 `ledger` / `codist.ledger` 依赖。

## 输出格式

```
P0=<n> P1=<n> P2=<n>
```

逐条：`[P0|P1|P2] 结论` + `file:line` + 证据 + 影响 + 最小修法。r2 的每条请明确
“已核销 / 未核销”。没有发现写 `P0=0 P1=0 P2=0`。只信源码与合同原文。
