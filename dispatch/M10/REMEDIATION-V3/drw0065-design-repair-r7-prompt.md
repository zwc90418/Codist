# DRW-0065 第七轮设计链修复 worker 提示词

你是 code worker，模型固定为 `gpt-6.2-sol`， reasoning effort `high`。本班职责：修复 DRW-0065 注册前设计链的 4 项缺口，补离线测试并更新证据；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 先读

1. 完整阅读 `AGENTS.md` 与 `docs/roles/WORKER.md`。
2. 完整阅读 `dispatch/DRW-0065/dry-run-prompt.md` 的 58 份强制材料及其清单；大文件分段读完，不得只读摘要。
3. 完整阅读 `.tmp/recovered_drw0065_dry_run_answer_r7.json`。它是第七轮已恢复的终态答案，共 4 项缺口；其中两份材料哈希是模型转写错误，不是仓库缺陷，不得通过改材料来迁就错误答案。
4. 完整阅读 `dispatch/DRW-0065/dry-run-gap-closure.md`、`drawings/DRW-0065.md`、`.tmp/run_drw0065_bootstrap_with_snapshot.py`、`.tmp/check_drw0065_host_scan.py`、`.tmp/drw0065_host_identity.py`、`.tmp/register_drw0065.py`、`.tmp/run_drw0065_dry_run.py`、`.tmp/build_drw0065_upstream_evidence.py` 及两份离线测试。

## 必须修复的 4 项

### G1：override 窄窗口跨进程重试

当前 `load_preconditions()` 把本次 bootstrap 的 PID/PPID/launcher/entrypoint 放进返回值，`verify_snapshot()` 在重试时重新采集并比较整个对象。override 已写而 activation 未写时换进程重试，会因 PID 变化误拒。

要求：
- 稳定前置条件只包含令牌指纹、原始宿主扫描证据、impact r2、账本/pin/源码哈希等跨进程不变量。
- 首跑进程证据原样保存在快照中；重试时单独记录新进程，不拿新 PID 与旧 PID 比较。
- 继续严格核对令牌、原始活动 pin、物理头、`override.prev_hash`、override 未被消费和 impact r2。
- 批准的 `.tmp/remediation_v3_bootstrap.py` 字节不得改变。

### G2：宿主零错误证明必须显式、同字节、可识别漂移

当前用 `not errors` 判断，字段缺失/null 也会通过；校验与哈希分别读文件；扫描只存数量，无法识别受保护路径漂移。

要求：
- `protected.errors` 与 `snapshot.errors` 必须显式等于空列表，缺失/null/其他值一律拒绝。
- 扫描与 impact 文件各读取一次原始字节，用同一份字节完成 JSON 校验和 SHA-256。
- 宿主扫描记录完整、可复核的受保护路径快照（官方 `_protected` 路径集合与 `_snapshot` 指纹映射），不得只存数量。
- bootstrap 锁内重算官方 `_protected`/`_snapshot` 并与扫描记录精确比较；任何新增、删除、修改或错误即拒绝激活。
- 不得修改 `src/codist/worker.py` 或其它生产代码来放宽扫描。

### G3：干跑候选全文与材料清单绑定

官方 `dry_run.run` 记录只含机器块 `drawing_hash`，同机器块正文变化后旧干跑仍可能放行。

要求：
- 在不修改生产 `src/codist/dry_run.py` 的前提下，增加官方干跑旁的候选绑定 sidecar（建议 `dispatch/DRW-0065/dry-run-candidate-binding.json`）。
- sidecar 必须绑定：候选全文 SHA-256/bytes_len、机器块 drawing_hash、prompt SHA-256、批准材料清单、答卷 SHA-256、正式 `dry-run.md` SHA-256、`gaps=[]` 事实。
- sidecar 只能在官方 `dry_run.run` 成功返回后写入，不能在模型只读执行期间写仓库。
- 注册入口在首钉报告校验和官方注册前，必须核对 sidecar 与当前候选全文、当前批准材料清单、当前正式干跑记录完全一致；缺 sidecar、旧候选、旧材料或非零缺口即拒绝。
- 增加离线测试覆盖正文变化、材料变化、缺 sidecar、非零 gap 的拒绝。

### G4：更新上游证据

`.tmp/build_drw0065_upstream_evidence.py` 生成的 `dispatch/DRW-0065/upstream-evidence.json` 仍引用旧 candidate hash、旧 wrapper hash/@2 和旧脚本字节。

要求：
- 更新生成器并将证据重建为当前字节；snapshot wrapper 描述改为实际 @3 契约。
- files 列表覆盖当前候选、wrapper、两份测试、host identity、扫描入口、注册入口、干跑 runner/sidecar 生成逻辑等本轮实际材料。
- 保留 seq 2021/2022/2023 与真实账本头；list 诊断必须如实记录当前 gaps/待评审状态，不得伪造通过。
- 最终证据封存前重新生成，确保其文件哈希与评审包一致。

## 写集与禁写集

允许修改：
- `.tmp/register_drw0065.py`
- `.tmp/run_drw0065_bootstrap_with_snapshot.py`
- `.tmp/check_drw0065_host_scan.py`
- `.tmp/drw0065_host_identity.py`
- `.tmp/run_drw0065_dry_run.py`
- `.tmp/build_drw0065_upstream_evidence.py`
- `.tmp/build_drw0065_dry_run_prompt.py`
- `.tmp/build_drw0065_review_prompt.py`
- `.tmp/test_drw0065_registration_review.py`
- `.tmp/test_drw0065_bootstrap_snapshot.py`
- 必要时新建仅服务于上述修复的 `.tmp/test_drw0065_*` 与 `.tmp/drw0065_*`
- `drawings/DRW-0065.md`（未注册候选）
- `dispatch/DRW-0065/**`
- `dispatch/M10/REMEDIATION-V3/status.md`
- `dispatch/M10/REMEDIATION-V3/drw0065-design-repair-r7-prompt.md`
- `docs/TODO.md`
- `.tmp/remediation-v3-safe-commit-files.txt`

硬禁止：
- `.tmp/remediation_v3_bootstrap.py`（批准字节不可改）
- `src/**`、`tests/**`（不得改生产代码或既有测试）
- `ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`、`drawings/archive/**`
- `dispatch/DRW-0064/**`、`dispatch/M10/status.md`
- `run/**`、`.git/**`、`.codist/**`
- 任何 Git 写操作、官方注册/激活/派工/评审、正式干跑。

声明写集不是允许列表；如需新增文件，必须落在上述设计链修复范围并说明理由。不得借修复之名改 T01 生产实现。

## 验证

至少执行并记录：
1. `python -X utf8 .tmp/test_drw0065_registration_review.py -v`
2. `python -X utf8 .tmp/test_drw0065_bootstrap_snapshot.py -v`
3. 对所有修改的 Python 文件做 `ast.parse`。
4. 解析 `drawings/DRW-0065.md`，确认无 findings、forbidden 无重复，并核对新增宿主路径仍命中 forbidden。
5. 重建 `dispatch/DRW-0065/dry-run-prompt.md`，确认材料路径/SHA-256 与注册入口单一清单一致。
6. 重建 `dispatch/DRW-0065/upstream-evidence.json`，确认 candidate/wrapper/tests/scanner/register 等文件事实为当前字节。

不要运行正式干跑、不要启动宿主全量扫描自测（避免与后续官方只读快照并发写盘）、不要调用评审模型。

## 最终报告

将最终答复写入 `dispatch/M10/REMEDIATION-V3/drw0065-design-repair-r7.md`，包含：
- 4 项缺口逐条处置位置；
- 实际修改文件清单；
- 每条验证命令、退出码与关键结果；
- 当前候选 SHA-256/bytes_len/drawing_hash；
- 尚未完成或需要督导注意的事项。
不得声称已通过官方干跑、首钉评审或注册。
