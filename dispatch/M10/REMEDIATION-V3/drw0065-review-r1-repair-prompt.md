# DRW-0065 首钉评审 r1 缺陷修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：关闭首钉评审 r1 的全部 6 项 P1 与 1 项 P2，补离线测试并更新图纸/证据；不派工、不验收、不签字、不注册、不激活、不写 Git。

## 先读

1. 完整阅读 `AGENTS.md`、`docs/roles/WORKER.md`、`docs/roles/REVIEWER.md`。
2. 完整阅读失败答卷 `dispatch/DRW-0065/review-answer.json`，逐条理解 7 项 finding。
3. 完整阅读 `dispatch/M10/REMEDIATION-V3/drw0065-agy-investigation-r1.md`、`dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.md`。
4. 完整阅读当前 67 份材料与所有将修改的脚本、测试、图纸；不得只凭本提示词改文件。

## 必须关闭的 7 项

### F1（P1）：锁内重操作与子进程

现状：bootstrap 包装器在 adhoc/账本写锁内调用 `verified_events()` 全量验链并启动 `whoami`；评审启动器在账本写锁内运行官方 `codist.review check`。违反 REQ-87 / ARCH rev76 §6。

要求：
- 宿主身份采集、全量验链、官方评审检查全部移到写锁外。
- bootstrap 在锁外预采集身份与 physical history；锁内只消费官方 `gate_view()` 已产生的 verified physical history。可用受控 CapturingLedger 子类/工厂记录官方 `gate_view()` 返回值，禁止再调用第二套全量验链。
- 同一进程令牌在锁内不再启动 `whoami`；使用锁外采集并绑定扫描令牌。
- 评审先原子发布临时正式报告，在锁外跑 `codist.review check`，再重新取账本锁复核输入/报告字节未变后写 binding。检查失败清理报告/binding。
- 保留 override/activation 因果、零在途、hold、租约与授权复核。

### F2（P1）：重试直读账本段与固定 first_seq

现状：包装器直接打开 `ledger/current.jsonl`，固定 `first_seq=1` 重建 HEAD 指纹。违反 REQ-47，切段后误拒。

要求：
- 删除包装器对账本段文件的直接读取与固定首序号假设。
- 使用官方 Ledger API/记录证明：原快照 physical 前缀 + 唯一精确 override 后缀；使用官方 HEAD 读取结果与实际 physical 尾核对 `segment/last_seq/last_hash`，不得由消费者重建 HEAD 字节。
- 通用保护快照比较可排除 `ledger/current.jsonl` 与 `ledger/HEAD.json` 两项，但必须由上述官方证明覆盖；其它 ledger 路径指纹仍严格比较。
- 增加非 1 首序号/切段元数据夹具，证明不依赖 `first_seq=1`。

### F3（P1）：全量 coverage 只验汇总，未逐项判断

现状：答卷只声明 214/240/T01 汇总，宿主直接装配全部 coverage；不能证明逐项判断。

要求：
- 首钉答卷新增 `requirements` 与 `acceptance` 逐项映射，键必须精确等于注册 PRD rev54 的全部 REQ/AC。
- 每项至少含 `verdict`、`reason`、`evidence`；判定闭集、理由非空、证据位置非空且格式合法。
- 宿主逐项校验，只有全部项通过才从已验键派生 coverage；漏项、多项、非法 verdict、空理由/证据即拒绝。
- 四问与 AC-238 施工验收判级继续单列，不得用逐项冲突检查替代。

### F4（P1）：独立性由常量声明

现状：组装器固定 `independence_declared=true`，没有绑定候选作者与评审执行身份。

要求：
- 宿主从评审临时日志解析真实 reviewer session id 与 `sandbox: read-only`。
- 宿主从路线 A 修复日志解析候选最后作者 session id；两者必须非空且不同，否则拒绝。
- review binding 绑定候选作者 session、reviewer session、实际只读策略、候选/答卷/报告哈希与时间序；注册入口密封复核。
- 不使用“作者未知即通过”。

### F5（P1）：claims CLI 提前拒绝出口漏测

现状：D-09 承诺内置码与 fix 进入 stderr 首行，但 W-02/C-06/C-10/C-17 只覆盖能进入普通 target 校验的输入；claims 文件缺失/不可解析的提前返回未覆盖。

要求：
- 更新 D-09、W-02、C-06、C-10、C-17 及对应 expect/done_when，增加文件缺失、文件不可解析两个真实 CLI 输入。
- 分别声明原退出码、stderr 首行 `{code}: {detail}`、可执行 fix、既有 stdout 行为；文件错误修法与普通 target 形状错误修法必须区分。
- 不改变 AC-238 既有五条绿命令与退出码；用同一测试方法增加子例。

### F6（P1）：reviewer 3600 秒超过 REQ-19 15 分钟

要求：
- 首钉评审 subprocess timeout 改为 900 秒，绑定并记录 `review_budget_s=900`，实测超时即失败。
- 不把 code worker 的 3600 秒实验授权扩展给 reviewer；T01 code worker 预算保持独立。
- 如模型未在 900 秒内完成，停下报告，不自行延长。

### F7（P2）：X-07/X-08 断言超出 C-16/C-17 收据

要求：
- X-07 只断言 C-16 的 W-01 拒绝行为；X-08 只断言 C-17 的 W-02 拒绝行为。
- 整模块结论保留在 X-09/C-15；不增加命令、不豁免。

## 同步更新

- 更新 `drawings/DRW-0065.md` 正文与机器块，保持候选未签字。
- 更新 `.tmp/run_drw0065_bootstrap_with_snapshot.py`、`.tmp/run_drw0065_review.py`、`.tmp/build_drw0065_review_prompt.py`、`.tmp/register_drw0065.py` 及两份测试。
- 更新 `dispatch/DRW-0065/dry-run-gap-closure.md`、`dispatch/M10/REMEDIATION-V3/status.md`、`docs/TODO.md`。
- 最终重建 `dispatch/DRW-0065/upstream-evidence.json` 与 `dispatch/DRW-0065/dry-run-prompt.md`。

## 硬禁止

- 不修改 `src/**`、`scripts/**`、`tests/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`drawings/REGISTRY.json`、`drawings/DRW-0064.md`。
- 不修改 `.tmp/remediation_v3_bootstrap.py` 字节。
- 不运行官方干跑、首钉评审、注册、激活、派工或宿主全量扫描自测。
- 不写 Git。
- 不得手工伪造评审报告或独立性事实。

## 验证

1. 两份离线测试脚本全量 `-v`，新增 F1–F7 对应负例/正例。
2. 所有修改 Python 文件 `ast.parse`。
3. 候选解析、forbidden 无重复、批准 bootstrap 哈希不变。
4. 最终材料清单、dry-run prompt、upstream evidence 文件事实逐项一致。
5. 静态检查：写锁内无 `whoami`、无第二套 `verified_events`、无官方 review subprocess；无直接打开账本段；无固定 `first_seq=1`；review timeout=900。

## 最终报告

写入 `dispatch/M10/REMEDIATION-V3/drw0065-review-r1-repair.md`，逐项列出处置、测试结果、候选哈希、材料数量与待执行项。不得声称首钉评审已通过。
