# B32 F-06 全矩阵闭合：persisted/内存/授权双向对称守卫

你是本仓施工 worker。按 `dispatch/M10/toolfix-b32/design.md` §9 完成 astra r4 组合 P1 与调查发现的对偶反例。允许写：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

禁止修改 state 两文件、T02 冻结五文件、`worker.py`、`supervisor_wake.py`、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`。不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审，不创建 `report.md`。

## 必读

- `dispatch/M10/investigation-b32-f06-matrix.md`
- `dispatch/M10/toolfix-b32/astra-r4.md`
- `dispatch/M10/toolfix-b32/design.md` §9
- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`

## 必须实现

仅原地替换 `BundleProducer._snapshot` 两行，净增 0 行，`supervisor_bundle.py` 保持 ≤400 行：

1. 缺 `ca-*` 分支：内存标记非空，或 `st.load_persisted_baseline(task, dispatch_id, run_id)` 返回非 `None` 且含 `cumulative_bundle_sha256` 键，抛现有 `E_REVIEW_RECORD_STALE /host-state: cumulative baseline marker requires dispatch authorization`。必须用“键存在”判断，兼防 `null`；`doc is None` 的普通未注册路径保持原行为。
2. 有 `ca-*` 分支：保持 root、round、identity 判序；在内存标记比较后追加 persisted baseline 存在性与同值校验。`doc is None` 或 `doc.get("cumulative_bundle_sha256") != digest` 均抛现有 `E_REVIEW_RECORD_STALE /host-state: cumulative authorization does not match baseline marker`。
3. 所有拒绝必须在 `_scan_worktree`、快照物化、门禁、admission、发布、round claim 与评审调用之前。不得改 state schema、记录格式或正式 `cs-* → wrap_execute → ca` 时序。

## 测试要求

先补回归并保留修复前红输出，再改生产代码：

- 缺授权平面：删除 `ca-*` 并制造真实 delta 后，把同身份 `M=None` 的 `other` 加入现有热/recover 回归；覆盖 persisted 标记同值、异值、`null`，断言 `_scan_worktree` 0 次、零 admission/round claim、评审 0 次、原累计 bundle/diff 字节不变。
- 有授权平面：合法 `ca-*` 与内存同值标记在场时，将 persisted baseline 分别改为无标记、异值、删除、异身份，断言扫描前拒绝、零 admission/claim、评审 0 次。
- 保留普通无授权零改动 `/changed` 与真实 delta 正常发布正例；保留无 persisted baseline 的普通测试路径。
- 保留正式累计端到端、Windows 锁、冷重放 1 次、round 2/3、跨身份、请求首绑、未知结果、门禁与快照隔离回归。
- 测试辅助必须显式区分普通与累计派工，不得用同一 baseline 先普通后累计。

## 命令与原始证据

使用 `E:\python\python.exe -X utf8`，设置 `PYTHONPATH=src`：

```bat
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/57-r4-red.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/58-r4-unittest-bundle.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/59-r4-unittest-bundle-state.out 2>&1
E:\python\python.exe -X utf8 -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines())); print(len(Path('src/codist/supervisor_bundle_state.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/60-r4-line-count.out 2>&1
E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md > dispatch/M10/toolfix-b32/run/61-r4-arch-check.out 2>&1
```

施工前后各运行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`，保存为 `dispatch/M10/toolfix-b32/run/62-r4-t02-before.out` 与 `63-r4-t02-after.out`。

## 交付

写 `dispatch/M10/toolfix-b32/implementation-r4.md`：首行 `STATUS: done/blocked`，列两处守卫的 file:line、红→绿证据、命令退出码、行数、T02 五文件/bundle/diff 未变证明、未触碰文件与未写 Git。

**不要创建 `report.md`，不要自评审。**
