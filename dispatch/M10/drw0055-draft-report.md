# DRW-0055 候选回执

**候选已起草，图纸门禁未通过。** `drawings/DRW-0055.candidate.md` 采用 `codist/drawing@7`，只有 M10B/T01，钉已注册 PRD rev51，保留指定的两条 REQ 与 AC。只读 `list` 实测退出 **2**；剩余阻塞是确认计划、前置收口和评审文件，不是候选格式。ARCH 实测退出 **2**，只有起草前同样的三条棘轮红。

## 覆盖与不做

| backlog P | 本图判据 |
|---|---|
| C-01 | 平铺 `review` 等价于 `review.code`，复跑 D-CH7 的 agents-only code 路径及 AC-193 既有配置回归。 |
| C-02 | 按 `review_schema.TYPES` 验证分组，`prd` 与 `code` 互不串组，检查两个哈希和命中组；AC-170 只复跑现有 worker 用例。 |
| C-03/C-04 | 任意类型有旧文件仍走旧路径，坏文件不降级；没有旧文件且缺有效 PRD 组时拒绝并指向 `.codist/agents.json` 的 `review.prd`。 |
| C-05 | `review run` 非 code 路径仍调用 `reuse`，测试真实接缝；该阶段应成功空操作，不读取或证明复用，旧 code 缺声明/漂移仍拒。 |
| 不做/后续 | 不手造 `reviewers.json`，不改探针串行、回退、退避、报告只读/哈希绑定、CLI、worker 或注册门。真实配置、集成运行和 rev52 注册由 M10B 督导在施工后执行；非 code 的当前报告生成不等于独立实评。 |

## 实际命令与退出码

`py -X utf8 -m codist.drawing check drawings/DRW-0055.candidate.md --root . --stage list` 与 `py -X utf8 -m codist.arch check arch/ARCH-0001.md` 在本会话均由 launcher 报 `No installed Python found!`，退出 **112**。实际改用同机已有 CPython 3.12.9，设置 `PYTHONPATH=src` 与 `PYTHONDONTWRITEBYTECODE=1` 后执行：

```powershell
$pythonExe = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'
& $pythonExe -X utf8 -m codist.drawing check drawings/DRW-0055.candidate.md --root . --stage list
& $pythonExe -X utf8 -m codist.arch check arch/ARCH-0001.md
& $pythonExe -X utf8 -m codist.arch headroom --root . --json
```

图纸命令的默认阶段是 `full`，成功会注册并写产物；本班只运行 `--stage list`。退出回显原文 `DRAWING_EXIT=2`，门禁首行如下：

```text
E_MILESTONE_NOT_READY /milestone: M10B 的前置里程碑 M10A 尚未收口
E_TRACE_OUT_OF_SCOPE /scope/req_refs/0: REQ-167 属于里程碑 M8，不在本图 milestone M10B 的划分里
E_TRACE_OUT_OF_SCOPE /scope/req_refs/1: REQ-145 属于里程碑 M7，不在本图 milestone M10B 的划分里
E_PLACEHOLDER_MISSING /: DRW-0055 rev1 既没有占位（DRW-0055.rev1.placeholder.json）也没有评审记录（DRW-0055.rev1.review.json）：注册前必须落一条
```

**督导下一步：**先按门禁收口 M10A；请操作员确认这两条跨里程碑 REQ 应如何以现有规则纳入 M10B，再按现行评审门准备 DRW-0055 rev1 的评审记录或合法占位，复跑只读检查。本班没有修改计划、删减追溯或伪造放行条件。

ARCH 退出回显 `ARCH_EXIT=2`。起草前后 `E_ARCH_RATCHET_GROWTH` 完全相同：`channel_adapter.py` 450→475、`supervisor_judge.py` 506→706、`worker.py` 457→464；另有原警告 `W_ARCH_BUDGET_UNCALIBRATED`，无新增红项。只起草，因此未运行施工验收 C-01 至 C-05。

## 行数预算与未动项

| 文件 | 实测与依据 |
|---|---|
| `src/codist/agents_config.py` | `Get-Content`、`ReadAllLines` 与 `arch headroom` 均为 **372**；工作表及已注册 ARCH rev56 固定锚无独立条目，以 `arch.line_limit=400` 为上限，余 **28** 行。 |
| `src/codist/review_channel.py` | 三种计数均为 **1402**；`arch/ratchet.json` 与 `arch/ratchet-baselines/ARCH-0001.rev56.json` 均钉 **1402**，ARCH §9 按固定锚约束增长，已批余量 **0**。`default_remaining=200` 不是已批额度，不使用。 |

本班只新增候选及本回执。未修改 `src/`、`tests/`、`prd/`、`arch/`、`reviews/`、计划或正式配置；未签名、注册、写账本或提交。`drawings/DRW-0054.md`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` 在最终验证前后的 SHA-256 一致。工作区原有改动未处理。
