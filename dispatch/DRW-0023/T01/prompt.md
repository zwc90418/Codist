# T01：agents_config + config（REQ-167 / AC-193）

你是施工 worker。任务：按 `drawings/DRW-0023.md` 的 **T01** 施工，交付 `AC-193` 的全部 case 通过。

## 硬规矩

1. **只申请不自裁**：遇到图纸说不清的地方，不自己改判据，写 `propose(repair|fix-only|continue)` + 理由，停在当前步。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不设允许写集**：新增模块、拆代码、补测试夹具都不受限；`declared` 只用于影响面评审。
4. **先红后绿**：C-01 必须真的失败（未实现），C-02 起逐条 case 变绿，顺序不许跳。

## 要读

- `drawings/DRW-0023.md`：本任务的 `steps`/`expected`/`deliverables`/`declarations`/`must_not`（机器块里搜 `"T01"`）。
- `prd/PRD-0001.md` 的 `REQ-167` 与 `AC-193`（6 个 case，含 c3 的自审轮次拒绝与 c6 的旧文件字节不变）。
- `arch/ARCH-0001.md` 的 `target_state` 第 4 行与 `agents_config`/`config` 两个 planned 模块条目。
- 既有 `src/codist/worker_config.py`、`src/codist/review.py`、`src/codist/channel_probe.py`：配置与通道的旧布局是只读兼容面，不许改语义。

## 交付

1. `src/codist/agents_config.py`：全局 `~/.codist/agents.json` + 项目根 `.codist/agents.json` 覆写、defaults 1–5 组继承、
   `max_self_review_rounds` 正整数（默认 3，0 与负数拒）、旧布局（reviewers.json / worker/*.json / review-reuse.json）
   只读兼容、`config_digest` 与收据脱敏（只留 channel/provider/model/effort，不泄露密钥与绝对路径）。
2. `src/codist/config.py`：`python -m codist.config` 的 read / write / validate / probe 子命令；
   `project` 缺省 `current` 解析为**项目根**而不是启动目录。
3. `src/codist/review.py`：在 `run` **调用通道之前**裁决自审轮次——超限即拒跑并落 `max_rounds_reached`（AC-193/c3）。
4. `tests/test_agents_config.py`：`AgentsConfig` 类，覆盖 AC-193 的 6 个 case；用临时 `CODIST_HOME`，不碰真实用户主目录。

## 证据（写进 report.md，逐条附命令与输出）

```
py -m unittest tests.test_agents_config.AgentsConfig     # 6 个 case 全绿
py -m codist.config validate --project current           # 退出码与输出
py -m codist.arch check arch/ARCH-0001.md                # 只应多出 W_ARCH_PLANNED_MATERIALIZED
```

## 自评审（你自己发起，别让督导替你发）

```
py scripts/review.py --prompt-file <本任务 review 任务书> --out dispatch/DRW-0023/T01/review-r1.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2
```
P0/P1/P2 修完再复审；结论 `pass` 才写回执。

## 回执 `dispatch/DRW-0023/T01/report.md`

```
# T01 回执
- 结论：done / blocked(propose: <kind> + 理由)
- 改了哪些文件（逐个列）
- 每条 case 的证据（命令 + 退出码 + 关键输出行）
- 自评审轮次与最终结论
- 已知风险（图纸 §5 里落在 T01 的几条，你实际怎么处理的）
```

## 两条本任务专属风险（图纸 §5）

- **CASE_ASSERT**：`expected.assert` 只截了 case 判据的首句；实现时按 `AC-193` 原文整句判，别只满足首句。
- **WIRING_NEG**：wiring 的负例取「该 AC 最后一条 case」，你要确认它真的是业务拒绝（`E_FIELD_OUT_OF_RANGE`），
  不是退出码巧合；不是的话在回执里点名，不要改图纸。

## 督导裁定（针对你的 propose(repair)，图已升 **rev2**，hash 64fc5b0b…）

1. **AC-193/c3 的边界拆开，别再找 T04 要接口**：
   - **T01 只做两件事**：eview.run 在**调用通道之前**读 gents_config.resolve 的 max_self_review_rounds，
     超限即抛拒绝（E_FIELD_OUT_OF_RANGE，message 含 max_rounds_reached），**且通道调用计数为 0**；
     轮次与 dispatch_id 都由**调用方注入**（测试里注入假 id，不读墙钟也不自造真值）。
   - **落 max_rounds_reached 终态与封存材料转交**归 **T04**（worker_notifier 的终态信封）与 **T07**
     （worker 从 dispatch.requested 拿 dispatch_id）。T01 **不**实现这两步，也不写任何终态。
   - 所以 C-04 的验收判据是：通道被调用 0 次 + 抛出含 max_rounds_reached 的拒绝；**不**要求 inbox 文件。
2. **W-01 / W-02 的负例已改**：不再用 c6（旧布局只读、退出 0），改用 **AC-193/c2「拒绝无效配置」**。
   你按 c2 断言真的返回 E_FIELD_OUT_OF_RANGE；若 c2 也不是业务拒绝，写在回执里，别自己改图。
3. 剩下的照原合同做：C-01 红灯已在，从 C-02 起逐条 case 变绿；四个交付文件见上；自评审后写回执。
