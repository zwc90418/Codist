# 派工：DRW-0002 / T08「PRD 侧契约：术语、闭集名字、锚点基线」

> 你是施工 worker。工作区 = 本仓库根（Windows，PowerShell 7）。只做这一件事：按已注册合同完成 **T08**，逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev15**（`drawing_hash = 3e0cc28c…`，账本 seq 61），钉 PRD-0001 **rev11**。
> 前置：T01–T07 全部复核通过，**757 tests OK / 0 skip**；开工时 `git rev-parse HEAD` 自己记，写进收据。
> 这一轮之后 **M1 的 AC-57 才有机器收据**，M1 收口只剩旧机凭据一条外部阻塞。

## 0. 环境

- `{python}` = 本机 Python ≥3.12（Windows 上用 `py -3.12`，别用裸 `python`，应用商店别名会退 9009）。
- `PYTHONPATH=<仓库根>/src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH、不建会话、不联网、不改凭据。
- 自审基线 = 开工时 `git rev-parse HEAD`。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | 术语表判定 | `prd_checks.check_glossary(text, findings)`：PRD 正文有「术语表 / glossary」段落时，术语表外的术语报 `E_TERM_UNDEFINED` 并点名；术语行缺来源报 `E_TERM_NO_SOURCE`。**没有该段落的 PRD（含 rev11）不报**（见 §5.1 的祖父条款）|
| D-02 | 闭集名字与规模 | **已由 `prd_consistency.py` 提供**（`E_REQ_REF_UNKNOWN`，warning）。本任务只补收据，不重写、不放宽 |
| D-03 | AC 命令可达 | **已由 `prd_consistency.py` 提供**（`E_AC_UNREACHABLE`，warning）。同上 |
| D-04 | 锚点基线 | `docs/anchors.baseline.json`：`sources check --prd` **默认加载**、缺文件硬拒；`sources baseline --write` 重建前按旧基线做**单调性校验**（丢锚点 / `prd`/`to_prd` 降级 → 拒），拒时旧字节保留；同内容不重写（幂等）；`retired[]` 四段齐全时放行 |
| D-05 | 收据与夹具 | `tests/test_anchor_baseline.py`（新建）、`tests/test_prd_checks.py` 与 `tests/test_sources.py` 补齐；夹具 `tests/fixtures/prd/glossary-missing.md`、`tests/fixtures/sources/baseline-missing.json`、`tests/fixtures/anchors/{baseline,current-missing-anchor,current-ok}.json` |

## 2. 步骤（C 表按合同原文，命令不要改）

| C | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_anchor_baseline` | 0 |
| C-02 | `{python} -m codist.sources baseline --write` | 0，且真仓库 `docs/anchors.baseline.json` 落盘 |
| C-03 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 |
| C-04 | `{python} -m unittest tests.test_prd_checks` | 0 |
| C-05 | `{python} -m unittest tests.test_sources` | 0 |
| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0，且 warning 仍是 **17 条、全部 `E_AC_UNREACHABLE`**（不许新增、不许升级成拒绝）|

## 3. 写权限

- `authority_of`：`prd#main` → `src/codist/prd.py`；`prd_checks#check_glossary` → `src/codist/prd_checks.py`；`sources#check_baseline` → `src/codist/sources.py`。
- `created`：`docs/anchors.baseline.json`、`tests/test_anchor_baseline.py`、§1 的六份夹具（`tests/fixtures/**` 下）。
- **督导批准的三处最小越权（R1，记入 ruling，不是自由裁量）**：
  1. `src/codist/codes.py`：只准追加 `E_TERM_UNDEFINED`、`E_TERM_NO_SOURCE` 两条（severity 默认 error，fix 文案照 `docs/DRAWING-CODES.md` 的口径）。
  2. `src/codist/sources_model.py`：只准在 `SOURCE_CODES` 里追加 `E_ANCHOR_MISSING` 一行；基线判定逻辑本身**写在 `sources.py`**，不许改 `check_prd` 的既有判定。
  3. 除上面两条文件外，**禁止**改任何未声明模块（`prd_schema.py`、`prd_consistency.py`、`prd_schema` 表、`drawing*.py` 都不许动）。
- **禁止**：`prd/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、`docs/**`（除 `docs/anchors.baseline.json`）、`dispatch/DRW-0002/dry-run.md`、别人的模块与测试。
- 合同缺口 → 写 `dispatch/DRW-0002/T08/proposal-<n>.md` 并**停下等裁**。

## 4. 四条硬约束

1. **不改 PRD**：`prd/PRD-0001.md` 一个字节都不许动；它没有术语表段落，所以 C-06 必须仍是 0 / 17 warning。
2. **不把 warning 升成拒绝**（REQ-52/53 只报不拒）；也不许为了让 C-06 变绿去删 warning。
3. **基线判定只读**：`sources check --prd` 不写文件；只有 `sources baseline --write` 写，且写前先做单调性校验。
4. **新码必须进码表**：`E_TERM_UNDEFINED`/`E_TERM_NO_SOURCE` 走 `codes.finding()`；`E_ANCHOR_MISSING` 走 `sources_model.SOURCE_CODES`。不许在代码里裸拼 finding 字典绕过码表。

## 5. 判定口径（钉死，别自创）

### 5.1 术语表（D-01）

- **定位**：标题行（`#` 开头）文本含「术语表」或匹配 `glossary`（不分大小写）的段落；段落止于下一条同级或更高级标题。段落里取**第一张** Markdown 表格。
- **表头**：必须有一列含「术语」或等于 `term`，一列含「定义」或等于 `definition`，一列含「来源」或 `source`。缺任何一列 → `E_TERM_UNDEFINED`，`path=/glossary`，message 点名缺哪列。
- **术语行**：首列去反引号与空白；空、重复 → `E_TERM_UNDEFINED` 并点名。
- **来源**：来源列必须非空且形如 `<项目>/<文件>#<两位数字>`（例如 `codist/2026-10-23-closure#16`）；否则 `E_TERM_NO_SOURCE` 并点名术语。
- **使用侧**：扫 `requirements[].statement` 与 `acceptance[].criterion` 里被反引号包住、且匹配 `^[A-Z][A-Z0-9_]{1,}$` 的 token；token 不在术语表、也不是 `codes.CODES` 里已登记的码、也不是 `ledger_core.EVENT_TYPES` 里的事件名 → `E_TERM_UNDEFINED`，`path` 指到该条 req/ac，message 点名 token。
- **祖父条款**：整份 PRD **没有**术语表段落时，本检查不产出任何 finding（rev11 因此仍绿）。这是刻意的过渡口径，写进收据；PRD 补术语表属 operator 的 rev12，不在本任务。
- `check_glossary` 必须是纯函数：`(text: str, findings: list[dict]) -> None`，无文件系统、无 cwd 依赖。

### 5.2 锚点基线（D-04）

- **文件**：`<root>/docs/anchors.baseline.json`，`schema` 固定 `codist/anchors-baseline@1`，`anchors` 是以锚点 id 为键的对象；值是 `{"verdict": <判定>, "target": <target 或空串>}`。
- **默认加载**：`sources check --prd` 且未给 `--baseline` 时读这个路径；文件不存在 → `E_ANCHOR_MISSING`，退出 2（硬拒，不许静默跳过）。
- **单调性**（比较「旧基线」与「当前 coverage」，逐锚点）：
  - 旧基线里有、当前 anchors 里没有（且当前 coverage 不是 `retired`）→ `E_ANCHOR_MISSING`，点名锚点。
  - 旧基线 `prd` / `to_prd`，当前 coverage 判成 `undecided` 或 `pending` → `E_ANCHOR_MISSING`，点名并写"降级"。
  - 当前判定 `retired` 且 `retired[]` 四段（id/reason/by/at）齐全 → 放行。
  - 新增锚点、`target` 换 REQ → 放行（PRD 升版会移动 target）。
- **`sources baseline --write`**：
  1. 读旧基线（不存在 → 首次创建，直接写）；
  2. 用当前 `reqdiscuss/**` + coverage 算新快照；
  3. 按上面四条比；有任一 `E_ANCHOR_MISSING` → **不写**、旧字节原样保留、退出 2、逐条打印；
  4. 通过 → 规范化 JSON（`ensure_ascii=False`、`indent=2`、`\n` 结尾、键排序）原子写；新字节与旧字节相同 → 不写、退出 0、打印"无变化"；
  5. 写路径相对 `<root>`，不把绝对路径写进文件。
- **收据**：C-02 只证明真实文件落盘；负例（丢锚点、降级、退役放行、拒绝保留旧字节、幂等）全在 `tests/test_anchor_baseline.py` 的**临时目录**里造，不污染仓库。

### 5.3 D-02/D-03 只补收据

- 现有 `prd_consistency.py` 已实现两条 warning；先跑一遍确认：`prd check` 出 17 条 `E_AC_UNREACHABLE`、0 条 `E_REQ_REF_UNKNOWN` 之外的错。
- 在 `tests/test_prd_checks.py` 里补两条**行为级**收据（不是复制实现）：闭集外名字 → 只 warning 且退出 0；`-m codist.<不存在>` 或 `-m unittest tests.<不存在>` → 只 warning。
- 若发现现有实现与合同不一致（例如规模判定缺失），**不要改实现**，写 proposal 停下。

## 6. 自审配方（写进收据）

```powershell
$base = git rev-parse HEAD          # 开工先记
git worktree add <仓库根>-t08-base $base
git diff $base HEAD > <仓库根>-t08-base\t08.diff
cd <仓库根>-t08-base
{python} -m codist.scope_drift check --diff t08.diff --drawing drawings/DRW-0002.md --task T08 --root .
git worktree remove <仓库根>-t08-base --force
```

期望：0 条；R1 批准的两个文件若被点名，单独列出来并引 R1。

## 7. 测试要求

- `tests/test_anchor_baseline.py`：基线缺席 → 拒；丢锚点 → 拒；`prd`→`undecided` 降级 → 拒；`retired[]` 齐全 → 放行；拒绝时旧字节不变；同内容重复执行不产生新字节（比较 bytes，不比较 mtime）；首次创建可直接写。
- `tests/test_prd_checks.py`：术语缺席 → `E_TERM_UNDEFINED` 点名；术语齐全 → 无 finding；术语行缺来源 → `E_TERM_NO_SOURCE`；没有术语表段落 → 无 finding；重复术语 → 报。
- `tests/test_sources.py`：既有用例若因基线硬拒变红，**给临时 root 造基线**（`tests/fixtures/anchors/*.json`）而不是放宽判据。
- 全量：`{python} -m unittest discover -s tests -t .`；报修前（757）/修后条数。

## 8. 收据

`dispatch/DRW-0002/T08/receipt.md`：结论、C-01…C-06 表（命令/退出码/首行或摘要）、修前修后条数、改动文件与行数、**术语表口径复述与已知边界**（祖父条款、大小写、反引号规则）、**基线单调性四条与幂等证据**、`scope_drift` 自审（含 R1 两个文件的点名）、风险与债务、最后一行 `T08 回执结束。`

## 9. 不许做

- 不改 `prd/PRD-0001.md`、不改任何已注册图纸、不新增码表条目（除 R1 的两条）。
- 不重写 `prd_consistency.py`、不改 `check_prd` 的既有判定、不把 warning 变拒绝。
- 不做 T09/T10。
- 不把 `docs/anchors.baseline.json` 手写成"抄 coverage"的静态文件：它必须是 `sources baseline --write` 的产物。

## 10. 停下来的条件

需要新错误码（除 R1）→ proposal；需要改 `prd_schema.py`（例如把 `glossary` 做成机器块字段）→ proposal（这是合同缺口，不许自己扩）；基线判定需要的 `retired[]` 形状在 `coverage.json` 里不存在 → 先确认口径再动。
