# A2 报告：claims 条款级（REQ-76）

## 1 结论

**A2 完成，proposed 已由督导合并。** `claims check --strict` 自测 exit **0**；
正式 `claims check --strict`、`claims check`、`sources check --prd` 均 exit **0**；
全量测试 `Ran 1317 tests / OK`。codex 只读复核最终 **P0=0 / P1=0 / P2=1**，唯一
P2 是已登记的“物理行多句共享判定”兼容限制（owner supervisor，到期 A2 合并后
下一轮 claims 迭代）。

关键数字：

| 项 | 值 |
|---|---|
| 文档数 / 结构条款 | **26 / 1129** |
| verdict | `prd=697`、`out_of_scope=432`、`to_prd=0`、`undecided=0` |
| 逐条判定 / 按节上下文处置 | `basis=clause` **738** / `basis=section` **391** |
| 与旧章节级记录相比 | verdict 变化 **265**；prd→out **148**；非 prd→prd **54**（49 merged + 5 out）；改 target **21** |
| REQ 覆盖 | **90/90** 有未漂移 `prd` 认领；最少 1、最多 49 条 |
| 结构条目 | 64 heading、74 表头、382 表格行、502 列表项、107 规范句 |

## 2 改了什么

### 2.1 实现（`src/**`）

- `src/codist/anchor_claims.py`
  - 围栏识别支持 ``` 与 `~~~`，并区分开栏字符（混合围栏不会互相关闭）。
  - 每条条款新增 `kind`、`full_digest`、`section_digest`；标题 fallback 新增
    `body_digest`。`digest` / `text` / `id` 保持与 v1 1129 条兼容。
  - `full_digest` 绑定“段落前文 + 本行 + 续行 + 空行后的缩进续段”；
    `section_digest` 绑定整节 raw 正文（含未切分段落与围栏代码，保留缩进/空行）；
    `body_digest` 绑定标题 fallback 的整节正文。
- `src/codist/claims_check.py`
  - 新增纯函数 `check_strict` 与 `_strict_targets`；strict 拒绝未判定、无效
    verdict、无/未知/多 target、`targets[]` 单元素、target 残留分隔符、digest /
    full_digest / body_digest / section_digest 漂移、空 reason、`merged` / `waived`、
    锚点级豁免、REQ 无人认领。
  - strict 用文档侧 `kind` / `body_digest` 驱动校验，改 `entry.kind` 不能绕过。
  - 非 strict 保持 v1 行为；v2 的 `to_prd` 是增量，接受但不认领 REQ。
- `src/codist/claims_store.py`
  - 接受 `codist/source-claims@1` 与 `@2`；新增 `SCHEMA_V2` / `StrictVerdicts`；
    `load` 对非对象、非字符串 schema 也报 `ValueError`，不再抛 `TypeError`。
- `src/codist/claims.py`
  - `check` 新增 `--strict` 与 `--project`；正文目录解析顺序：
    `--project` > claims 顶层 `project` > claims 文件父目录。目录不存在 exit 3。

### 2.2 测试（`tests/**`）

- 新增 `tests/test_claims_strict.py`（**47 条**）：strict 正例、各类反例、
  单元素 `targets`、`REQ-33,` 残留分隔符、text/kind 元数据、full/body/section
  digest 漂移、id 稳定性、续行/段落前文/缩进续段/围栏代码漂移、strict 与
  v1 非 strict 的差异、CLI 出口，以及本仓 proposed 的 4 条真实性收据。
- 未改任何旧测试期望；未删锚点、REQ、AC。

### 2.3 回填（`dispatch/M3/A2/**`）

- `dispatch/M3/A2/criteria.md`：判据（切分、id、digest、verdict、target、strict
  拒绝清单、兼容、标题例外、歧义与 P2）。
- `dispatch/M3/A2/claims.proposed.json`：**1129 条**，schema
  `codist/source-claims@2`，顶层 `project: "reqdiscuss/codist"`，逐条
  verdict/target/reason/digest；**不是**正式 `claims.json`。
- `dispatch/M3/A2/tools/classify.py`：可复跑生成器（从文档 + PRD source_refs +
  旧 claims 线索生成，含逐条覆盖表与 stats）；`dispatch/M3/A2/tools/fullsuite.log`
  是最终全量测试日志。
- `dispatch/M3/A2/codex-task.md` / `codex-task-final.md`：codex 评审提示词。
- `dispatch/M3/A2/codex.md`：最终 codex 结论；`codex.round1.md`–`codex.round7.md`
  是逐轮历史。
- `docs/TODO.md`：只改 A2 欠账一行，标为“已产出 proposed，待合并/复跑”。

## 3 codex 只读 review

- 命令：`Get-Content dispatch/M3/A2/codex-task-final.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A2/codex.md -`
- 模型 `gpt-6-astra`，思考强度 `high`，只读；未使用 `gpt-6-astra-high`。
- 最终结论：**P0=0 / P1=0 / P2=1**，明确写“未发现未处置 P0/P1”。
- 逐轮处置（`codex.roundN.md`）：
  - round1：P1=5 / P2=1（续行、body_digest 可被 kind 绕过、语义映射、c10、c09）。
  - round2：P1=2 / P2=2（混合围栏、背景/理由误判等）。
  - round3：P1=2 / P2=1（代码缩进/空行归一化、scope 冻结旧规则等）。
  - round4：P1=3 / P2=2（历史表行、待确认/历史记录、target 残留）。
  - round5：P1=4 / P2=1（围栏类型、closure 缺口、supervisor tick target、旧强制通道）。
  - round6：P1=2 / P2=1（表格规则行被误判、历史现象/暂缓）。
  - round7：P1=4 / P2=1（FLOW 历史行/旧 K 规则/旧 block 码、target 残留、整节过滤）。
  - final：P1=0 / P2=1；上轮 4 项 P1 及指定 10 组 14 条逐条核对通过。
- 唯一 P2：物理行内多句共享一个判定（逐句拆会改 v1 1129 条 id 契约）。
  **owner=supervisor；到期=A2 合并后的下一次 claims 迭代**；本轮不做 v1→v2
  id 迁移。

## 4 全量测试

```
Ran 1317 tests in 92.831s

OK
```

（`dispatch/M3/A2/tools/fullsuite.log`；命令
`py -m unittest discover -s tests -t .`。）

补充：codex 的沙箱只读环境无法创建临时目录，导致其 `StrictCliTest` 两条
CLI 用例报 `FileNotFoundError`；这属于评审环境限制，不是本仓测试结果。本机
施工环境的全量测试为上面的 `Ran 1317 / OK`。

## 5 自测命令与出口

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md --strict
# strict exit=0

py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md
# proposed 非 strict exit=0

py -m codist.claims check --strict
# 正式（合并后）strict exit=0

py -m codist.claims check
# 正式（合并后）非 strict exit=0

py -m codist.sources check --prd prd/PRD-0001.md
# sources exit=0
```

## 6 git status --porcelain（实际输出，最终）

A2 收尾时（督导 `a50b646` 提交报告前）：

```
 M dispatch/M3/A2/report.md
```

督导 `a50b646 A2 报告回填：督导合并后的最终状态` 提交报告后，工作区实际为：

```
?? dispatch/M3/A3/
```

> 说明：`dispatch/M3/A3/` 是督导的下一轮派工，施工会话**没有进入、没有读取、
> 没有修改**它。本轮施工会话**没有执行任何 Git 写操作**。评审期间督导并发了
> `893e908 M3 前置 A2: claims 条款级 + strict + 1129 条回填（1317 tests）`，
> 该提交包含 `reqdiscuss/codist/claims.json` 的合并（proposed → 正式，schema
> `codist/source-claims@2`，1129 条）与 `dispatch/M3/A2/supervisor-verify.md`；
> 后续 `a50b646` 提交了本报告。合并/提交是督导动作，不是施工会话动作；本轮
> 未改 `drawings/**`、`prd/**`、`reqdiscuss/**` 正文、账本，也未执行
> `git add/commit/stash/checkout/push`。
>
> 合并前（本轮施工会话自己的改动）的 status 为：
>
> ```
>  M docs/TODO.md
>  M src/codist/anchor_claims.py
>  M src/codist/claims.py
>  M src/codist/claims_check.py
>  M src/codist/claims_store.py
> ?? dispatch/M3/A2/
> ?? tests/test_claims_strict.py
> ```
>
> `git diff --name-only HEAD -- drawings prd reqdiscuss ledger` 为空（相对合并后
> HEAD）；`git ls-files --others --exclude-standard -- drawings prd reqdiscuss ledger`
> 为空（`dispatch/M3/A3/` 不在受保护目录）。

## 7 给督导的合并步骤

> 督导已在 `893e908` 完成合并与复核，`dispatch/M3/A2/supervisor-verify.md`
> 记录了结果；以下保留原始合并步骤作为可复核记录。

1. 复核 `dispatch/M3/A2/criteria.md` 与 `claims.proposed.json`，重点看 §10 的
   歧义清单（五个标题单条节、`REQUIREMENTS#11#c10` 与 REQ-49 的启动器冲突、
   `prd-validation#01#c09` 的仓库组织约定）。
2. 合并：把 proposed 的 `claims` 对象替换正式
   `reqdiscuss/codist/claims.json` 的 `claims`（1129 个 id 与 digest 已对齐），
   schema 升 `codist/source-claims@2`，顶层加
   `project: "reqdiscuss/codist"`；v1 原文件保留在 git 历史。
3. 复跑：
   - `py -m codist.claims check --strict`
   - `py -m codist.claims check`
   - `py -m codist.sources check --prd prd/PRD-0001.md`
   - `py -m unittest discover -s tests -t .`
4. 合并后更新 `docs/TODO.md` A2 行与 `dispatch/HANDOFF-*` 的欠账表；本轮未写
   Git、未写账本、未注册/确认任何对象。

## 8 未决/风险

- **P2 已知限制**：物理行多句共享一个判定；逐句拆需要 v1→v2 id 迁移，本轮
  按边界不做。owner=supervisor，到期=A2 合并后下一轮。
- `REQUIREMENTS#11#c10` 的 `{python}/CODIST_PYTHON/哈希占位符` 归 `REQ-05`，
  但“启动器是唯一解析处”与 REQ-49 的“不搞启动器”冲突；proposed 已在 note
  标明，需 PRD 修订轮消歧。
- 五个标题单条节（REQ-32/46/50/71/72）是显式例外：正文是整段叙述、没有三类
  可判条款；已用 `body_digest` 绑定整节正文，strict 可防漂移，但正文段落没有
  拆成多条条款。
- `basis` 是判定者自述，strict 只校验闭集，不把它当“已逐条复核”的机器证明；
  机器证明是 digest/full_digest/body_digest/section_digest 与 `kind` 的逐条比对。
