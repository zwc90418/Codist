# DRW-0001 rev29 独立评审（r4，只读，按督导新口径）

你是独立评审者。只读：可以读文件、可以跑**只读单命令**；**不要跑测试套件**；不要改任何文件。

## 督导口径（2026-11-17 裁定，必须按此判）

- **注册前全量套件因「rev29 未注册」而红是预期，不以此判 fail**；全量套件的门是「注册后跑」，
  由督导在 `drawing check --stage full` + `plan --write` 之后跑并留证。
- 本轮只看：**图纸内容**（rev29）、**6 条 findings 是否真修**、**证据能否复跑（单命令级）**。
- 不许因为「评审记录曾预填 pass」把整份结论再判 fail —— 那条已经作为 finding 记录在案并改正
  （记录现在在评审之后生成）。

## 评审对象

- rev29 的机器块：`drawings/DRW-0001.rev29.json`（`revision=29`、`codist/drawing@7`、
  `drawing_hash=82aad9cf…`；**rev29 已在账本 seq260 注册**）。
- `drawings/DRW-0001.md` **现在是 rev30**（督导 20:38 的事故修复稿，`drawing_hash=058659a3…`）；
  rev30 由督导的另一轮负责，**不要评审它**，只在必要时确认 rev29 的块能从 `.rev29.json` 读到。
- 6 条 findings 的处置：`report.md` §1；`@7` 迁移：`report.md` §2；干跑：`dispatch/DRW-0001/dry-run.md`
  的 `## rev29 干跑`；评审历史：`codex-r1.md`、`codex-r2.md`、`codex-r3.md`。
- 记录：`reviews/DRW-0001.rev29.review.json`（当前 `conclusion: fail`，`findings[]` 9 条）。

## 只判三件事

1. F-01…F-06 在 rev29 的块里是否真修（不是改措辞），`@7` 迁移有没有顺手改别的。
2. 证据能否按单命令复跑（可以跑 `py -m codist.drawing check --stage list drawings/DRW-0001.md`、
   `py -c` 读块、`py -m unittest <单个测试模块>`；**不要**跑 `discover`）。
3. 有没有**新的、能在不动 rev30、不动 `prd/`/`arch/`、不改 src 的前提下修掉**的 P0/P1/P2。
   需要改冻结块/别的图/工具的，请写成「督导/rev30」而不是要求本轮修。

## 已知且已登记、不要再当 finding

- F-08（clean-copy 最小根上的 `@7` `E_CREATED_COVERAGE`）：要补 `created` 覆盖 `tests/**`，只能 rev30。
- `E_ENTRY_REF_RESOLUTION`（DRW-0003/0004 引 DRW-0001 rev28/EP-04）：引用视图不保契约 schema 的工具缺口。
- DSH 四码没进 `KNOWN_REJECT_CODES`：督导裁定**不加码表、不改 src**，保持参数守卫负例，
  四码收据由 T07 的 `tests.test_dsh_bridge` 实跑与 X-01 承担。
- F-05/F-06 的 ARCH/代码矛盾：督导裁定不在 A① 改，登记 P2-DEBT。
- `tests.test_owner_handover` 的 DRW-0003/0004 期望漂移：本轮不修，注册后由督导核。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```
