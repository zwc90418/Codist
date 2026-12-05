# REPAIR-02/R01：ARCH 投影补齐 + PRD rev37 代签豁免

<!-- preflight: task=REPAIR-02/R01 order=dispatch/M8/REPAIR-02/R01/order.json stage=build write=arch/REGISTRY.json,tests/test_artifact_review.py,docs/PROGRESS.md,dispatch/M8/waivers/operator-signature-rev37.md -->

你是 `F:\codist`（施工链工具仓，不是产品业务仓）的施工 worker。M8 已收口（12/12 门禁绿），本单只清两笔**簿记债**，不碰 `src/**` 实现。两笔债各有一个"红线"，越线即失败。

## 0. 硬规矩

1. **只写** write 集四个路径；其余一律不写，尤其 `prd/**`、`ledger/**`、`arch/ARCH-0001*.md`、`arch/ratchet.json`、`drawings/**`、`reviews/**`、`src/**`、`dispatch/M8/OPS-LOG.md`。
2. **不写 Git**（不 `add`/`commit`/`checkout`/`stash`）。改动留在工作树，督导验收后提交。
3. **不跑全量 `unittest discover`**（约 21 分钟，会挂死本轮）；只跑第 3 节列出的证据命令。
4. **红线 A**：`arch/REGISTRY.json` 只能**新增** rev29/rev30/rev31 三行，既有 26 行一字不动；不许手改哈希。
5. **红线 B**：不许伪造 operator 签名。PRD rev37 保持 `by: agent`，用豁免文件说明授权来源；不许把测试的 `else` 分支放宽成"agent 也算"。
6. 任何一步与预期不符（rebuild 改动超出 3 行、测试仍红且原因不在本单范围）→ **停**，写 `propose-r1.md` 说明冲突，不要硬改。

## 1. 任务 A：ARCH 投影补齐（测试红：26 != 29）

`tests/test_arch_registry_complete.py` 断言 `arch/REGISTRY.json` 与账本里全部已注册 ARCH 版本一致。账本已有 rev1–31，投影停在第 26 版，缺 **rev29/rev30/rev31** 三行（对应 `arch.registered` seq326/394/409）。

做法：

1. `py -X utf8 -m codist.arch rebuild --dry-run --json` 先看 projection，确认 `ok: true`。
2. `py -X utf8 -m codist.arch rebuild`。
3. `git diff --stat arch/REGISTRY.json` 与 `git diff -- arch/REGISTRY.json`：**期望只新增 3 行**（rev29/30/31），既有行不变。若既有行被重写 → 停，`propose-r1.md` 附 diff。
4. `py -X utf8 -m unittest tests.test_arch_registry_complete -v` → 必须 ok。
5. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0。

## 2. 任务 B：PRD rev37 代签豁免（照 M5B rev29 先例）

已核事实：

- `prd.registered` **seq325**，`revision=37`，`confirmed_by=agent`，`confirmed_at=2026-11-23T02:33:17+08:00`；
- 操作员 2026-11-23T01:45+08:00 授权 M8 夜间全链代签，capability_ref 见本单 `order.json`；
- 先例：`dispatch/M5B/waivers/operator-signature-rev29.md` 与 `dispatch/M7B/waivers/operator-signature-rev35-36.md`。

### 2.1 新建 `dispatch/M8/waivers/operator-signature-rev37.md`（下面代码块内逐字落盘，只允许补一个日期副标题）

```
# 授权特例：PRD rev37 的首签是 agent（2026-11-23）

## 事实

- PRD rev37 由督导（agent）代签，`prd.registered` seq325 记 `confirmed_by=agent`，
  `confirmed_at=2026-11-23T02:33:17+08:00`。
- 操作员于 2026-11-23T01:45+08:00 授予 M8 夜间全链代签：
  `operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`
  （capability_ref 见 `dispatch/M8/REPAIR-01/F05/order.json` 与
  `dispatch/M8/REPAIR-02/R01/order.json`）。
- 账本 append-only，seq325 不可改写；把文件改成 operator 会与事件不一致（`E_REGISTRY_MISMATCH`）。

## 处置

- 保留 seq325 的 agent 首签，不回写、不伪造 operator。
- `tests/test_artifact_review.py` 的两条 operator 签名断言对 **rev37** 显式放行
  `agent`，并引用本文件；其它版本仍必须是 operator。
- **rev38 起恢复常态：注册前必须 operator 首签**。若 M9 开工前仍未出现一次
  operator 首签、或 operator 未书面追认 rev37，M9 的 PRD 门禁不得放行。

## 授权来源

`operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签`
```

### 2.2 改 `tests/test_artifact_review.py`（只加一个显式例外）

`PrdOperatorConfirmationTest` 里两条断言现在把 rev35/36 并成一个分支。给 rev37 **单独加一个 `elif` 分支**（不要并进 35/36 元组，因为 waiver 文件不同）：

- `test_every_prd_revision_is_confirmed_by_the_operator`：在 `elif revision in (35, 36):` 分支**之后**加
  ```python
  elif revision == 37:
      # agent 代签，操作员 2026-11-23T01:45+08:00 授权 M8 夜间全链代签；
      # 账本 append-only，不追改 seq325；见 waiver。rev38 起恢复 operator 首签。
      self.assertTrue((ROOT / "dispatch/M8/waivers/operator-signature-rev37.md").is_file())
      self.assertEqual(payload.get("confirmed_by"), "agent")
  ```
- `test_current_prd_block_is_operator_signed`：同样在 `elif block.get("revision") in (35, 36):` 之后加 `elif block.get("revision") == 37:`，内容对称（文件存在 + `confirmation.get("by") == "agent"`）。

不许改 `else` 分支的 `operator` 断言，不许把断言改成 `assertIn(..., ("operator","agent"))`。

## 3. 证据（输出追加到 `dispatch/M8/REPAIR-02/R01/evidence.log`，用 `*>` 或 `| Tee-Object`，别吞 exit code）

```
py -X utf8 -m unittest tests.test_arch_registry_complete tests.test_artifact_review -v
py -X utf8 -m codist.arch check arch/ARCH-0001.md
py -X utf8 -m codist.plan --check
py -X utf8 dispatch/M8/tools/run_gates.py
```

- `plan --check` 若非 0：先跑 `py -X utf8 -m codist.plan --write`（只允许它写 `docs/PROGRESS.md`），再复跑 `--check`，两次输出都进 evidence.log。
- `run_gates.py` 的 12 行必须**全部 `exit=0`**。把最后 12 行原样贴进报告。

## 4. 自评审（必须做，落盘后再写回执）

评审提示从 stdin 传入，评审者只读、不许跑测试：

```
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M8/REPAIR-02/R01/review-r1.md -
```

评审提示要覆盖：① rebuild 是否只增 3 行、哈希是否来自账本（逐行对 seq326/394/409）；② 测试是否只加 rev37 显式例外、`else` 是否仍要求 operator；③ waiver 事实是否与账本 seq325 一致、是否宣称了不存在的授权；④ 有没有顺手改到 write 集之外。P0/P1 必须修后复审到 pass。

## 5. 回执 `dispatch/M8/REPAIR-02/R01/report.md`

```
## 结论
（一句话：两笔债清了没有；失败就写停在哪一步、哪条红线）

## 改动
（文件 → 变化；arch/REGISTRY.json 附「新增 3 行、既有 0 行变化」的 diffstat）

## 证据
（每条命令 + exit code + 关键输出；12 道门禁最后 12 行）

## 自评审
（轮次 / P0 P1 P2 计数 / 结论 / 修了什么）

## 风险与欠账
（没有就写「无」；不得漏报）
```

回执必须**最后**写（评审文件落盘之后），否则视为没做自评审。
