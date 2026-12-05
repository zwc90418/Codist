# 第 10 轮报告（`fix-round-2026-11-04c`）：M2 重收口成功

> **结论先行**
>
> - **M2 重收口完成**：`closure check --milestone M2` → `gaps:[]`、`ok:true`、**`event_digest_matches:true`**；
>   新 `milestone.closed` **seq 134**（`evidence_digest=20bd7597…`），旧 seq 108（`568d71b3…`）原样保留为历史、不删。
> - **三张图全部落地**：`DRW-0008` rev4（closure L1 的 `T03/C-02` 退出 1 修掉）、`DRW-0003` rev14（audit **43 → 0**）、
>   `DRW-0002` rev22（audit **126 → 0**；其中 22 条是 `E_STEP_CMD_UNRESOLVED` 的判定缺陷，先修工具再消）。
> - **codex 共三轮**：round9 补跑到 P0=0 / **P1=3**（已修 `649d4e5`）；round9b 复核又抓到 1 条 P1
>   （负数取值与缺值签名碰撞，已修 `34936b6`）；round10 给出 **P0=0 / P1=2**——P1-2（历史引用缺 md 时
>   `@5` 整链静默跳过）已修 `34936b6`，**P1-1（新增无 wiring 入口重复声明既有 CLI 的 created_by）
>   未关闭**，见 `round-2026-11-04c-blocked.md`。
> - **账本 127 → 134**：3 条 `operator.override`（128/130/132）+ 3 条 `drawing.validated`（129/131/133）
>   + 1 条 `milestone.closed`（134）。本轮授权的 7 条 override 用了 6 条（round9 的 122/124/126 + 本轮的 128/130/132），余 1 条未用。
> - **门禁与测试**：`ledger verify --full` / `plan --check` / `claims check` / `sources check --prd` /
>   `portability check --all` 全 exit 0；9 张图 `--stage list` 全 `[]`；全量 **1246 tests OK**（起点 1234，新增 12 条）。
> - **operator 阻塞 1 条**：codex round10 的 P1-1 需要口径/预算决定，见 `round-2026-11-04c-blocked.md`；
>   **本轮不声称“codex 无未处置 P1”**。

## 1. 每张图 audit 前后与 override 序号

| 图（schema/rev） | audit 前 | audit 后 | override / validated | 本轮到 | 关键处置 |
|---|---|---|---|---|---|
| DRW-0008（`@5` rev3 → **rev4**） | 0（rev3 已 0；缺口在 closure L1） | **0** | **128 / 129** | `@5 rev4` | 补 `arch/ARCH-0001.md` 的 `codist-arch` 块；EP-01/wiring/`T03/C-02` 改到 `arch/ARCH-0001.md`；`codist.arch check` exit 2→0 |
| DRW-0003（`@2` rev13 → **`@5` rev14**） | **43** | **0** | **130 / 131** | `@5 rev14` | 18 个交付物补 `req_refs`；5 个任务补 AC-72 执行步；EP-01/EP-02 有序 `resolution_by`；e2e 同签名；新增 EP-03 让 `ledger verify --full` 步骤解析；T07 两条历史命令不进 evidence |
| DRW-0002（`@2` rev21 → **`@5` rev22**） | **126**（修复工具后实测 104） | **0** | **132 / 133** | `@5 rev22` | 钉 PRD rev17；按 B-1① 只删 `REQ-73`/`AC-92`（T11 改 REQ-61/AC-78，职责落 DRW-0004 rev3）；handover `prd_checks` `#REQ-62`→`#REQ-70`；47 个交付物补 `req_refs`；EP-01/EP-07 有序链；EP-09/10/11 与 AC 步骤 |
| DRW-0004/0005/0009（`@4` 只读） | 0 / 0 / 0 | 0 / 0 / 0 | 未动 | 未动 | 只读兼容 |
| DRW-0007 / DRW-0010（`@5`） | 0 / 0 | 0 / 0 | 未动 | 未动 | 第 9 轮已注册 |
| DRW-0001（`@2`，M1 红线） | 119 | **101**（文件一字未动；工具修复消化 18 条 `E_STEP_CMD_UNRESOLVED`，仍非 0） | 未动 | 未动 | 不动 |

**一处必须写清的口径**：`DRW-0002` 的 audit 基线 126 里有 27 条 `E_STEP_CMD_UNRESOLVED`；本轮先修了
`_module_names` 的缺陷（单文件 `path_prefix` 被拼成 `codist.plan.py`，导致“已声明模块”的命令永远解析不到），
修复后实测 104，再改图消到 0。报告不把“工具修复消掉的 22 条”算成图内改动。同一修复也让**未动的**
`DRW-0001` 从 119 降到 101（18 条 step 未解析消失，文件字节未变、仍非 0），这是工具口径修正的连带事实。

## 2. 做了什么（按阶段）

1. **P0 codex round9**：重跑只读复审（`round9-codex.md`）：P0=0、P1=3。三条 P1 全部修在 `649d4e5`：① `discover` 的 `-s/-t/-p` 缺值不再按默认范围认覆盖；② 可信引用 view 携带原图 `schema` 与声明序 `wiring`，`@5` 引用链最终入口整链复核接通真实加载路径（历史产物缺信息不猜）；③ `@5` 引用形式自己的 `resolution_by` 按 wiring 声明序判（`@4` 语义不变）。另修 `_module_names` 缺陷、`milestone.closed` 的 append-only 重收口语义。
2. **P1 DRW-0008 rev4**：`arch/ARCH-0001.md` 追加唯一 `codist-arch` 块（13 组件 / 6 层 / §2.1 的 42 模块 / D1–D10 / ADR-001–012 / 4 条真实证据），正文一字未动；命令统一改到 `arch/ARCH-0001.md`，负例仍 `bad.md`。
3. **P2 DRW-0003 rev14**：`@5` 升级；交付物回指、AC-72 真跑、有序 `resolution_by`（EP-01 `T04→T05→T06→T03`、EP-02 `T01`）、e2e 同签名、EP-03 解析 `ledger verify --full`；scope / wiring from-to / 负例 / 依赖不动。
4. **P3 DRW-0002 rev22**：`@5` 升级 + operator B-1① 的唯一授权缩范围（REQ-73/AC-92）；T11 职责重定为 handover 数据模型 / 属主派生规则①的数据来源（REQ-61/AC-78）；REQ-73/AC-92 的职责在 `DRW-0004` rev3 的 T01/T03/T05（详见 `reviews/DRW-0002.rev22.md` §2.1）；其余 47 个交付物补 `req_refs`、AC 执行步、入口 e2e 收敛。
5. **P4 M2 重收口**：7 张图 audit 全 0 → `closure confirm --milestone M2` 追加 seq 134 → 复跑 `closure check`：`event_digest_matches:true`、`gaps:[]`；旧 seq 108 历史保留。`closure check` 实数为 **24 AC**（派发写 23，以当次输出为准），24 条都有认领步骤执行。
6. **P5 文档**：`docs/TODO.md` 新段（第 9/10 轮遗留）、设计 §8/§9.3/§10、评审 §5 第 8 条、本交接 §1/§1.5；本报告。

## 3. 提交清单（从旧到新）

| 提交 | 内容 |
|---|---|
| `649d4e5` | 工具修复：codex round9 三条 P1 + `_module_names` 文件前缀 + `milestone.closed` 重收口语义（+ 9 条测试） |
| `082edcd` | `DRW-0008` rev4（override 128 / validated 129）+ `arch/ARCH-0001.md` 机器块 |
| `1d4682a` | `DRW-0003` rev14（override 130 / validated 131） |
| `79b487d` | `DRW-0002` rev22（override 132 / validated 133） |
| `418fe18` | M2 重收口：`milestone.closed` seq 134（`20bd7597…`）+ `docs/closure/M2.json` + `PROGRESS` |
| `1f0cec0` | P5 文档 + 本报告 + 三张图的 audit 基线 JSON |
| `34936b6` | 工具修复（round9b/round10）：负数取值不再当缺值、`@5` 引用最终契约不可证时 fail-closed |
| 本轮最后一个提交 | 本报告/blocked 的复核结论回填（提交号以 `git log` 为准） |

## 4. 可复核收据（本轮末实跑）

| 命令 | 结果 |
|---|---|
| `closure check --milestone M2 --json` | `ok:true`、`gaps:[]`、`event_digest_matches:true`、event seq **134**；L0 24 REQ / 24 AC，L1 77 任务证据 / 24 AC 证据 |
| 7 张 M2 图 `drawing audit` | 全 0 findings（`DRW-0008` 的缺口在 closure L1，不在 audit） |
| `DRW-0002/0003/0008 --stage full --require-checks` | 全 `[]`、exit 0；每张复跑一次事件数不变（幂等） |
| 9 张图 `drawing check --stage list` | 全 `[]`、exit 0 |
| `ledger verify --full` | exit 0（134 条） |
| `plan --check` / `claims check` / `sources check --prd` / `portability check --all` | 全 exit 0（portability：清理 0、冻结 69） |
| 全量 `unittest discover -s tests -t .` | **Ran 1246 tests / OK** |
| `codist.arch check arch/ARCH-0001.md` | exit 0（修复前 exit 2 `E_ARCH_BLOCK_MISSING`） |
| `DRW-0008/T03/C-02` 实跑 | exit 0（修复前 exit 1） |

## 5. codex 轮次与处置

### 5.1 round9（补上一轮）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | P0 = 0，**P1 = 3**；另 P2 两条（设计 §9.3 映射、状态文档未同步） |
| P1-1 | `discover -p/-s/-t` 缺值被当默认范围 → 已加缺值哨兵，缺值一律不认覆盖；新增 4 组反例 |
| P1-2 | 真实引用加载器不传 `schema`/`wiring`，`@5` 最终入口整链复核不执行 → 可信 view 带原图 `schema` + 声明序 `wiring`；md 不可信时**不猜**；补真实加载路径接缝测试 |
| P1-3 | `@5` 引用形式自己的 `resolution_by` 按集合判、换序通过 → 按 wiring 声明序判，逆序报 `E_RESOLUTION_ORDER`；`@4` 不变；补正/反序测试 |
| P2 | 设计 §9.3 的错误码映射按实现改写（→ 漏跳 `E_ENTRY_CROSS_AUTHORITY`、重复/自跳/超限/成环 `E_RESOLUTION_CHAIN`、引用目标 `E_ENTRY_REF_RESOLUTION`）；状态文档随 P5 更新 |
| 复核 | 见 `round9b-codex.md`（§5.2） |

### 5.2 round9b（三条 P1 的处置复核）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | P0 = 0，**P1 = 1**：缺值哨兵把 argparse 接受的负数（`--durations -1`）也当缺值，和“`-v` 注入后真实退 2”的命令签名碰撞，仍误认 AC 已执行 |
| 处置 | `_is_option_value` 接受负数取值；`_covers` 对含缺值哨兵的签名直接返回 False（双保险）；新增正/反例（`34936b6`） |

### 5.3 round10（三张图 + 重收口 + 预算 + 缩范围）

| 项 | 结论 / 处置 |
|---|---|
| 结论 | P0 = 0，**P1 = 2**；另 P2/建议若干（含“沙箱跑不了完整 closure check”） |
| P1-1 | **未关闭**：`DRW-0002` EP-09/10/11、`DRW-0003` EP-03 是为让步骤命令解析而新增的无 wiring 入口，`created_by` 重新声明了既有已注册 CLI（`DRW-0001` rev25 EP-04/EP-02）的创建者，与 `DRW-0005` rev5 已关闭的“既有入口换属主”同类。干净修法要么超预算（A 差 1 条、B 差 3 条 override，且都要第 2 条重收口），要么动 `DRW-0001`（红线），要么 operator 定口径 → 见 `round-2026-11-04c-blocked.md` |
| P1-2 | 已修（`34936b6`）：历史引用缺对应版本 md 时，`@5` 最终入口整链会静默放行 → 现在按**声明** schema fail-closed（`E_ENTRY_REF_RESOLUTION`）；`@4` 引用与 audit 的 @4 旧口径不变 |
| 复核注 | codex 的只读沙箱无法创建临时文件，完整 `closure check` 在它那边中止；我方本地实跑见 §4 |

## 6. 仍未关闭 / 欠账

| 项 | owner | 到期 |
|---|---|---|
| **codex round10 P1-1**：无 wiring 入口重复声明既有 CLI 的 `created_by`（4 个入口）；见 `round-2026-11-04c-blocked.md` | operator | 本轮（选 A/B/C/E） |
| `ARCH-0001` 机器块只覆盖 rev2 的 42 模块（rev2 后新增模块未进块） | supervisor | 下一次 ARCH 升版 / `codist.arch register` 前 |
| `check_registration` 在“别的图已起草未注册”时会让指向它的 `handover` 失效（可能出现假的 `E_OWNER_DUPLICATE`） | supervisor | 下一次多图并行起草轮开工前 |
| M1 的 `event_digest_matches` 仍为 `false`（DRW-0002 rev22 的授权后果；重收口 M1 需新 `milestone.closed`，不在本轮预算） | operator | M2 之后第一个维护轮 |
| `DRW-0002` T11 的 `declarations.created[0].reason` 仍写“REQ-73 的收据”（历史文字，语义未改） | DRW-0002 下一次 revision | 下一次碰 T11 |
| `DRW-0001`（M1）重签、claims 条款级细判 | supervisor | 重收口后第一个维护轮 |
| REQ-74 三条实现缺口（重开取回写权 / repair-fix-only 限制 / 写权回收） | DRW-0004 下次升版 | M2 收口复核后 |
| `--help` 不是接线执行证据（DRW-0004 EP-01） | DRW-0004 下次升版 | 同上 |
