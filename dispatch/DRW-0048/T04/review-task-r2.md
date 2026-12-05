# DRW-0048/T04 复审（gpt-6.2-astra）——针对 r1 fail 的逐条复核

你是独立只读评审。上一轮（`dispatch/DRW-0048/T04/astra-r1.md`）判 **P0=0 / P1=7 / P2=2 / fail**。
图纸已升 **rev5**（写集 3 → 5 个文件），run3 按你上轮的每一条改了一遍。本轮只判断：**上轮的问题是否真被修掉**，以及**修的过程中有没有引入新问题**。

**不跑测试套件、不改任何文件、不写 Git**；只读代码与证据。

## 事实

- 图纸：`drawings/DRW-0048.md` **rev5**；T04 交付物 D-01..D-05；新增 `authority_of: channel_adapter#execute, process_tree#_run_tree` 与 wiring W-11/W-12。
- 候选实现：`dispatch/DRW-0048/T04/code.diff`（6 个绑定，`diff_hash 81f58a0d…`）+ `code-bundle.json`。
- 督导实测（我自己跑的，非转述）：
  - `tests.test_m10_preflight` **15/15 OK**；`tests.test_worker_entry` **27/27 OK**（上轮此处 22 失败 / 8 error，已修）；`tests.test_channel_adapter` **11/11 OK**。
  - 实仓 `doctor --preflight worker --json` 退出 2：**八项里七项绿**，唯一红项 `write-set-margin`（`doctor.py` 1292/1065、`channel_adapter.py` 431/400、`worker.py` 441/400；`process_tree.py` 254/400 有余量、测试文件 384/400 有余量）。这批红是 rev52 基线落后于代码，由督导随后升 ARCH rev53 清账。
  - `codist drawing check --stage list drawings/DRW-0048.md` 退出 0。
- 上轮你自己留的判断：P1-2「应在实际 spawn 边界传独立 env，或申请调整接缝；若现写集不允许，申请调整」。rev5 正是按此扩了 `channel_adapter.py` 与 `process_tree.py` 两处接缝。

## 必答问题（逐条对上 r1 的 finding）

1. **P1-1 git 检查不再 spawn**：现在是否**完全不起子进程**就能判定工作树、merge/rebase/cherry-pick？非 Git 根 + `fake` 通道时是否合理报「不适用」而不是误拒或误放？有没有新用例证明「仅 git 失败」时通道零 spawn、账本零事件？
2. **P1-2 父进程环境不再改写**：`TEMP/TMP/TMPDIR` 是否真的只在 spawn 边界作为 `env` 传给 `Popen`？父进程 `os.environ` 在派工**期间**（通道尚未返回时）是否保持不变？旧调用（不传 `env`）是否行为等价？
3. **P1-3 探针同源**：`ChannelAdapter._live` 的探针请求是否也拿到仓外 TEMP？有没有「探针拿到继承的仓内 TMP」的剩余路径？
4. **P1-4 审批形状**：不完整审批（缺 `by`/`at`/`capability_ref`、`lines` 非正整数或 ≤ `LINE_LIMIT`）是否**拒绝**且给 fix？完整审批是否放行？是否与 `arch_ratchet._valid_approval` 一致（不是第二套判据）？
5. **P1-5 review-model**：是否按通道实判（`fake` → 可用；`custom-cli` → 解析 `argv[0]`；`codex/agy/dsh` → 各自既有判定），不再按「通道名 = PATH 程序」？是否**没有**为此启动真实模型探针？
6. **P1-6 drawing-pin**：无注册图 → 不适用；有注册图但无有效 pin / 正文与注册不一致 → 拒绝并给可执行 fix？会不会把「注册了但还没激活」的图误报成绿？
7. **P1-7 temp 无副作用**：是否先在内存里排除仓内候选，再只对仓外候选做写探针？有没有用例证明仓内 TEMP 时**不发生试写**？
8. **P2-8/P2-9 与回归**：清单路径是否做了根内 + 非链接校验？`tests.test_worker_entry` 由判据修正而全绿（而不是改测试）？`process_tree` 的改动是否只加可选 `env`、缺省逐字节等价、Windows job object / Linux owner 逻辑未动？
9. **新风险**：扩到 `channel_adapter`/`process_tree` 后，有没有引入新的环境泄漏（例如 `env` 里带父进程敏感变量、或 `env` 缺省时丢失继承变量）、或让 `ExecRequest` 的校验变松？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 九问裁定
1. P1-1 git 不再 spawn：
2. P1-2 父进程不变：
3. P1-3 探针同源：
4. P1-4 审批形状：
5. P1-5 review-model：
6. P1-6 drawing-pin：
7. P1-7 temp 无副作用：
8. P2-8/P2-9 与回归：
9. 新风险：

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
