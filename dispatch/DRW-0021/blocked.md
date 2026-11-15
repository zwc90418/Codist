STATUS: blocked

# DRW-0021 rev1：图纸 + `@2` 评审记录已定稿，只剩一处**两图共享**的上游门缺陷

## 一句话

图（`drawing_hash = b8846454…`）与 `reviews/DRW-0021.rev1.review.json`（`@2`，pass，0 findings，
绑定定稿字节）都已落盘；评审 r6 在最终 pin（PRD rev33 / ARCH rev19）与最终字节上复核，P0–P3 = 0。
`drawing check` 仍是 **exit 2**，只剩 **8 条 block finding**，全部是同一个原因：
**`prd_revision.review_gate` 读不了 `codist/review@2` 形状的 PRD 评审记录**。
这 8 条在 DRW-0020 上一模一样（实测），不是本图的缺陷；修法是 `src/` 或注册顺序，二者都不在本轮写权内。

## 已交付

| 产物 | 值 |
|---|---|
| `drawings/DRW-0021.md` | rev1，`@7`，M7，`drawing_hash = b8846454efb00449e4726335b3f610fa7526ece952866c6e0ce6965b84cc10a2`，93852 字节，`sha256 = 77225459f5ddd5e035fc07afd7893debe7daf072af1dc6190a63e9fca30a204b` |
| pin | PRD-0001 **rev33**（`133accf1…`）/ ARCH-0001 **rev19**（`9377c816…`），`review_store.latest_revision('.','arch','ARCH-0001')` = 19 |
| `reviews/DRW-0021.rev1.review.json` | `codist/review@2`、`drawing`/`baseline`/`已出图未开工`、`conclusion=pass`、`findings=[]`、`exits` 六条、`at=2026-11-16T02:52:40+08:00`；`validate_report` → `[]`，`sha256` 与图纸当前字节一致 |
| 自评审 | r1 fail(0/4/6/1) → r2 fail(0/2/2/1) → r3 fail(0/0/1/2) → r4 pass(0/0/0/1) → r5 **pass(0/0/0/0)** → **r6 pass(0/0/0/0)**（最终 pin/字节） |
| 证据 | `dispatch/DRW-0021/run/01`（check=2，8 block）、`02`（list=2）、`03`（arch=0）、`04`（doctor=0） |
| 干跑 | `dispatch/DRW-0021/dry-run.md` **未动**（补充 §3）；其 hash 绑定 `b8846454` 恰好仍是定稿值 |

## 唯一卡点：PRD 首图评审门只认 legacy 形状（8 条）

`E_DECISION_INCOMPLETE /review/artifact` + 7 条 `E_DECISION_MISSING`（`/atomicity`、`/architecture`、
`/architecture_novice`、`/capabilities`、`/reviewer/read_prd`、`/reviewer/read_first_extraction`、
`/blind_extraction`）。

事实链：
- `prd_revision.review_gate` 对「还没有已注册图钉它」的 PRD 版本，要求
  `reviews/<PRD>.rev<n>.review.json` 是 **legacy** 形状（顶层 `artifact` + `atomicity`/
  `architecture`/`capabilities`/`reviewer`/`blind_extraction` 段）。
- 现盘上的 `reviews/PRD-0001.rev33.review.json` 是 `codist/review@2`（`input.artifact`，无上述段）。
- 实测 `drawings/DRW-0020.md --stage list`：同一组 8 条（外加它自己的占位缺失）→ **两图共享**。
- 该门在「任一已注册图钉住 rev33」时会整段跳过（`_registered_drawing_pins`），但现在两图都未注册。

**可执行下一步（任选其一）**：
1. **DRW-0020 先注册**：它注册后即钉住 rev33，本图的这道门自动跳过（但 DRW-0020 自己首次注册时
   仍会撞同一组 8 条，除非先做 2 或 3）。
2. **修门**（`src/codist/prd_revision.py`）：legacy 分支前置 `review_record_gate` 的 `@2` 判定，
   与图纸注册门同一口径（这是 M6 已做过的同一件事，只是没覆盖到 PRD 首图门）。
3. 给 rev33 补一份 legacy 形状记录——会覆盖督导刚写好的 `@2` 记录，**本轮不做**。

影响面记录已由督导在 `arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json` 落盘（level `none`），
原先的两条 `E_IMPACT_HOLD` / `E_IMPACT_GRANT_SHAPE` 已消失；`E_PLACEHOLDER_MISSING` 也已被
本图的 `@2` 记录消掉。

## 其他边界

- 写权：`drawings/DRW-0021.md`、`dispatch/DRW-0021/**`、`reviews/DRW-0021.rev1.review.json`
  （第三项按补充 §2）。没碰 `prd/`、`arch/`、`ledger/`、`src/`、`tests/`、`docs/`；**没有 Git**。
- 没写实现、没注册、没改 `dry-run.md`；`confirmation` 无 `reason` 键（键闭集），理由在正文 §4–§7。

## propose

`propose(continue)`：图与评审记录都已定稿，建议修一次 `prd_revision.review_gate`（或让 DRW-0020
先注册）后重跑 `py -m codist.drawing check drawings/DRW-0021.md`；本图与记录不需要再改。
