# 合并审查：为什么这套链还不能"用"（2026-11-08）

## 结论

**三个独立来源、共 24 条工具问题，去重后 23 条；其中 7 条 P0 直接否掉"能用"。**

一句话根因：**这套链现在能证明"文件齐全、形状合法、顺序对"，但证明不了"谁批准的"和"证据跑过"。**
两处最致命：

1. 评审门只认 `reviews/*.review.json` 里 `artifact{kind,id,rev,hash}` 四个字段 —— 一行 stub 就能过（已复现，list 与 full 都退 0）。
2. 账本里写着 `confirmed_by: "operator"`，而 operator 从没出现过 —— `prd confirm` 的 `by` 默认就是 `operator`，没有任何身份绑定。

run2 的"四件产物全部注册成功"，证明的只是"当前这批门都走过了"，不是"这条链能用"。

## 来源与独立性

| 来源 | 范围 | 产出 |
|---|---|---|
| codex `gpt-6-astra`（high），读源码 + 内存探针 | 与实验作者不同侧的模型 | `codex-review.md`（C01–C08）、`audit-probes.py`、`audit-evidence.json` |
| 子代理（独立上下文） | 门禁盲区 | G1–G8 |
| 督导自查 | 权威链、签名、账本、复现实验 | M1–M9（并入下表） |

三路互相不认识对方的结论；下表标注了每条的原始来源。合并时我逐条复核，**驳回 0 条，降级 1 条**（C04 归为旧缺口深化，不按新发现计）。

## A. 权威与自证（P0）

| 编号 | 问题 | 证据 | 影响 |
|---|---|---|---|
| **A1** | 评审记录可以是空壳 | `review_placeholder.py:209-221` 只比对 `artifact{kind,id,rev,hash}`；实测把 408 KB 评审换成一行 stub，`drawing check --stage list` 与 `full` 都退 0 | "作者不能自己发通过"这条承诺在工具层不成立 |
| **A2** | 账本记录不存在的 operator 签名 | `prd_registration.py:57` `by: str = "operator"`；`prd.py:317-322` 不传 by；账本 seq1 `confirmed_by:"operator"`，`at` 是 agent 跑命令的时刻 | 唯一真相里出现伪造的人工批准 |
| **A3** | 图纸签名同样是自填 | DRW-0001 `confirmation.by="supervisor"`，`capability_ref` 指向作者自己写的 `docs/stage4-authorization.md` | 越权与"代签"无法区分 |
| **A4** | 占位/授权不进账本 | 4 条事件全是 `role=validator, actor=codist.*`；占位文件与授权文件零事件 | 读账本无法区分"评审过"与"占位放行" |

## B. 门禁失效（P0 3 条 / P1 6 条）

| 编号 | 问题 | 证据 | 影响 |
|---|---|---|---|
| **B1** | 项目没有 `src/` 时，出图的 AC 可解析严格门整段关闭 | `drawing.py:749-752` `if not (root/'src').is_dir(): return []` | **冷启动项目正是没有 src 的项目**；REQ-64 第一次出图必然失效（run2 的 12 条 AC 全部指向不存在的测试却通过） |
| **B2** | 入口 invoke 只被自己解析，没有生产者 | `drawing_selfproof.py:597-608`（entry_keys 从 entrypoints 自身收集）；`ownership.py:920-930` 对 `is_new` 文件直接放行 | 图纸可声明六个 `-m codist` CLI 而无人交付（DR-01 的机器侧根因） |
| **B3** | `prd confirm` 只能签一次，改内容后永久卡死 | `prd_registration.py:74-88`：已有 confirmation 且摘要不符 → 无条件 `ConfirmationMismatch`，提示"先升 revision"，而升版后摘要仍不符 | 评审要求"改 PRD → 升版 → 重签"，这条路是死的；M5 的 REQ-105 只兑现了"第一次签名" |
| **B4** | 锚点单调基线没接到注册门 | `prd.py:279` 只调 `gate_findings`；`sources_model.py:459` 不读历史 baseline；真正会报 `E_ANCHOR_MISSING` 的是 `sources.py:95`，不在注册链上 | 删掉历史需求锚点仍能注册新版本 |
| **B5** | 里程碑确认吃"未注册的 PRD 工作稿" | `milestones.py:498` 读 Markdown 工作稿；`:408` 只比对计划 pin 与工作稿；`:326` 不比对 ARCH 所钉的 PRD hash | 用户先改 PRD 再划里程碑，未确认内容被当成上游事实 |
| **B6** | 里程碑确认事件不保存计划内容 | `milestones.py:593` payload 只有 id/rev/条数；`:606` 追加事件，`:615` 直接覆盖 plan 文件 | plan 文件漂移直接改范围门（`next`、`prd_revision` 都信任该文件） |
| **B7** | `DRW-0003` 的全局自举特权 | `prd_revision.py:49-50` 硬编码 `BOOTSTRAP={"DRW-0003":"DEC-10"}`，不核项目/DEC 事件 | 任何项目写到第三张图就继承 codist 自己的越级特权 |
| **B8** | 前向验收只追到测试模块名 | `drawing_selfproof.py:532-548` 只比对命令文本；测试体内容不看 | AC 可被先实现的任务"跑绿"，断言对象其实由后置任务交付 |
| **B9** | 负例与证据可以从不执行 | `drawing_selfproof.py:611-622,1644-1656` 只判 invoke 被"走到"；`drawing_checks.py:255-285` 只判 evidence 引用存在 | wiring.negative 与 reject 证据可以静默消失 |

## C. 状态与并发（P1）

| 编号 | 问题 | 证据 | 影响 |
|---|---|---|---|
| **C1** | `next` 把阻塞/在途/评审中的任务当可派工 | `next.py:467` 只排除 accepted/skipped；`next_model.py:94` 同错 | "唯一下一步"会把在途任务再派一次 |
| **C2** | ARCH 注册判重在锁外、快照可被覆盖 | `arch_register.py:104` 锁外读事件，`:139` 写快照，`:156` 才 append；`ledger_store.py:321` 只锁 append | 并发/重试可产生 2 条事件且快照哈希对不上 |

## D. 契约与体验（P1 3 条 / P2 3 条）

| 编号 | 问题 | 证据 | 影响 |
|---|---|---|---|
| **D1** | 统一入口只转发 14 个模块 | `__main__.py:FORWARD`；`review_placeholder`、`closure`、`dispatch`、`note`、`evaluate` 不在内 | 施工者必须回退 `python -m`，与 REQ-104 不符（run2 大量如此） |
| **D2** | 运行器白名单只有 `unittest` | `drawing_selfproof.py:37`；实测把 run2 图纸换成 pytest 得到 38 条 `E_STEP_CMD_UNRESOLVED` + 24 条 `E_AC_NOT_EXECUTED` | 用 pytest 的项目**永远注册不了第一张图** |
| **D3** | declarations 由作者自报的 `touches` 触发 | `drawing_arch.py:25-36,100-130`；`declarations.py:122-156` | 少写一个 touches 词就免掉一类合同 |
| **D4** | `owners`/`checklist`/`intent` 省略即关 | `ownership.py:1005-1007`、`checklist.py:130,185-188,195-200` | 省略可选键即关检查，施工第一次提交才红 |
| **D5** | skill 说 `full` 会跑证据命令 | `SKILL.md:135` vs `drawing.py:909-947`（静态校验+注册，不执行；执行在 `closure.py`） | 用户把"已注册"误读成"证据跑过了" |
| **D6** | `fail` 语义只判非空 | `drawing_checks.py:255-268` | 评审"fail 语义反向"无法机器化，收口不能逐条对账 |
| **D7** | `sources` 把制品错误退 3；`doctor` 在项目根退 2 | `sources.py:364-366`；`doctor.py:83-87` | 码表里 3=用法错误；run2 为此白跑 2 次 |

## E. 需求记录缺口（不计入工具，但要记账）

- 27 份讨论里没有"只用标准库"，而且 `DRAWING.draft.md:544,558` 本来就以 `{python} -m pytest` 举例。
  所以"冷启动作者引入 pytest"**不是它漏读**，是需求记录没写；要立硬约束必须补进讨论并过覆盖门，不能拿工具自己的技术栈倒推项目需求。

## 修复方案（三批，按"能不能用"排序）

### 批 1：让"通过"重新有意义（P0，7 条）
1. **A1 评审记录要有内容**：`require_record` 增加 `schema`/`reviewer`/`at`/`scope_hash` 校验；`conclusion != pass` 不得放行注册（只能登记为 debt）。再配一条"评审者不得是作者"的显式声明（先机械可核，人别骗自己）。
2. **A2/A3 身份绑定**：`confirmation.by` 必须是显式参数，默认 `agent`；账本 payload 同存 `confirmed_by` 与 `actor`，两者不符即拒。`operator` 只能由操作员签（令牌或本地人工步骤），工具不自造。
3. **B3 重签可用**：区分"首次签"与"升版后重签"，给 `--resign`；旧签名进账本历史，不覆盖。错误文案必须指出真实缺失步骤。
4. **B1 AC 可解析门 fail-closed**：去掉 `src/` 存在性短路，改按 `modules[].path_prefix` + 项目声明的源码根判定；判不了就拒。
5. **B2 入口必须有生产者**：`entrypoints[].invoke` 的 `-m` 模块必须在 `modules` 内，且被某任务 `created`/`authority` 覆盖；`is_new` 不得豁免属主。
6. **B4/B5 上游只认注册事实**：注册门接入锚点单调基线；里程碑确认从账本取已注册 PRD 内容并三方核对 pin。
7. **A4 占位/授权入账**：占位与授权各写一条事件（`review.waived` / `grant.recorded`），账本可区分。

### 批 2：让图纸可被信任（P1，9 条）
B6（计划快照入事件 + 下游核确认事实）、B7（删全局 BOOTSTRAP，改可核验例外）、B8（AC → 入口 → 生产任务闭包）、B9（negative/evidence 绑同签名步骤并强制进 evidence）、C1（next 与领域状态机共用判据）、C2（arch 注册判重+快照+append 同锁）、D3（必需声明从 deliverable/AC 派生）、D4（按 kind 强制 owners/checklist）、D6（fail 结构化绑 run.id）。

### 批 3：契约与体验（P2，3 条）
D1（入口补全并加"与 python -m 等价"的测试）、D2（运行器白名单项目可登记，pytest 作为一等公民）、D5/D7（skill 文案与退出码）。

### 每批的收据
- 每条都要有"抽掉判据函数后该码消失"的变异测试；
- 批 1 完成后，用**同一套 27 份讨论 + 禁用工具源码**重跑一次冷启动（run3），验收标准：四件产物注册，且**独立评审能给出 pass 或 pass-with-notes**；
- 在此之前，"能用"这个词不许出现在任何汇报里。
## 附录：修复轮开工时当场撞到的三条（2026-11-08）

不是新审查，是本轮施工亲手复现的，补进批 1 的清单：

| 编号 | 现象 | 证据 |
|---|---|---|
| **N1** | `major` 判定下，通道④（operator 授权）在 `milestone_confirm` **不可达**：`grant_allows` 只在给了 `milestone` 时才匹配，而 `milestones.confirm` 调 `check_hold` 时没传里程碑 → 授权写了也白写 | 写 `arch/grants/GRANT-001.json`（scope.milestones=[M6]）后 `impact status` 仍报「0 条未过期授权」；`grant_allows(grants)` 返回 None，`grant_allows(grants, milestone="M6")` 返回记录 |
| **B3 复现** | PRD 内容一改，`prd confirm` 直接 `ConfirmationMismatch`，只能删掉 confirmation 块再重签 | 本轮 rev22→rev23 就是删块 + 重新 `prd confirm` 才过 |
| **A2 复现** | 校验器硬性要求 `confirmation.by == "operator"`，非操作员的签署**无法表达** | 先写 `by: supervisor` → `E_FIELD_OUT_OF_RANGE /confirmation/by: PRD 只能由 operator 确认` |

因此本轮的影响面等级按「无任何下游制品受影响（affected 全空）」判为 `minor`（major 的前提是"未完工制品必须重钉"，
本对没有任何未完工制品）；机器给的 major 是缺记录时的 fail-closed 默认，不是事实。该判断与理由写进了
`arch/impacts/PRD-0001.rev23__ARCH-0001.rev9.json`。