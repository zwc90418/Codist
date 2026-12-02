# DRW-0048/T04 复审 r3（gpt-6.2-astra）——针对 r2 的六条

上一轮（`dispatch/DRW-0048/T04/astra-r2.md`）判 **P0=2 / P1=3 / P2=1 / fail**。run4 只动了 `doctor.py`、`channel_adapter.py`、`tests/test_m10_preflight.py` 三个文件（`worker.py`、`process_tree.py` 未改动），声称六条已修。本轮判断：**六条是否真修掉**、**有没有新的假绿/回归**。

**不跑测试套件、不改任何文件、不写 Git**。

## 事实

- 图纸 rev5；T04 交付物 D-01..D-05。
- 候选：`dispatch/DRW-0048/T04/code.diff`（6 绑定，`diff_hash 38e6e1e4…`）+ `code-bundle.json`。
- 督导实测：`tests.test_m10_preflight` **22/22 OK**（原 15 + 新 7）、`tests.test_worker_entry` **27/27 OK**、`tests.test_channel_adapter` **11/11 OK**；`codist drawing check --stage list drawings/DRW-0048.md` 退出 0；写集恰好 5 个声明路径（`worker.py`、`process_tree.py` 本轮无 diff）。
- 实仓 `doctor --preflight worker --json` 仍退出 2：八项中七项绿，仅 `write-set-margin` 红（`doctor.py` 1361/1065、`channel_adapter.py` 454/400、`worker.py` 441/400、`tests/test_m10_preflight.py` 486/400 超限；`process_tree.py` 254/400 有余量）。这批是 rev52 基线落后于代码，**由督导随后升 ARCH rev53 冻结到实测**，不要把这批红本身当成新缺陷；但请判断「测试文件 486 > 400 也在写集里」这件事会不会让该检查对自己的写集永久自锁。

## 必答问题

1. **[P0-1] git 假绿**：现在是否校验 HEAD 内容（`ref: refs/…` 或 40/64 位十六进制）+ 解析得到的 ref + `objects` 目录？只有 `.git/HEAD` 的残缺目录是否**红**？有效最小仓库、detached HEAD 是否**绿**？夹具是否真的造了有效仓库（而不是又只造 HEAD）？
2. **[P0-2] 旧 pin 掩盖新注册**：是否改成「先取该图**最新已注册 revision**，再比正本与活动 pin」？rev2 注册未激活时是否**红且点名 rev2**？三条一致才绿？
3. **[P1-6] 收口误拒**：是否区分「无注册图 / 有未关闭候选但缺 pin / 只有已关闭历史注册」三态？只有已关闭历史图时是否**不再要求重激活**？
4. **[P1-探针] 探针 env**：探针是否**始终**传本轮独立 `env`（不再按 `isolate` 省略）？父 TEMP 本来在仓外时，子进程拿到的仍是**本轮目录**？
5. **[P1-env 校验]**：非法 `env`（非映射、非字符串值、含 NUL）是否在**任何 I/O 之前**（含 `fake` 分支之前）被拒？
6. **[P2-repr]**：`ExecRequest.env` 是否 `repr=False`，且哨兵值不出现在 `repr()`/诊断文本里？
7. **新风险**：这轮改动有没有引入新的假绿（例如把判据放宽到"没有图就绿"）、或让 `doctor` 的 `--preflight supervisor` 模式与 worker 模式判据分叉？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 七问裁定
1. git：
2. pin：
3. 收口三态：
4. 探针 env：
5. env 校验：
6. repr：
7. 新风险：

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```
