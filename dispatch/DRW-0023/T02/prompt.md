# T02：channel_adapter（REQ-168 / AC-194）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev3**）的 **T02** 施工，交付 `AC-194` 全部 case 通过。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(repair|fix-only|continue)` + 理由，停下当前步，别自己改判据。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **越界即报**：需要改图纸没列的既有文件，先在回执里点名并 `propose(repair)`，不要顺手改掉
   （T01 这么做被督导退过一次，最后靠图纸 rev3 补登才收下）。
4. **先红后绿**：C-01 必须真的失败，C-02 起逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T02"`（`steps`/`expected`/`deliverables`/`declarations`）。
- `prd/PRD-0001.md` 的 `REQ-168` 与 `AC-194`（4 个 case：c1 协议与进程树、c2 占位与退避、c3 三通道录制回放、c4 无 `--json-schema` 通道按退出码+收据判定）。
- 既有 `src/codist/channel_probe.py`（T01 刚给它加了 `WorkerPlanMissing`）与 `src/codist/agents_config.py`（T01 交付的配置面，读 `channel/provider/model/effort/project/timeout_s/priority`）。

## 交付

`src/codist/channel_adapter.py`：薄通道协议只有两个方法
`probe(group) -> ProbeResult` 与 `execute(group, request) -> ExecResult`；
原生装配 `agy` / `codex` / `dsh`，保留离线 `fake`；`custom-cli` 只许六个占位符
`{provider}/{model}/{effort}/{project}/{prompt_file}/{output_file}` 且 `shell=False`；
按 `priority` 串行探针锁定首个可用组，全不可用按 **15m/1h/3h** 退避且**不扣业务轮次**；
共用进程基座管 EOF（stdin 写毕即关）、大流排空落盘、超时后父子进程树都退出。
`tests/test_channel_adapter.py` 的 `ChannelAdapter` 覆盖 4 个 case，**默认套件只用 fake**，不实调真实通道。

`AC-194/c3` 的三通道细节必须照做：`agy` 只读评审用 `--mode plan`（**不是** `--sandbox`）；
执行 argv 含 `--print` 与 `--output-format stream-json`，`--model`/`--effort` 与命中配置组一致，
用 `--json-schema` 取结构化终态；施工请求限定到解析后的项目根，不引入文件级允许写集；
`dsh` 用独立签名会话且显式 `selectModel` 钉模型；`codex`/`dsh` 这类没有 `--json-schema` 的通道
按退出码 + 收据共同判定并记录终态。

## 证据（写进 report.md）

```
py -m unittest tests.test_channel_adapter.ChannelAdapter
py -m codist.arch check arch/ARCH-0001.md      # 只应多一条 W_ARCH_PLANNED_MATERIALIZED
```

## 自评审

`py scripts/review.py --prompt-file <你的 review 任务书> --out dispatch/DRW-0023/T02/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T02/report.md`

结论（done/blocked + propose 种类与理由）、改了哪些文件（**逐个列，含图纸没列的**）、每条 case 的命令+退出码+关键输出、
自评审轮次与最终结论、§5 已知风险在本任务的处理（WIRING_NEG / CASE_ASSERT）。

## 督导裁定（图已升 **rev4**，hash 4bbf188b…）

1. **AC-194 只有 c1–c3**。我 prompt 里写的「4 个 case」是我的笔误，撤回；c4 不存在，不要再找它的命令。
2. **W-03 负例已改绑 c2**（非法占位）。另外仍要求：c3 里也要验证 {input} 这类非法占位返回 E_FIELD_OUT_OF_RANGE
   且**执行器调用次数为 0**——c3 退出 0 本身不算负例证据。
3. **dsh / codex 的终态判据**：接受「桥接进程退出码 + 本次收据（hash 与本次请求绑定）+ 可区分成功/失败的会话终态字段」。
   明确**不接受**「等待文件出现」或「prompt 入队成功」当终态。若桥接确实拿不到会话终态，execute 返回
   	erminal_state_unverifiable 的失败并记入终态，不许假装成功；这条写进你的实现注释与回执。
4. 需要改图纸没列的既有文件，先 propose(repair) 点名，不要顺手改（T01 因此被退过一次）。
