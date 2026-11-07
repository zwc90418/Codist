# M5-R1 施工任务：需求讨论记录 + PRD rev20（原子落地）

你是施工 worker。仓库 `F:\codist`。解释器 `py -3`，命令前设 `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`。

## 边界（越界即停）

- **只准改**：新建 `reqdiscuss/codist/2026-11-07-coldstart-gaps.md`；`prd/PRD-0001.md`（revision 升 20）；
  `reqdiscuss/codist/coverage.json`（只动本文 8 个锚点）；`reqdiscuss/codist/claims.json`（只**增量**加本文条款）；
  工具产物 `docs/anchors.baseline.json`；收据 `dispatch/M5/R1/receipt.md`。
- **禁止**：提交 git、跑 `prd register`、改 `arch/`、`drawings/`、`docs/plan.milestones.json`、`src/`、`tests/`。
- **禁止**使用 `codist claims init --write`：它会清空已有 1203 条判定（已知 bug）。
  增量合并做法：`from codist import claims_store; claims_store.document_claims(Path('reqdiscuss/codist'))`
  取到新条款与 `digest/anchor`，只把 `2026-11-07` 开头的条目加进现有 `claims.json`，其余原样保留。

## 1. 讨论记录

把 `dispatch/M5/PRD-REV20-DRAFT.md` 的内容**原样**落到 `reqdiscuss/codist/2026-11-07-coldstart-gaps.md`。
**八个 `##` 标题一个字都不许改**——它们就是锚点。

## 2. PRD rev20（12 项，操作员已确认）

机器块 `"schema": "codist/prd@2"`，`revision: 20`。现有 101 条 REQ / 125 条 AC 一条都不删、不改语义。
新编号从 `REQ-102`、`AC-126` 起。

### 新增 6 条 REQ（`source_refs` 指向对应锚点；每条至少一条可执行 verify）

1. `REQ-102` `codist next`：只读账本与注册事实，输出当前阶段、唯一建议动作、该加载的 skill、被什么挡住；
   并支持阶段预检——一次列全该阶段还缺的制品（评审记录、占位、干跑、上游 pin、影响面记录），不撞一个报一个。
2. `REQ-103` `codist init <项目>`：空目录生成骨架（prd/arch/drawings/docs/reviews/dispatch/ledger/reqdiscuss/<项目>/、OWNERS.json），
   幂等、不写账本事件、不造内容。
3. `REQ-104` 统一入口：`codist <子命令>` 与 `python -m codist.<module>` 等价，`--help` 可发现阶段命令，安装后不需 PYTHONPATH。
4. `REQ-105` `codist prd confirm`：重算内容摘要、写 confirmation、不改内容、幂等；摘要不符即拒。
5. `REQ-106` `claims init --write` 必须增量合并、不得覆盖已有判定；重建需显式 `--reset` 并要求确认。
6. `REQ-107` PRD 侧影响候选：对 PRD 两版做 REQ/AC 增删改的确定性 diff，经已注册图纸 scope 映射到模块与组件，
   生成候选集；影响记录的 `affected` 不得低于该候选集；无图纸可映射时必须显式记录，不得留空冒充无影响。

### 修改 6 处 AC（挂在既有 REQ 上，只改判据文字与命令）

1. **可运行性分级**：PRD 注册时"命令语法不合法 / 运行器不在白名单"→ 硬拒；"测试还不存在"→ 只 warning。
2. **命令规范化等价**：图纸步骤可执行与 AC `verify` 语义等价但写法不同的命令，但必须声明（ac_id、原命令、实际命令、理由）、
   过同一道解析门、账本记录替换，收口报告列出替换条数；未声明即视为未执行。
3. **复用判定**：架构每个技术选型写复用判定（标准库/开源/框架/自研）与理由；机器只验字段存在，合理性归评审。
4. **skill 同步**：`SKILL_DRIFT` 从"命令是否存在"扩到"枚举值是否同步"（判定值、事件类型、错误码）。
5. **doctor 范围**：只判工具可用性（解释器/包/凭据/通道）；仓库布局检查降级为可选，施工项目里退 0。
6. **空账本判据**：空账本一律 `E_LEDGER_MISSING`，任一入口都不再报 `E_SEGMENT_TAMPERED`；若已有 AC 覆盖，补一条反例断言。

## 3. 判定（必须与 PRD 同批完成，缺一不可）

```bat
py -3 -m codist.sources baseline --write
py -3 -m codist.sources check --prd prd/PRD-0001.md
py -3 -m codist.claims check --prd prd/PRD-0001.md
py -3 -m codist.prd check prd/PRD-0001.md
```

- 8 个锚点：`#01–#07` 判 `prd` 且 `target` 指向对应 REQ（自己找确切 REQ 号，别猜）；
  `#08`（明确不做）判 `out_of_scope` 并写理由。`to_prd` 若用到须给 `group: "G31"`。
- 条款判定：每个 `#cNN` 判 `prd` + 唯一 `target`；`#08` 的条款判 `out_of_scope` + 理由。
  一个条款只能指一条 REQ；指不进去说明该条款该合并或拆开。
- 前三条命令必须 **exit 0**。`prd check` 允许且**只允许** `E_CONFIRMATION_STALE`（签名由督导补），其它 finding 一律修到 0。

## 4. 交付

`dispatch/M5/R1/receipt.md`：逐条命令 + 退出码 + 关键输出；新增/修改的 REQ、AC 编号清单；
8 个锚点与全部新条款的判定表；剩余风险。
**不提交 git、不注册 PRD**。做完在该会话里报三行：阶段 / 最后一条命令与退出码 / 还差什么。
