STATUS: done

# B32 施工记录

两组离线测试共 17 项通过，`src/codist/supervisor_bundle.py` 实测 400 行。带文件参数的架构检查退出 0。端到端用例通过受管派工入口生成真实桥回执和 worker 自动收据，评审只调用一次。

## 改动文件与关键接缝

- `src/codist/supervisor_bundle.py:160` 按已验证账本和注册 drawing 读取权威 declared 与活动 pin。`src/codist/supervisor_bundle.py:174` 提供宿主 API `authorize_cumulative_bundle(root, task=..., bundle_sha256=...)`。调用方须传入预期 SHA-256。API 核对仓外签名 `pub-*`、canonical bundle、材料、diff 与完整工作树指纹，再以独占写签署授权。
- `src/codist/supervisor_bundle.py:267` 先提取真实 delta。只有空 delta 查询授权。找不到授权时保留 `E_FIELD_OUT_OF_RANGE`、`/changed` 和原文 `no real workspace changes since round baseline`。有授权时核对当下指纹、派工基线指纹、任务、declared、drawing pin、bundle 与 diff。材料键包含累计包摘要和确定的采纳条目。
- `src/codist/supervisor_bundle.py:181` 在完整只读快照里核对并物化材料字节。`src/codist/supervisor_bundle.py:288` 实跑门禁，并对照原 `code_facts`，比较时排除派生字段 `diff_path` 和 `undeclared`。同请求重放也实跑。原 `at` 和 `code_facts` 进入 admission 与 `src/codist/supervisor_bundle.py:231` 的发布路径。该路径对已有累计包和 diff 做固定目录下的字节回读，复用原签名发布记录。
- `src/codist/supervisor_bundle.py:318` 通过既有 admission、round claim、completion 与报告绑定校验冷重放。`src/codist/supervisor_bundle.py:338` 仍以已落盘且身份匹配的真实桥回执确认完成轮。
- `tests/test_supervisor_bundle.py:812` 覆盖只读门禁、评审一次、文件与发布签名逐字节一致、真实桥回执、worker 收据及冷热重放。`tests/test_supervisor_bundle.py:905` 覆盖无授权、授权幂等及冲突、跨任务或派发拒绝、请求首绑及未知结果禁重跑。`tests/test_supervisor_bundle.py:952` 覆盖材料、declared、drawing pin 漂移与门禁假绿。

## 仓外签名记录

| 记录 | 签名载荷 |
| --- | --- |
| `ca-*.json`，由 `state_name("ca", task, bundle_sha256)` 定址 | `schema="codist/bundle-cumulative-authorization@1"`、`task`、`bundle_sha256`、`workspace_fp`、`declared`、`drawing_pin` |
| `cu-*.json`，由 `state_name("cu", task, bundle_sha256)` 定址 | `schema="codist/bundle-cumulative-consumption@1"`、`task`、`bundle_sha256`、`dispatch_id`、`run_id` |

两种记录都由现有 `HostBundleState` 附加 `repo_id` 和 HMAC `mac`。授权同键同载荷幂等，内容冲突拒绝。消费记录在进入门禁前原子创建，键内没有派发身份，所以同一授权下其它 dispatch 或 run 会命中同一文件并因载荷不同被拒。已准入请求重放须读取原消费记录。门禁失败时，该记录仍绑定首次领用的 dispatch/run。

## 证据

命令在仓库根执行，环境为 `PYTHONPATH=src`。表中链接为原始 stdout 和 stderr。

| 命令 | 退出码与结果 | 原始输出 |
| --- | --- | --- |
| `python -m unittest tests.test_supervisor_bundle -v` | 0，11 项通过 | [01-unittest-bundle.out](run/01-unittest-bundle.out) |
| `python -m unittest tests.test_supervisor_bundle_state -v` | 0，6 项通过 | [02-unittest-bundle-state.out](run/02-unittest-bundle-state.out) |
| `python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))"` | 0，400 行 | [03-line-count.out](run/03-line-count.out) |
| `python -m codist.arch check` | 2，当前 CLI 要求提供 `file` | [04-arch-check.out](run/04-arch-check.out) |
| `python -m codist.arch check arch/ARCH-0001.md` | 0，架构检查通过，保留 planned 装载及预算告警 | [05-arch-check-file.out](run/05-arch-check-file.out) |

施工中复跑了表中相同命令，保留以下原始输出。

- 首次 bundle 测试退出 1，新增端到端用例在真实桥回执复现零改动原拒绝。草稿复跑退出 1，既有并发用例遇到一次 Windows `host.key` 共享冲突。 [先红输出](run/00-red-unittest-bundle.out) · [草稿输出](run/00-draft-unittest-bundle.out)
- 中间版两组测试因语法错误各退出 1，随后已修正。同批行数命令退出 0，输出 401。 [bundle 输出](run/00-interim-01-unittest-bundle.out) · [state 输出](run/00-interim-02-unittest-bundle-state.out) · [行数输出](run/00-interim-03-line-count.out)
- 后续两组候选测试均退出 0。行数命令退出 0，输出 401，带文件参数的架构检查因行数门禁退出 2。修正行数后取得上表的终版结果。 [bundle 输出](run/00-candidate-01-unittest-bundle.out) · [state 输出](run/00-candidate-02-unittest-bundle-state.out) · [行数输出](run/00-candidate-03-line-count.out) · [架构输出](run/00-candidate-05-arch-check-file.out)

对 T02 只读核验。现有 `code-bundle.json` SHA-256 为 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`，`task.diff` 和五个文件的 SHA-256 均与原包匹配。

未改 `src/codist/supervisor_bundle_state.py`、其它源码及 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`.codist/`。未运行全仓套件、未启动真实督导进程、未调用自评审、未创建 `report.md`。没写 Git。
