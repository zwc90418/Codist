# T05 第 4 轮审查裁决（R2 修轮）

> 督导裁决，2026-10-24 21:40 +08。审查方：codex（`dispatch/DRW-0002/review-round4-codex.md`，判**不能收**，4 条 p1）。
> 我逐条独立复现了 4 条 p1（脚本在仓库外，结果见 §0），**4 条都成立**。R2 是 fix-only 轮。

## 0. 我的复现（与 codex 一致）

| # | 反例 | 实测 |
|---|---|---|
| p1-1 | `drawings/REGISTRY.json` 里该图最大 rev 13、块是已注册的 rev14、PRD 最新 rev2 | `E_PRD_HASH_MISMATCH`：`新 revision 必须钉最新已注册的 PRD rev2（DRW-9990 rev14 当前钉 rev1）` —— **历史图被误拒** |
| p1-2 | `early` 夹具 + 一行 `{"seq":1,"type":"milestone.closed","payload":{"milestone_id":"M1"}}` | `scan` = **pass / 0**（应 2）—— 未过校验的账本行当成了收口证据 |
| p1-3 | `early` 的 M2 去掉 `after` / 改成 `"M1"` / 改成 `[1,null]` | 三种都 **pass / 0**（应 2）—— 坏输入被当成"没有前置" |
| p1-4 | T02 声明 `created: [{path: "src/codist/"}]`，T01 拥有模块 `alpha → src/codist/alpha.py` | `declaration_issues == []`；`judge_file(新文件 src/codist/alpha.py) is None` —— 目录声明吃掉了别人的新增路径 |

p1-4 还有半边是我加的：**即使不写任何 `created`**，同一条新文件也放行（`judge_file` 的"新文件"分支在全局属主判定之前 return）。这条按旧图规则①是"新增放行"，但对**已经属于别的任务模块前缀**的路径不该放行 —— 那正是 T02 的 F2 想堵的口子。

## 1. 本轮必修（F1–F8）

### F1（p1）「已确认版本」改用账本事实，不用 registry 索引

- `prd_revision` 自己读 `Ledger(root).verified_events()`，取 `type == "drawing.validated"` 的 `(payload.drawing_id, payload.revision, payload.drawing_hash)`。
- 判定改为：
  1. `(id, revision, hash)` 命中 → **豁免**（历史已确认版本，REQ-37）；
  2. 同 `(id, revision)` 但 hash 不同 → **不豁免**，也**不新报码**（重写由 `drawing.py` 的 `E_REVISION_REWRITTEN` 判，别重复实现）；
  3. 该图在账本里**一条事件都没有** → 不判（首版收窄，G-32 不动）；
  4. 否则（有事件、本次是更大 rev）→ 必须钉最新已注册 PRD，否则 `E_PRD_HASH_MISMATCH`。
- 账本不可读（`LedgerError`）→ **不判**并在消息里不加码；账本健康由注册门禁负责。这条边界写进收据。
- `_latest_prd` 仍可用 `prd/REGISTRY.json`（它是 PRD 版本的索引；真正要换的是"图是否已注册"这一事实）。

### F2（p1）收口证据必须来自验证过的读取面

`_closed_milestones` 改用 `Ledger.verified_events()`；`LedgerError`（含封套/链校验失败）→ 按**未收口**处理，message 明写"账本未通过验证，无法确认收口"。手写的裸 `milestone.closed` 行必须被拒。

### F3（p1）plan 严格校验，坏输入一律拒

`_load_plan` 之后加一层结构校验；任一条不合规 → `E_MILESTONE_UNKNOWN`（`/milestone`），message 点名 **第几个条目 / 哪个键**：

- 条目必须是对象；`id` 必须是非空字符串且**唯一**；
- `after` **必须存在**且是**字符串数组**，每个引用都必须是已声明的 id，不许指向自己；
- `milestones` 不是数组、是空数组 → 拒绝（不是"没有里程碑所以放行"）。

现状对照：`milestones.MILESTONE_REQUIRED` 本来就要求 `after`，所以这不是加严，是对齐。

### F4（p1）新增文件也过全局属主判定；目录 `created` 检查被它覆盖的已有路径

`src/codist/ownership.py`（**本轮授权**，见 §2）：

1. `judge_file` 的新文件分支：保留 `baseline`/`prd/` 两条检查之后，调 `_global_owner_drift(...)`；它返回 Issue 就返回它，否则才 `return None`（无属主的真正新文件仍然放行）。
2. `_check_created_global`：当条目以 `/` 结尾且 `baseline` 不是 `None` 时，取出 `baseline` 里被该目录覆盖的路径，逐个 `owner_of`；属主不是本任务（且不是 validator）→ `E_SCOPE_DECL_INVALID`，message 点名被覆盖的路径。
3. 补三条回归（`tests/test_ownership.py`，授权同轮）：
   - 目录 `created` + baseline 里别人的文件 → `E_SCOPE_DECL_INVALID`；
   - 新文件落在别人模块前缀 → `judge_file` 非 `None`；
   - 全新路径（无属主）→ `judge_file is None`（规则① 仍成立）。

### F5（p2）`scan` 不许把"判不了"当"不失效"

`_stale_findings`：`prd`/`scope` 缺失或类型不对、`prd.id` 不是字符串、`prd.rev` 不是整数 → 抛 `InputError`（退 3，message 点名图与字段）。`scope.req_refs`/`ac_refs` 里出现非字符串 → 同样 `InputError`（不再静默过滤）。

### F6（p2）BOOTSTRAP 收紧到期与范围

豁免条件改为**三条同时成立**：`drawing_id == "DRW-0003"` **且** 该里程碑的未收口前置**只有 M1** **且** M1 仍未收口。其余情况（如 0003 声明 M3、M3 的前置里含 M2）照常 `E_MILESTONE_NOT_READY`。注释与收据都写"到期 = M1 收口，届时删除整个表"。

### F7（p2）坏 UTF-8 不许逃出 0/2/3

`main` 的异常面补 `UnicodeError`（`UnicodeDecodeError` 是 ValueError 子类，会以退 1 冒出来）。`prd/REGISTRY.json`、`prd/*.md`、`docs/plan.milestones.json`、图纸 md 的坏编码一律退 3，message 写"输入不可用"。

### F8（p3）测试的三处空跑/错前提

- `test_prd_revision.py:386` 附近：历史产物那条测试没有写入被扫描的图，`stale_drawings(root) == []` 是空枚举通过 → 补写图后再断言。
- `:665` 附近：注释说"当前 rev2 已注册"，夹具只登记 rev3 → 用准确的已注册条目（并说明它测的是"已注册版本的重复校验"）。
- `:838` 附近：别拿 `DRAWING_CODES[...].fix` 当期望文本（自证），改成断言"输出含 `fix: ` 且下一行非空"，或写死一条字面 fix。

## 2. 授权（仅 R2 这一轮）

| 文件 | 允许的改动 |
|---|---|
| `src/codist/prd_revision.py` | F1/F2/F3/F5/F6/F7 全部 |
| `src/codist/ownership.py` | F4 的两处 + 不碰其它函数 |
| `tests/test_prd_revision.py` | 相应测试 + F8 |
| `tests/test_ownership.py` | F4 的三条回归 |

**不许**改 `drawing.py`、`drawing_prd.py`、`drawing_registry.py`、`prd_registry.py`、`milestones.py`、码表、`drawings/**`、`prd/**`、`docs/plan.milestones.json`、`ledger/**`、共享夹具。若 F1 的正确修法必须动 `drawing.py` → 停下写 `proposal-3.md`。

## 3. 复跑（写进收据 §12）

```powershell
{python} -m unittest tests.test_prd_revision
{python} -m unittest tests.test_ownership
{python} -m unittest discover -s tests -t .          # 期望 0 FAIL / 0 skip
{python} -m codist.prd_revision scan --root .        # 0
{python} -m codist.drawing check drawings/DRW-0001.md ; ...DRW-0002.md   # 0 / 0
{python} -m codist.drawing check --stage list drawings/DRW-0002.md       # 0
{python} -m codist.milestones check                  # 0
```

自审按**字面**配方（临时 worktree 用 `c893e2e`）跑一次；本轮 `ownership.py` 又改了一次，所以 expected findings 会再 +1（同样是授权条目，点名即可，不算越界）。

再补一条**反例复跑**（把 codex 的四个反例写进测试，不只是手跑）：F1 索引滞后、F2 未验证账本行、F3 三种坏 `after`、F4 目录吃文件。

## 4. 记账

- 收据追加 §12：F1–F8 逐条 → 改法 → 新增/修改测试名 → 修前/修后。
- 合同级（**不要本轮修**，我入册）：首版适用面（G-32）、`changed_refs` 只看 `statement`/`criterion`/`verify` 的字段投影（G-33）、930 行测试 vs `file_lines: 400`（R15-13）、空 `drawings/` 时 scan 直接 pass 的覆盖边界（p3）。
- 提交信息带 `T05-R2`。
