# DRW-0065 第十九轮合法化证据与运行时闭包修复 worker 提示词

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复第二轮独立审计的 1 个 P0、2 个 P1；不派工、不验收、不签字、不注册、不激活、不写 Git。操作员要求影响修复方案的事情不能退让，因此必须真正闭合，不得降低证据强度。

## 当前状态

- r18 已修复首轮审计多数问题；四套测试督导复跑 115 项，114 通过、1 项 Windows symlink 权限跳过。
- 当前候选 66,210 字节，SHA-256 `12a786aa7f28837f688e7c0bed25b06cb70f2ff0ce6c5cc0b75366760c362062`，`drawing_hash=51efdf559831049b7f2f85b43a941407b69081096fcb8e96d14900900d7192f0`；72 份材料，十份作者日志，115 条 forbidden。
- 真实 override、PRD baseline、官方干跑、首钉、注册均未执行。合法化报告和 binding 尚不存在。
- 第二轮审计确认已闭合：非 helper 工具拒绝、原始 session 终答绑定、恢复 receipt 单次读取、Windows 清理、F-02、72 路径唯一性。不要回退这些修复。

## P0：直接证据必须覆盖定义，不允许 ID-only、交叉引用或模板理由

- 修改 `.tmp/run_prd_rev54_baseline_legalization.py` 的逐项证据校验。
- 按注册 PRD 机器块和原 Markdown，为每个 REQ 计算 `req_id` 行与对应 `statement` 行，为每个 AC 计算 `ac_id` 行与对应 `criterion` 行；核对这些值与注册 snapshot 完全一致且唯一。
- 每项至少一个证据区间必须同时覆盖自己的 ID 行和 statement/criterion 行，且区间内不得出现同组其它条目的定义标记。拒绝纯 ID 行、AC 只引用 REQ 的 acceptance 交叉引用行、跨条目大区间。
- 理由不得使用机械模板。至少拒绝全部理由在归一化 REQ/AC 编号和数字后完全相同的情况，例如统一 `Reviewed <ID>.`；补相应负例。不要用关键词堆砌替代语义评审。
- 更新 baseline 提示词和候选正文，使其明确“ID + statement/criterion 同区间、不得跨条目、理由不可模板化”。候选机器块任务语义不变。
- 离线正例使用真实 ID+定义区间；负例覆盖 ID-only、AC 交叉引用、跨条目、统一模板理由。

## P1-1：完整运行时源码哈希闭包

- 扩展 `.tmp/register_drw0065.py` 的合法化 runtime/source 清单和 binding，至少纳入：
  - `.tmp/register_drw0065.py`
  - `.tmp/append_prd_rev54_legalization_override.py`
  - `.tmp/read_prd_rev54_material.py`
  - `.tmp/run_prd_rev54_baseline_legalization.py`
  - `.tmp/test_prd_rev54_legalization.py`
  - `.tmp/read_drw0065_material.py`
  - `.tmp/run_drw0065_review.py`
  - `.tmp/run_drw0065_review_session.py`
  - `scripts/review.py`
- `register_drw0065.py` 自身只做哈希绑定，不递归执行；`scripts/review.py` 作为实际执行器在模型启动期间密封，并纳入 binding。
- `run_drw0065_review.py` 和 `run_drw0065_review_session.py` 必须从已核对源码字节私有加载，不能使用 live/cached module。保持 `register_drw0065` 为当前已核对模块，依赖导入顺序正确。
- 启动合法化宿主前密封完整 runtime 源码；注册时从同一清单重建 binding 并核对首钉批准材料哈希。补“cached/live runner 或 session adapter 被替换仍拒绝”的测试。
- 不要改变 900 秒首钉预算、1800 秒合法化预算或官方锁序。

## P1-2：合法化 binding 进入首钉批准材料

- 将 `dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json` 加入 `MATERIAL_PATHS`。它已在 binding 中包含 override seq/hash、attempt 文件哈希、runtime 源码哈希、read coverage 和结论，首钉 reviewer 可直接实读核验。
- 同时把 `.tmp/run_drw0065_review_session.py` 与 `scripts/review.py` 加入 `MATERIAL_PATHS`，使首钉材料覆盖实际运行时依赖。
- 材料总数从 72 改为 75；同步候选正文当前数量、生成提示词和证据中的动态数量。历史报告不要改写。
- 首钉提示词明确要求核对合法化 binding 的 override、attempt 文件摘要、runtime 实现摘要和零发现结论；不得把 binding 当作 dry-run 补充文件而排除在 `materials_read` 外。
- 保持 binding 由真实 baseline 成功后生成；不得预置假 binding。离线测试用夹具验证 75 路径和 binding 被纳入。

## 作者链与测试

- 本班修改候选，必须把本班原始日志 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-evidence-r19.log` 作为第十一份作者日志加入 `AUTHOR_LOGS` 末尾、图级 forbidden、评审绑定和注册封装；候选正文作者链改为十一份，当前数量表述同步。
- 作者夹具改为十一份互异 workspace-write 会话，注册封装测试逐个覆盖。
- 更新 `.tmp/test_prd_rev54_legalization.py` 及必要测试，覆盖全部新问题；四套现有测试保持通过。
- 运行四套离线测试全量 `-v`、全部本轮 Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 数量/唯一性、十一份真实日志会话互异且命中 forbidden、75 份材料路径唯一、批准 bootstrap 哈希不变。
- 不要运行真实 override、baseline、上游证据/干跑提示词构建器、首钉、注册或 Git 写操作。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，写入 `dispatch/M10/REMEDIATION-V3/drw0065-legalization-evidence-r19.md`，列逐项修复、测试、候选/材料摘要和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不手改账本、注册表、历史评审报告；不伪造 baseline、binding 或评审结论。
- 除上述证据/运行时闭包修复和第十一份作者日志自纳入外，不扩大 scope。
