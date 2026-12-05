# PRE-M4 前置决定（M4 首轮工单依据）

> 时间：2026-11-05。性质：**设计件**，只写结论、理由、到期与验收，不含实现与代码。
> 本轮施工不写账本、不注册、不改 `src/**` / `tests/**` / `drawings/**` / `docs/closure/**`。
> 关联：`docs/TODO.md` 的「M3 状态」与 pre-M4 清账行、`docs/M2-EXECUTABILITY-DESIGN.md` §8 末尾第 13 条、
> `dispatch/PRE-M4/report.md`。

## 1. 夹具一次性：选 (a)，图纸步骤改成“先复制到临时根再跑”

**结论：M4 首轮优先选 (a)** —— 改图纸步骤：每条会写静态夹具的命令先复制到临时根，再在临时根里跑；
由 `DRW-0004` / `DRW-0012` 升版承载（预计 +4 事件：2 条 `operator.override` + 2 条 `drawing.validated`）。
(b) 扩 `src/codist/closure.py::_needs_isolation`（把 `--root tests/fixtures/...` 的写命令也隔离）作为**备选**，
只有在 (a) 因图纸变更成本被否时才启用；启用前必须由 codex 判定“隔离执行是否改变证据语义”（命令的 argv / 退出码 /
输出摘要不变，但 cwd 与副作用位置变了）。

**理由（根因，别再写成“测试没隔离”）**：

- 测试代码已经复制临时根：`tests/test_change_dependency_e2e.py` 的 `self.copy` 就是临时根复制；
- 真正写静态夹具的是**图纸步骤命令**：`docs/closure/M3.json` 里有 5 条
  `--root tests/fixtures/close-cycle` / `amend-cycle` / `scope-change` 的 `drawing close/reopen/amend`
  （DRW-0012 的 T04/C-02、T06/C-02、C-04、C-05、C-06）；
- (a) 让图纸自证“证据在临时根里产生”，不改变工具语义，也不需要重算闭包规则；
  (b) 改工具行为，先要回答“隔离后证据还是不是同一条证据”，风险和评审面都更大。

**到期：M4 首轮**（第一条 M4 图纸注册前完成，或与首图同批升版）。

**验收（只读可复核）**：

1. 连续两次 `{python} -m codist.closure check --milestone M3 --json` 均 `ok:true` / `gaps:[]`，且
   第二次前后 `git status --porcelain -- tests/fixtures` 为空；
2. 运行后 `tests/fixtures/{close-cycle,amend-cycle,scope-change}` 下不出现新的 `*.rev2.json`、不改已入库文件；
3. 若选 (b)：同一验收 + codex 对“证据语义未变”的明确结论；否则 (b) 不落地。

**复位命令（本轮不跑，留给督导/复核者）**：

```text
git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change
Remove-Item tests/fixtures/close-cycle/*.rev2.json, tests/fixtures/amend-cycle/*.rev2.json, tests/fixtures/scope-change/*.rev2.json -ErrorAction SilentlyContinue
```

## 2. `arch check` G-2（drivers / layers / ADR / 棘轮未接线）：不接

**结论：督导决定不接。** `arch check` 现有的 schema / 映射 / 证据三项保持为机器门，这四类继续由人工复核。

**理由**：drivers / layers / ADR / 棘轮属 **ARCH 语义层**，接进机器门需要新的 ARCH 契约与 REQ 授权
（不是补一个检查器就能完成）；而 M3/M4 对 ARCH 的 pin 需求已被现有三项覆盖——pin 门按
“读当前 ARCH 正文 + 对 `arch.registered` 事件的 `arch_hash`”即可复核，不需要再扩机器门。
在没有新需求授权前接线，会把没有契约依据的判定变成阻断。

**到期点变更**：原写“下一张引用 ARCH 的图注册前”，改为 **M4 首图注册前评估一次**；若届时仍不做，
转 **M5 议题**（不在 M4 内反复挂账）。

**验收**：M4 首图注册记录里有一条明确结论（“仍不接”或“有 REQ 授权后接”），并指向本条；
`arch check` 的退出码与现有三项不变。

## 3. `arch_register` 无内容快照 G-1：留 M4+

**结论：留 M4+，本轮不改契约。**

**理由**：给 `arch.registered` 加 `arch.content` 或 sidecar 快照是**契约变更**（需要 `arch@3` 与新 REQ/AC），
会同时改事件形状、payload 校验和消费者；当前 pin 门按“读当前 `arch/<id>.md` 正文 + 对事件 hash”已经可以
复核“pin 的是不是已注册内容”，离线重建 ARCH 正文只是便利性缺口，不是 pin 正确性的缺口。

**到期：M4 设计轮**。若 M4 图纸明确要求“离线重建 ARCH 正文”（例如没有 git 正文时的审计场景），
再升 `arch@3` 并补 REQ/AC；否则不主动升版。

**验收**：M4 设计轮给出“升 / 不升”的结论与理由；不升时 `arch check` 仍能对现有 ARCH 做三方 hash 复核。

## 4. 督导后续动作清单（本轮之后）

1. 补 `milestones.confirmed` rev17：
   `{python} -m codist.milestones confirm docs/MILESTONES.draft.md --root <仓库根>`。
   预期：**plan rev7 / `prd_rev=17`**，+1 条账本事件（seq166）；`{python} -m codist.plan --check` 仍 exit 0。
   **已执行（2026-11-05）**：`milestones.confirmed` **seq166**（plan rev7 / prd_rev17，6 里程碑 / 90 REQ），
   `docs/plan.milestones.json` 字节未变，`plan --check` 0。
2. 跑 `{python} -m codist.closure check --milestone M3 --json`：
   仅当 `event_digest_matches:false` 才 `closure confirm --milestone M3`（≤1 条事件）；
   否则保持 seq165 不动。**不要重收口 M1/M2**（见 `docs/TODO.md` 的 M1/M2 摘要行）。
   **已执行（2026-11-05）**：`ok:true` / `gaps:[]` / `event_digest_matches:true`（digest `eb628d84…` 未变），
   **未重收口**；运行确实写脏了三个夹具，已按 §1 复位（见 `closure-check-m3.txt`）。
3. 需要时按 §1 的复位命令清理夹具；M4 首轮按 §1 的 (a) 修隔离。
4. 提交本轮文档与 `dispatch/PRE-M4/**`；不注册、不改图纸、不改账本历史。
