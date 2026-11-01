# T08 收据：PRD 侧契约（术语、闭集名字、锚点基线）

> 对象：`dispatch/DRW-0002/T08`，合同 `drawings/DRW-0002.md` rev15（`drawing_hash = 3e0cc28c…`，账本 seq 61），钉 PRD-0001 rev11。
> 自审基线：开工时 `git rev-parse HEAD` = `6ade51a8d1d7494f3e5655ad81128fcbf77ecc76`（`6ade51a`）。
> 本轮代码提交：R1 批 `f16915a`、R2 批 `7f2d011`、R3 批 `9f8bc4e`、R4 批 `721c6ca`；收据提交 = 本文件所在提交（`git log -1`）。只本地提交，未 push、未联网、未重启 DSH、未碰凭据。
> 裁决：`dispatch/DRW-0002/T08/ruling-r1.md`（督导写，worker 未提交）；本收据按 R1.1–R1.4 逐条引用。

## 0. 结论

- D-01/D-04/D-05 已交付；D-02/D-03 只补行为级收据，未改 `prd_consistency.py`。
- C-01…C-05 全绿；**C-06 退出 0、16 条 warning（全部 `E_AC_UNREACHABLE`）**。按 **R1.1** 接受 16：新建 `tests/test_anchor_baseline.py` 让 AC-76 从“解析不到”转为“可达”，比派工快照少 1 条，不是被压掉。
- 全量：修前 **757 tests OK / 0 skip**；修后 **814 tests OK / 0 skip / 0 failure**（R1 789，R2 797，R3 799，R4 新增 15）。
- `scope_drift` 自审：**5 条 finding**，全部是授权文件：R1/R1.2 的 `codes.py`、`sources_model.py`、`docs/PRD.draft.md`、`tests/test_codes_have_fix.py`，加 R4 授权的 `prd_schema.py`；无第六个文件。
- 未扩权：术语表仍按祖父条款在 rev11 上**未生效**（G-49）；`E_ANCHOR_MISSING` 只在 `SOURCE_CODES`，未进 `codes.py`。

## 1. C 表（任务书 §2 原文命令，最终复跑）

`{python}` = `py -3.12`，`PYTHONPATH=F:\codist\src`，`PYTHONIOENCODING=utf-8`。

| C | 命令 | 退出码 | 首行 / 摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_anchor_baseline` | 0 | `Ran 22 tests … OK` |
| C-02 | `{python} -m codist.sources baseline --write` | 0 | 首次：`docs/anchors.baseline.json：234 个锚点，已写入`；复跑：`无变化` |
| C-03 | `{python} -m codist.sources check --prd prd/PRD-0001.md` | 0 | `codist：全部章节都有判定` |
| C-04 | `{python} -m unittest tests.test_prd_checks` | 0 | `Ran 81 tests … OK` |
| C-05 | `{python} -m unittest tests.test_sources` | 0 | `Ran 54 tests … OK` |
| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 | JSON 数组 16 条，全部 `severity=warn`、`code=E_AC_UNREACHABLE` |

### C-06 的 16 条明细（R1.1）

`AC-10, AC-12, AC-13, AC-16, AC-18, AC-21, AC-23, AC-24, AC-26, AC-28, AC-41, AC-49, AC-72, AC-73, AC-74, AC-75`。

AC-76（`{python} -m unittest tests.test_anchor_baseline`）因本轮新建该测试文件而转可达，故 17→16；这是合同 D-03 自己预言的收敛方向（“本图新增的 6 条 AC 的测试落地后，M1 范围不可达只剩 rev24 的 AC-29 与 AC-05 的命令面”）。

### C-02 的落盘与幂等证据

- 首次落盘前 `docs/anchors.baseline.json` 不存在；C-02 退出 0 并写出 234 个锚点（23013 bytes，941 行）。
- 为证明“真文件是 `--write` 产物且确定性”，把成品移开后重跑：输出 `234 个锚点，已写入`，前后 SHA-256 均为 `5DF7FD6F88242B212F1AB80480C6A1B16F538E6C04C846EFC28FD59A81E154C2`。
- 再跑一次：输出 `docs/anchors.baseline.json：无变化`，字节不变、mtime 不变（早前记录 `mtime_same=True`）。

## 2. 交付物与写权限

| id | 交付 | 落点 |
|---|---|---|
| D-01 | 术语表判定 | `src/codist/prd_checks.py#check_glossary`；`src/codist/prd.py` 在 `check_file` / `register_file` 接线 |
| D-02 | 闭集名字/规模 | 既有 `prd_consistency.py`；只在 `tests/test_prd_checks.py` 补行为收据 |
| D-03 | AC 命令可达 | 既有 `prd_consistency.py`；同上 |
| D-04 | 锚点基线 | `src/codist/sources.py`：默认加载、单调性、`baseline --write`；`sources_model.SOURCE_CODES` 登记 `E_ANCHOR_MISSING` |
| D-05 | 收据与夹具 | `tests/test_anchor_baseline.py`、`tests/test_prd_checks.py`、`tests/test_sources.py`；5 份夹具（见 §6） |

写权限执行：`authority_of` 三处（`prd#main`、`prd_checks#check_glossary`、`sources#check_baseline`）未越界；`created` 的 `docs/anchors.baseline.json`、`tests/test_anchor_baseline.py` 与夹具均按声明创建。R1 批准的两个文件（`src/codist/codes.py`、`src/codist/sources_model.py`）被 `scope_drift` 点名，单列于 §5。

## 3. 术语表口径复述与已知边界

- 定位：标题行含「术语表」或大小写不敏感匹配 `glossary` 的段落；段落止于下一条同级或更高级标题；取段落内**第一张** Markdown 表格。
- 表头：必须有含「术语」或等于 `term`、含「定义」或等于 `definition`、含「来源」或等于 `source` 的三列；缺列 → `E_TERM_UNDEFINED`，`path=/glossary`，message 点名缺列；段落内无表格同样报此码。
- 术语行：首列去反引号与空白；空、重复 → `E_TERM_UNDEFINED` 并点名。
- 来源：必须非空且形如 `<项目>/<文件>#<两位数字>`（正则 `^[^\s/]+/[^\s#]+#\d{2}$`），否则 `E_TERM_NO_SOURCE` 并点名术语。
- 使用侧：扫 `requirements[].statement` 与 `acceptance[].criterion` 里被反引号包住、且完整匹配 `^[A-Z][A-Z0-9_]{1,}$` 的 token；token 不在“术语表 ∪ `codes.CODES` ∪ `ledger_core.EVENT_TYPES`”内 → `E_TERM_UNDEFINED`，`path` 指到对应 req/ac，message 点名 token。反引号是必要条件（普通正文里的全大写词不判），所以有已知边界：未加反引号的术语不会被抓。
- 纯函数：`check_glossary(text, findings) -> None`，不碰文件系统、不依赖 cwd；`prd.py` 在解析成功后传入原文。
- **祖父条款**：整份 PRD 没有术语表段落时，本检查**不产出任何 finding**。`prd/PRD-0001.md` rev11 没有术语表，因此本检查在真实 PRD 上**仍是惰性的、未生效**；补表属 operator 的 rev12（**G-49**，operator 确认）。本轮未改 PRD 一个字节。

## 4. 锚点基线：四条单调性与幂等

文件：`docs/anchors.baseline.json`，`schema = codist/anchors-baseline@1`，`anchors` 为 id → `{verdict, target}` 对象。

| # | 规则 | 证据 |
|---|---|---|
| 1 | 旧基线有、当前 reqdiscuss 没有（且当前不是完整 retired）→ `E_ANCHOR_MISSING`，点名锚点 | `test_dropped_anchor_is_rejected`、`test_dropped_anchor_is_rejected_by_check`、`test_dropped_anchor_is_rejected_and_old_bytes_kept` |
| 2 | 旧基线 `prd`/`to_prd` → 当前 `undecided`/`pending` → `E_ANCHOR_MISSING`，message 写“降级” | `test_prd_downgraded_to_undecided_is_rejected`、`test_prd_downgraded_to_pending_is_rejected`、`test_downgrade_is_rejected_and_old_bytes_kept` |
| 3 | 当前 `retired` 且 `retired[]` 四段（id/reason/by/at）齐全 → 放行；四段不全 → `E_SRC_RETIRED_INCOMPLETE`（`check()` 的权威判定） | `test_retired_with_four_fields_is_allowed`、`test_retired_without_all_four_fields_is_rejected`、`test_write_rejects_incomplete_retired`、以及 C-05 的 `RetiredCliTest` 两条真 CLI |
| 4 | 新增锚点、`target` 换 REQ、其余判定变更 → 放行 | `test_new_anchor_and_target_change_are_allowed`、`test_baseline_missing_an_anchor_does_not_reject_a_new_anchor` |

补充实现口径：

- `sources check --prd` 未给 `--baseline` 时默认读 `<root>/docs/anchors.baseline.json`；文件不存在 → `E_ANCHOR_MISSING`，退出 2（硬拒，不静默跳过）；`--baseline` 可显式覆盖。
- `baseline --write`：旧基线存在 → 先按上面四条比较；任一失败则**不写**、旧字节原样保留、退出 2、逐条打印。通过 → `ensure_ascii=False, indent=2, sort_keys=True`、`\n` 结尾、临时文件 + `os.replace` 原子写；新旧字节相同 → “无变化”，不写、退出 0。首次创建直接写。
- `retired` 的形状校验落在 `sources_model.check()`（R1.4）：`VERDICTS` 加 `retired`，`retired[]` 至少一条含非空 `id/reason/by/at`；`sources.py` 只复用 `retired_complete()`，不重复实现。`baseline --write` 只过滤 `E_SRC_RETIRED_INCOMPLETE` 这一条，不把其它 coverage 问题混进重建。
- 已知边界：`retired` 采用 coverage 条目内 `retired[]`（REQ-60 的字面形状）；若把章节从正文物理删除，既有 `check()` 仍会报 `E_SRC_UNKNOWN_ANCHOR`（未改既有语义）；正确作废应保留正文并标注。`prd register` 的 `gate_findings` 只走覆盖账本，不加载基线（任务书 D-04 只要求 `sources check --prd`；记为后续债务）。

## 5. 自审：scope_drift（§6 配方）

基线 `6ade51a` → worker 代码 `aa5d895`…`9f8bc4e`（R1–R3）、R4 `24f7e51..721c6ca`。R1–R3 的累计自审恰好 4 条；R4 单独 diff（`24f7e51..721c6ca`）2 条（`docs/PRD.draft.md`、`src/codist/prd_schema.py`），合并后 **5 个授权文件、无第六个**。
（`24f7e51` 是督导自己提交的状态文档 / 收口清单，不是 worker 的 diff，不计入 worker 越界；把 6ade51a..HEAD 整段直接跑会把督导的 `dispatch/**`、`docs/HANDOFF-*`、`docs/closure/M1.json` 一起点名，那是并行写者的改动。）

```powershell
git worktree add F:\codist-t08-base 6ade51a
git diff --output=F:\codist-t08-base\t08.diff 6ade51a HEAD
cd F:\codist-t08-base
py -3.12 -m codist.scope_drift check --diff t08.diff --drawing drawings/DRW-0002.md --task T08 --root .
```

结果：R1–R3 退出 2、4 条；R4 追加 `prd_schema.py`，合并后 5 条、无第六个：

| 文件 | 码 | 授权 |
|---|---|---|
| `src/codist/codes.py:60` | `E_OWNER_UNKNOWN` | **R1**：只准追加 `E_TERM_UNDEFINED`、`E_TERM_NO_SOURCE` 两条（已逐字核对） |
| `src/codist/sources_model.py:25` | `E_OWNER_UNKNOWN` | **R1**：`SOURCE_CODES` 登记 `E_ANCHOR_MISSING`；**R1.4** 追加 `retired` 与 `E_SRC_RETIRED_INCOMPLETE`（督导本轮追加授权） |
| `docs/PRD.draft.md:402` | `E_OWNER_UNKNOWN` | **R1.2**：§5.2 两行 + 表头 27→29 + §8 一行（4 增 1 删） |
| `tests/test_codes_have_fix.py:33` | `E_SCOPE_DRIFT`（全局属主 `DRW-0001/T01`） | **R1.2**：仅 `29`→`31`（1 增 1 删） |
| `src/codist/prd_schema.py:31` | `E_OWNER_UNKNOWN` | **R4**：`TOP_KEYS` 加可选 `glossary`、条目七段形状、term 重复（64 增 0 删） |

除上述五条外，worker 的 `git diff` 内所有新增/修改路径都由本任务声明或夹具/测试派生；`docs/anchors.baseline.json` 为新文件且是 `--write` 产物，不是手写。

## 6. 改动文件与行数

`git diff --numstat 6ade51a..9f8bc4e`（代码与测试 16 files, +2317 / -36；本收据另计）：

| 文件 | +/- | 说明 |
|---|---|---|
| `src/codist/codes.py` | +3/-0 | R1：两个术语码 |
| `src/codist/prd_checks.py` | +175/-0 | `check_glossary` 与表格/使用侧判定 |
| `src/codist/prd.py` | +23/-8 | `read_source` 返回原文；`check`/`register` 接线 |
| `src/codist/sources.py` | +226/-6 | `check_baseline`、默认加载、`baseline --write`、retired 复用、R2 判定归一与 `--project` 收敛、R3 旧基线 verdict 类型闸 |
| `src/codist/sources_model.py` | +36/-3 | R1/R1.4：`E_ANCHOR_MISSING`、`retired`、`E_SRC_RETIRED_INCOMPLETE`；R2：retired 只认列表；R3：verdict 类型闸 |
| `docs/PRD.draft.md` | +4/-1 | R1.2 最小同步 |
| `docs/anchors.baseline.json` | +941/-0 | C-02 产物，234 锚点 |
| `tests/test_anchor_baseline.py` | +383/-0 | AC-76 收据 + R2 缺条目/缺 verdict/非法 verdict（22 tests） |
| `tests/test_prd_checks.py` | +149/-1 | 术语表 8 条 + D-02/D-03 行为收据 3 条（55→66） |
| `tests/test_sources.py` | +289/-16 | 基线用例 + retired CLI + R2 dict/`--project` + R3 七种非字符串 verdict（45→54） |
| `tests/test_codes_have_fix.py` | +1/-1 | R1.2：29→31 |
| `tests/fixtures/anchors/{baseline,current-missing-anchor,current-ok}.json` | +53 | 基线夹具 |
| `tests/fixtures/sources/baseline-missing.json` | +13 | 新锚点放行夹具 |
| `tests/fixtures/prd/glossary-missing.md` | +21 | 未定义术语反例 |

夹具共 5 份（任务书 §1 列出的正是这 5 个路径；“六份”是文字计数差，未额外造第 6 个文件）。

R4 另 5 files, +287 / -19（`24f7e51..721c6ca`）：`docs/PRD.draft.md` +4/-1、`src/codist/prd.py` +2/-2、`src/codist/prd_checks.py` +73/-15、`src/codist/prd_schema.py` +64/-0、`tests/test_prd_checks.py` +144/-1。累计 worker（不含督导 `24f7e51`）：21 files, +2604 / -55。

## 7. 提交（小步，信息带 C）

| commit | 内容 |
|---|---|
| `aa5d895` | T08 D-01/C-04：术语表判定与 PRD 接线（`E_TERM_UNDEFINED` / `E_TERM_NO_SOURCE`） |
| `ffd9d59` | T08 D-04/D-05/C-01/C-02/C-03/C-05：锚点基线默认加载、单调性校验与 `baseline --write` |
| `550dea3` | T08 D-05/C-03：`baseline-missing` 夹具锁定新增锚点放行 |
| `f16915a` | T08 R1.2/R1.4/C-01/C-05：码表最小同步与 `retired` 端到端校验（`E_SRC_RETIRED_INCOMPLETE`） |
| `7f2d011` | T08 R2/C-01/C-05：缺 verdict 一律按降级拒、retired 只认列表、`--project` 基线收敛 |
| `9f8bc4e` | T08 R3/C-05：verdict 类型闸，非字符串按非法判定退 2 不崩溃 |
| `721c6ca` | T08 R4/C-04：PRD 机器块承载 `glossary[]`，术语表进签名面 |
| 本提交 | T08 收据：C 表、R1.1–R1.4、R2/R3/R4 修轮与 `scope_drift` 自审（本文件） |

未提交：`dispatch/DRW-0002/T08/ruling-r1.md`（督导自写自提，worker 不碰）。

## 8. R2 修轮（codex 评审）

评审结论：codex 独立评审（stable / gpt-6-astra / high，只读）判**不能收**，1 条 P1 + 2 条 P2；R2 只改这三处，未扩权，未碰 PRD/图纸/账本/reqdiscuss/`prd_consistency.py`。

### 8.1 P1（阻断）静默降级

- **复现**：旧基线含 A=`prd`；coverage 删掉 A 条目或删掉 A 的 `verdict`；`sources baseline --write` 退出 0 并改写基线（检查看到 `None`，`_snapshot` 却把它写成 `pending`）。
- **修法**：新增 `_recorded_verdict(entry)`，`check_baseline` 与 `_snapshot` **共用同一函数**：缺条目 / 缺 verdict / verdict 不在 `VERDICTS` 全部归一为 `pending`。旧 `prd`/`to_prd` 遇到 `undecided`/`pending` → `E_ANCHOR_MISSING`，退出 2，旧 bytes 保留。写路径自己比较，不依赖 `check()` 兜底。
- **新增测试（6 条）**：
  - `test_prd_with_missing_coverage_entry_is_rejected`、`test_prd_with_missing_verdict_is_rejected`、`test_prd_with_invalid_verdict_is_rejected`；
  - `test_write_rejects_missing_coverage_entry_and_keeps_bytes`、`test_write_rejects_missing_verdict_and_keeps_bytes`、`test_write_rejects_invalid_verdict_and_keeps_bytes`：各断言退出 2 且旧 baseline **逐字节不变**。

### 8.2 P2-1 `retired` 只认列表

- `sources_model.retired_complete` 不再接受单个 dict；只有 `retired` 是 list、且至少一条含非空 `id/reason/by/at` 才判为完整。
- 新增 `test_retired_dict_instead_of_list_is_rejected_by_cli`：四字段 dict（非 list）→ 退出 2 且 `E_SRC_RETIRED_INCOMPLETE`。

### 8.3 P2-2 `--project` 误报

- `check_baseline(..., project=...)` 按锚点 id 的 `<project>/` 前缀收敛比较范围；`main` 把 `args.project` 传给 `_check_baseline_findings`，`sources check --project alpha` 不再把 beta 的锚点报成消失。
- 新增双项目测试 `test_project_scope_does_not_report_other_projects_anchors`：基线同时含 alpha 与 beta，`--project alpha` 退出 0。

### 8.4 R2 复跑

- C 表：见 §1（C-01 22、C-02 0/无变化、C-03 0、C-04 66、C-05 52、C-06 0 且 16 条全 `E_AC_UNREACHABLE`）。
- 全量：**797 tests OK / 0 skip / 0 failure**（R1 收据 789，R2 新增 8 条）。
- `scope_drift`：仍恰好 4 条授权文件（见 §5），无第五个。

## 9. R3 类型闸

复评确认 P1 与 P2-1/P2-2 已修好，但发现一条 P2 变阻断：coverage 的 `verdict` 是数组或对象时，`sources_model._check_entry` 的 `verdict not in VERDICTS` 对不可哈希对象抛 `TypeError`，CLI 以 **1** 崩掉，而不是合同要求的 **2**。

- **复现**：旧基线 `alpha/sample#01` = `prd`，coverage 写成 `{"anchors":{"alpha/sample#01":{"verdict":[]}}}`，跑 `sources baseline --write` → 退出 1 + traceback。
- **修法**：`_check_entry` 在任何成员判断之前先做显式类型闸 `isinstance(verdict, str)`；非字符串（`None`、数字、布尔、数组、对象）一律按非法判定报 `E_SRC_BAD_VERDICT` 并返回，不再触碰集合成员判断。`check_baseline` 对旧基线的 `verdict` 也加同样的 `isinstance(..., str)` 闸；写路径的 `_recorded_verdict` 本来就先判类型，再归一为 `pending`，交给单调性拒。没有用 `try/except TypeError` 兜。
- **行为变化**：coverage 条目“缺 verdict / verdict=null”由原来的 `E_SRC_NO_DISPOSITION` 改为 `E_SRC_BAD_VERDICT`（非字符串一律非法判定）；两者都是 block、退出 2，符合 R3 口径。
- **回归（2 条测试 × 7 种输入，均走真 CLI 子进程）**：
  - `test_check_returns_2_for_non_string_verdicts`：`None`、`7`、`True`、空串、纯空白、`[]`、`{}` 七种输入，`sources check` 均退出 **2**（不是 1）且含 `E_SRC_BAD_VERDICT`；
  - `test_write_returns_2_and_keeps_bytes_for_non_string_verdicts`：同样七种输入，`sources baseline --write` 均退出 **2**、含 `E_ANCHOR_MISSING`，且旧 baseline **逐字节不变**。
- **R3 复跑**：C 表见 §1（C-01 22、C-02 0/无变化、C-03 0、C-04 66、C-05 54、C-06 0 且 16 条全 `E_AC_UNREACHABLE`）；全量 **799 tests OK / 0 skip / 0 failure**（R2 797，R3 +2）；R3 时 `scope_drift` 为 4 条授权文件（R4 后见 §10）。

## 10. R4 机器块承载 glossary

操作员 2026-11-01 裁决：术语表必须进机器块，否则签名只覆盖 req/ac 投影、等于签了不含术语表的版本。R4 只做“让机器块承载 glossary”这一件事；PRD 正文由督导改，worker 未碰 `prd/PRD-0001.md`。

- **schema**（`prd_schema.py`）：`TOP_KEYS` 加可选 `glossary`；条目七段 `term / definition / writer / when / fields / empty_state / source_refs` 必填，前六段非空字符串，`source_refs` 非空字符串数组；`term` 重复报 `E_FIELD_OUT_OF_RANGE`。未新增错误码，结构错只用 `E_FIELD_MISSING` / `E_TYPE_MISMATCH` / `E_FIELD_OUT_OF_RANGE`。
- **check**（`prd_checks.py`）：签名改为 `check_glossary(block, findings, text=None)`。块里有 `glossary` → 按块判（重复 term → `E_TERM_UNDEFINED`；`source_refs` 形状/锚点格式坏 → `E_TERM_NO_SOURCE`；使用侧仍按“反引号 + 全大写 token 不在 glossary/codes/EVENT_TYPES”判）；块里没有、正文有段落 → 回退旧正文判定；都没有 → 跳过。正文用例全部保留。
- **接线**（`prd.py`）：`check_file`（含 `--stage list`）与 `register_file` 都传 `block` + `text`。
- **文档**（`docs/PRD.draft.md`）：§3.1 顶层 13→14 并加 `glossary[]`；§3.2 加 glossary 子结构一行；§8 加 2026-11-01 变更一行。
- **测试**（C-04 66→81，新增 15）：schema 侧 8 条（合法、非数组、缺字段、类型错、空字符串、source_refs 空、元素类型错、term 重复）；check 侧 5 条（块内命中、用法未定义、来源坏、term 重复、块优先于正文）；接线 2 条（`--stage list` 与 `register` 各拒一次块内未定义术语）。
- **R4 复跑**：C-01 22、C-02 0/无变化、C-03 0、C-04 81、C-05 54、C-06 0 且 16 条全 `E_AC_UNREACHABLE`；全量 **814 tests OK / 0 skip / 0 failure**（R3 799，R4 +15）。**未改动的 rev11** 上 `{python} -m codist.prd check --stage list prd/PRD-0001.md` 仍退出 **0**。
- **scope**：R4 单独 diff 2 条（`docs/PRD.draft.md`、`prd_schema.py`），均为 R4 授权；合并 worker 累计为 5 条授权文件，无第六个（见 §5）。

## 11. 风险与债务

- **G-49**（rev16，owner supervisor，到期 PRD rev12）：PRD rev11 无术语表，`check_glossary` 在真实 PRD 上未生效；补表与 operator 确认不在本任务。
- **G-50**（rev16）：`tests/test_codes_have_fix.py` 写死 `len(CODES)`、且码表文档要手工同步两处；应改为从表格派生。本轮只按 R1.2 做 29→31。
- `docs/anchors.baseline.json` 是快照：`reqdiscuss/**` 每次追加/改判后必须重跑 `sources baseline --write`；漏跑会被 `sources check --prd` 的默认加载挡住（这正是设计意图）。
- `retired` 的正确用法要求正文保留并标注；物理删除章节仍会先被既有 `E_SRC_UNKNOWN_ANCHOR` 拒绝（R1.4 未授权改这条既有语义）。
- `baseline --write` 对“首次创建”不做 coverage 完整性总检（只拦 `retired` 形状）；若首次快照时账本还有 pending，会写成 `pending`。当前真仓库 coverage 全部有判定（234/234），不影响本轮。
- `prd register` 内部覆盖门禁尚未加载锚点基线（D-04 只要求 `sources check --prd`）；若未来要求注册口也拦基线，应在 `gate_findings` 或注册链统一接入，而不是复制判定。

T08 回执结束。
