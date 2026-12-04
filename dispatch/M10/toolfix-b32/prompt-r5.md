# B32 F-06 孤立签名基线守卫：有界故障模型最终修复

你是本仓施工 worker。按 `dispatch/M10/toolfix-b32/design.md` §10 完成 astra r5 孤立 `bl-*` P1。允许写：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

禁止修改 state 两文件、T02 冻结五文件、`worker.py`、`supervisor_wake.py`、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`。不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审，不创建 `report.md`。

## 必读

- `dispatch/M10/investigation-b32-f06-orphan.md`
- `dispatch/M10/toolfix-b32/astra-r5.md`
- `dispatch/M10/toolfix-b32/design.md` §10
- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`（只读）
- `tests/test_supervisor_bundle.py`

## 必须实现

仅原地替换 `BundleProducer._snapshot` 第 259 行，净增 0 行，`supervisor_bundle.py` 保持 ≤400 行；第 263 行与 state 文件不改。

缺 `ca-*` 分支：

1. 内存标记非空时直接按现有错误拒绝，不读磁盘。
2. 内存无标记时先调 `load_persisted_baseline`；返回非 `None` 时使用该已验签记录。
3. 返回 `None` 时，直接 `_read_signed` 同身份 `bl-*`，必须显式 `expected_schema=_state.BASELINE_SCHEMA`、`limit=_state.MAX_BASELINE_BYTES`。
4. 对取得的 doc 显式核对 `(task,dispatch_id,run_id)`；异身份报现有 `E_REVIEW_RECORD_STALE /host-state: persisted baseline identity mismatch`。
5. 内存标记非空或 doc 含 `cumulative_bundle_sha256` 键（含 `null`/非法值）时，报现有 `E_REVIEW_RECORD_STALE /host-state: cumulative baseline marker requires dispatch authorization`。
6. 只有内存无标记且 doc 为 `None` 或同身份无标记普通 baseline 时才进入普通提取。不得创建宿主目录或密钥，不得改变冷恢复对 `mreg-*` 的要求。

## 测试要求

先补回归并保留修复前红输出，再改生产代码：

- 删除 `ca-*` 与 `mreg-*`，保留孤立 `bl-*`：标记同值、异值、`null`、非法串均在扫描前拒绝。
- 孤立 `bl-*` 被同仓异身份无标记签名记录顶替：报 identity mismatch；异身份有标记同样拒绝。
- 孤立 `bl-*` 截断、缺 mac、伪 mac、异 schema、缺 host.key：均 fail-closed。
- 有授权平面补 `mreg-*` 缺失子例：合法 `ca-*`、内存同值、孤立同值 `bl-*` 仍在时仍拒绝。
- 普通正例：真正未注册实例、`register_managed_dispatch(..., baseline_doc=None)`、已注册普通派工、仅丢 mreg 但留无标记 bl，均保持零改动 `/changed` 与真实 delta 发布评审 1 次。
- 保留既有 22+7 回归、正式累计端到端、Windows 锁、冷重放、round 2/3、跨身份、首绑、未知结果、门禁与快照隔离。

## 命令与原始证据

使用 `E:\python\python.exe -X utf8`，设置 `PYTHONPATH=src`：

```bat
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/69-r5-red.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/70-r5-unittest-bundle.out 2>&1
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/71-r5-unittest-bundle-state.out 2>&1
E:\python\python.exe -X utf8 -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines())); print(len(Path('src/codist/supervisor_bundle_state.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/72-r5-line-count.out 2>&1
E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md > dispatch/M10/toolfix-b32/run/73-r5-arch-check.out 2>&1
```

施工前后各运行一次 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')`，保存为 `dispatch/M10/toolfix-b32/run/74-r5-t02-before.out` 与 `75-r5-t02-after.out`。

## 交付

写 `dispatch/M10/toolfix-b32/implementation-r5.md`：首行 `STATUS: done/blocked`，列单行守卫的 file:line、红→绿证据、命令退出码、行数、T02 五文件/bundle/diff 未变证明、未触碰文件与未写 Git。

**不要创建 `report.md`，不要自评审。**
