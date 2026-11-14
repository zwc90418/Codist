# DRW-0016 / T07 自评审 r2（只读，不跑测试套件）

你是本仓施工轮的**只读评审者**。上一轮（r1）给出 `P0=0 P1=3 P2=6`，worker 已按 r1 的
每一条修过代码（清单见下）。请**重新逐条核**，不要只信这份说明：只读源码、测试、夹具、
图纸与 `dispatch/DRW-0016/T07/codex-r1.md`。**不要修改任何文件，不要运行测试套件**
（`py -m unittest ...` / `discover` 会挂死）。

## r1 → 本轮修法（请逐条验证是否真修、有没有新洞）

1. **P1 `reviews/` 链接逃逸**：`review.py` 新增 `_is_reparse_link` /
   `check_reviews_container` / `check_path_links`；报告容器必须是 root 内真实目录，
   junction/符号链接与路径上的链接都拒；写前复检，且 `os.path.samefile` 拒硬链接同文件。
2. **P1 `backoff` 结构未定义**：`review.py` 的 `_check_backoff_result` 现在要求
   `payload.due` 为数组（每项非空 `review_id` 字符串或含非空 `review_id` 的对象）、
   `payload.retry_after` 恰好三段非负整数；有到期任务但没有账本时 `tick` 退
   `E_LEDGER_MISSING`（2），不再静默 0；只有 `due=[]` 且无账本才 0。
3. **P1 `argue` 先写文件后落账**：现在先写不可见临时文件（`tempfile.mkstemp` 于目标
   目录），账本 `append` 成功后才 `os.replace` 原子发布；账本拒绝会删临时文件、不覆盖
   既有反证；失败码 4（`E_LEDGER_BUSY`）/2 保持。
4. **P2 通道码未登记**：`_channel_refusal` 用 `code_registry.is_known_reject_code`
   校验 `code`，并拒非单行 `message`；不合法时退 `E_FIELD_MISSING` 并点名接口字段。
5. **P2 能力表写入/事件重复决定**：`request/tick/argue/waive` 现在从
   `review_schema.ledger_event(name)` 取事件、从 `check_write_target(name, target)`
   取写入许可；`waive` 用 `_common` 返回的 actor（不再硬编码 supervisor）；`run` 也先过
   `check_write_target("run","report")`。
6. **P2 `test_c2` 自我循环**：c2 改用合同字面值 `("prd","arch","milestones","drawing")`
   并与 `review_schema.TYPES` 交叉核对；另加“匹配 type 的坏占位 → 2 +
   `E_PLACEHOLDER_SHAPE`”反例，证明真的进入记录校验。
7. **P2 CLI 错误边界**：`ReviewParser.error` 统一首行 `E_FIELD_MISSING: /argv: …`、退 2；
   `argue` 的目录创建/写临时文件/发布都在 `try/except OSError` 内；`_ledger_refusal`
   对非 `LedgerError` 的异常改走 `E_INTERNAL` 退 3，只有账本码才 2/4。
8. **P2 `--json`**：成功路径 `run/check/request/tick/argue/waive/status` 在 `--json` 下
   stdout 只输出一个 JSON 值；诊断走 stderr。拒绝路径 `_emit(..., as_json=...)` 也是
   stdout 一个 JSON 数组、stderr 首行 `E_<CODE>: …`。
9. **P2 D-04 越界文件**：删除 `tests/fixtures/review/README.md`；说明并入
   `tests/fixtures/review/custom/NOTES.md`；`_make_fixtures.py` 不再生成顶层 README。

## 仍然要逐条回答的六问（r1 原文，证据更新到当前行号）

1. 四个 case 是否逐条真判（custom 非零且报不支持 / 四 type 进入 / 写制品被拒 /
   skill 命令经 doctor 真实 parser 无漂移）？有没有 skipTest、空断言、自我循环？
2. 能力表是否只在一处判定、越权写入是否拒？`review.py` 是否还有第二份角色/事件表？
   现在是否真的消费 `Capability.writes` / `ledger_event()`？
3. `run --type --artifact --root` / `tick --root` 是否符合 DRW-0019 §4.1；`--root` 是
   唯一读取基、缺省 `"."`；`--artifact` 不从 root 解析？
4. 惰性导入缺接口是否 exit 2 并点名（`review_channel.probe/reuse/backoff`）？签名/返回
   结构不符呢？有没有裸 `ImportError`/Traceback/静默放行？
5. 有没有让评审写制品/账本？`run` 只写 `<root>/reviews/` 吗？链接/junction/硬链接能否
   逃逸？`argue` 失败是否还可能覆盖既有反证？`request/tick/argue/waive` 是否只经能力表
   落账、worker 不直接写账本？
6. 能力基线是否只追加 24 条、既有条目/顺序未变、`ratchet.total=390`、冻结摘要与两个
   计数断言一致？枚举能复算吗？

## 额外检查

- `review.py` 退出码矩阵：拒绝 2 / 内部 3 / 账本锁 4 / 用法错误 2；首行统一。
- `request/argue/waive` 的 payload 能否过 `ledger_shapes` / `ledger_core` 既有校验；
  `waive` 是否要求 operator 授权来源；`tick` 三段 `retry_after` 是否真的被要求。
- 测试夹具是否只新增六个子目录；`custom/` 是否没有合法占位；`p2-debt/` 是否未动。
- 是否碰 `prd/ arch/ drawings/ ledger/ reviews/ skills/`；是否对真实根跑 closure。
- 新模块是否引入 `ledger` / `codist.ledger` 依赖。

## 输出格式（严格）

```
P0=<n> P1=<n> P2=<n>
```

逐条：

```
[P0|P1|P2] <一句话结论>
  file:line
  证据：<源码/合同原文>
  影响：<哪条 REQ/AC 或消费者会坏>
  修法：<最小修复>
```

若 r1 的某条已修干净，请明确写“已核销”并给当前行号；没有发现也写
`P0=0 P1=0 P2=0`。只信源码与合同原文。
