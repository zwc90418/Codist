# M10 首图前置修复 A：PRD rev49 注册收据

STATUS: completed

PRD rev49 → ARCH rev50 → plan rev33 已注册。七道指定门禁均退出 0；未登记首图，未自评审，三个新占位均不作独立评审证据。

## 账本与 pin

- `prd.registered` rev49：seq 1294，hash `0f4bd188cbe6487781b08d3480b4baba457d36a8e96f7a758c5e536274f3e0ac`。`prd.resigned` 为 seq 1293；确认 `2026-11-29T22:47:40.689784+08:00` 严格早于注册 `2026-11-29T22:48:19.704+08:00`。未修写 rev48 原有墙钟记录。
- `arch.registered` rev50：seq 1296，hash `8c870e2cac9357a6a1ffb766de12cc34810de2db39b6463f2187eb85736633ff`。授权 seq 1295；reason 等于 `arch_ratchet._reason(marker, parent_sha, [])`，rev49/rev50 棘轮快照字节一致。
- `milestones.confirmed` plan rev33：seq 1297，计划摘要 `477f7e43f67161e0abd03d250881745820df13159e4ed9b3f3ed4c05e2a954a7`；15 个里程碑、201 条 REQ 的分配、依赖和起止状态不变。旧草案逐字保存在 `run/m10/MILESTONES.rev32.md`。
- 影响面：`arch/impacts/PRD-0001.rev49__ARCH-0001.rev50.json`，`minor`、冲击锥 `complete`，41 图 + 34 任务 + 93 模块逐项有据。原 `impact record` 生成的是 `@1`，仓库禁止用它登记既有 REQ/AC 修改；改走正式 `codist.impact_cone record`，未放宽门禁。

## P1 逐条对照

按 `dispatch/DRW-0048/astra-prd48-r1.md` 的 P1 原顺序。以下首句取自已注册机器块。

1. 评审第 4 行 → `REQ-187` / `AC-213.c6`：绑定全版 201 REQ / 227 AC 的独立评审，不把占位或增量评审当首图放行。该 P1 的首图放行仍待督导，不在本轮伪造收据。 **statement 首句：** 文档评审走 REQ-182 宿主桥，门禁在本 REQ 与配套 ARCH 注册后生效（seq 1289/1291）。
2. 评审第 5 行 → `REQ-187` / `AC-213.c4`：按 seq 1289/1291 判切点，取代旧规则而不改旧快照；同版合法记录优先。 **statement 首句：** 文档评审走 REQ-182 宿主桥，门禁在本 REQ 与配套 ARCH 注册后生效（seq 1289/1291）。
3. 评审第 6 行 → `REQ-201` / `AC-227`：登记可选 scope 与四类权威清单；读写命令、到期、撤销键、缺能力及越权均可验证。T01 写集与 REQ-184 联动由各自图验。 **statement 首句：** codist grant record/list/revoke 是授权生命周期的统一入口。
4. 评审第 7 行 → `REQ-186` / `AC-212`：basis 深验及 closure 核数；一次授权 21 图、21 条事件，限窄例外。 **statement 首句：** 图纸关口支持三种依据，ledger_shapes 为 drawing.closed 增可选 basis，保留七个必填键并深验。
5. 评审第 8 行 → `REQ-190` / `AC-216`：八码与显式九码分版本；冻结与 current 身份留约束，拒绝码负例和合法新码正例分开。 **statement 首句：** 已收口里程碑中未受理任务只能由督导按 --dispatch-target <DRW>/<T> 显式重派，且与 --target 互斥。
6. 评审第 9 行 → `REQ-192` / `AC-218`：真派工入口在选组前拦截，失败零通道、零扣次，成功校验仓外 TEMP/TMP 和生效行限。 **statement 首句：** doctor --preflight worker|supervisor 检查解释器与 tzdata、仓外可写 TEMP、codex Git 工作树、评审模型、遗留唤醒包、图纸漂移与活动 pin、未来时间事件和写集余量。
7. 评审第 10 行 → `REQ-198` / `AC-224.c4`：首图注册前的 Q6 四提交已核对；不由施工 worker 补做。 **statement 首句：** M10 首图注册前，督导必须完成 Q6 的四个小提交。
8. 评审第 11 行 → `REQ-183` / `AC-209`：Q2 结构硬门、原子注册与激活、历史只记复验债；退役不降级、不删历史。 **statement 首句：** M10 简易修订仅接受操作员单对象、有到期、同一里程碑内最多 3 条 REQ 的 fastlane@1 授权。
9. 评审第 12 行 → `REQ-184` / `AC-210`：历史 400 行口径与新额度分离；下界及 grandfather 不追溯、不泛开 REQ-27。 **statement 首句：** 历史棘轮基线继续按固定 400 行阈值校验，运行时配置不追溯。
10. 评审第 13 行 → `REQ-185` / `AC-211`：授权评审与授权豁免分离，保留硬清单、摘要复核和单列报告。 **statement 首句：** 证据缺失须先由操作员授权性质评审，再由操作员独立授权豁免。
11. 评审第 14 行 → `REQ-188` / `AC-214`：账本实际类型 finding.adjudicated：gate 用显式 @2，v1 用 golden 锁语义，不造 fid；不可裁决、待办与校准均入 AC。 **statement 首句：** 裁决沿用账本 finding.adjudicated，gate 来源走独立 @2 形状，v1 评审裁决仍按原字段解释。

## P2 与待办

- 本轮另修 `REQ-189/191/193/194/197`（`AC-215/217/219/220/223`）：设计派工约束、码表统计口径、仪式边界、上期教学门、四条紧急债。
- 时钟类 P2：本轮重签与注册顺序已实证；首图干跑仍须督导生成绑定新 pin 的真实收据。其余 `REQ-195/196` 的永久负例、过渡件退役、摘要比对与逐项缺陷措辞未改，留外层评审。
- 对照存量缺口：本版只修 M10 注册与关口合同，不重启 M2 的旧工作；工具实现及相应验收分别留已确认的 M10A/B/C。首图的 T01–T04 写集修订和独立评审由督导另行处理。

## 门禁

统一使用 `py -X utf8`（本会话 `py` 绑定本机 Python 3.12.9；系统 launcher 未登记解释器）。

- `py -X utf8 -m codist prd check --stage list prd/PRD-0001.md` → 0。旧签名保留到正式 `--resign`；重签退出 0，再执行完整检查与注册，均退出 0。`prd-contract-baseline.json` 只重冻版本 pin 与时间，53 条债项原值不动。
- `py -X utf8 -m codist prd check prd/PRD-0001.md` → 0；0 阻断，109 条冻结契约债 warning、87 条计划用例不可达 warning（旧 79 条，新增 8 条；本轮不交付测试实现）。
- `py -X utf8 -m codist arch check arch/ARCH-0001.md` → 0；0 阻断，仅既有 `W_ARCH_BUDGET_UNCALIBRATED`。`arch register` → 0。
- `py -X utf8 -m codist milestones check --now 2026-11-30T00:00:00+08:00` → 0；`milestones confirm`（真实墙钟）→ 0，minor 通道①解除。
- `py -X utf8 -m codist plan --write` → 0；`py -X utf8 -m codist plan --check` → 0，`docs/PROGRESS.md` 与派生结果一致。
- `py -X utf8 -m codist ledger verify --full` → 0；`py -X utf8 -m codist sources check` → 0；`py -X utf8 -m codist claims check --strict` → 0。未改 coverage 或 claims。
- `py -X utf8 -m codist.impact_cone check --pair PRD-0001.rev49__ARCH-0001.rev50` → 0。

## 范围核对

- 逐字节比较 rev48 与 rev49：182 条历史 REQ 和 208 条历史 AC 不变，原有标题与 79 条 M10 case 不变。最终总数仍 201 REQ / 227 AC；只改其中 15 组。ARCH 去除版本、确认及 pin 后深比较完全相同；计划也只变两枚 pin。
- `git log --oneline -4` → 0；由新到旧为 `9564fd39 / cb5f55f8 / 98178e15 / 1e07b21f`。
- `git -C F:\codist status --porcelain`（关闭 optional locks）→ 0；全仓本来不干净，仍有其它施工路径及不可读目录告警，不能把总状态当成本轮写集。本轮写集限 PRD/ARCH、影响记录与证据、里程碑/进度投影及契约债 pin、三份占位、`run/m10/` 的对应助手/快照、工具追加账本与本报告。未写 `drawings/**`、`dispatch/DRW-0048/**`、`reqdiscuss/codist/**`、`src/**` 或 `tests/**`；未操作 Git 索引、未提交。
