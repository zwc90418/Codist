# DRW-0048/T04 · run2：把「生效行限」的取数面改成 arch 棘轮基线（督导裁定）

你上一轮（run1）在 C-03 处按越界规则停下，写 `blocked.md`，**判断正确、留痕正确**：`.codist/agents.json` 的 `arch` 段会被 `agents_config._layer` 的 section 闭集拒（`E_FIELD_OUT_OF_RANGE: project: unrecognized configuration section`），而 `ledger_view.build_tier` 会重解析配置，所以任何「配置里带 `arch.line_limit`」的夹具都过不了真实派工入口。

## 督导裁定（不必再请示，照此实现）

**「生效 arch.line_limit」的权威来源 = arch 棘轮基线**，不是 `.codist/agents.json`：

- 读 `<root>/arch/ratchet.json`（工作基线，就是 `arch_ratchet.WORKING_BASELINE`），按**相对路径**（`src/codist/xxx.py`）取该文件的允许行数：
  - 有行 → `allowance = max(row["lines"], row.get("approval", {}).get("lines", 0))`；
  - 无行 → `allowance = arch_ratchet.LINE_LIMIT`（400）。
- `source` 写 `"ratchet"` / `"default"`，进 `preflight()` 返回的 `line_limit` 字段与每项 detail。
- **判失败的条件收窄为「实测 > allowance」**（不再把所有超 400 的文件一律判死）：detail 必须写「文件、实测行数、allowance、剩余余量（负数即超限）、取数来源（棘轮行还是硬限）」。
- 不读账本、不校验棘轮 marker、不写任何文件：只做「读 JSON + 比较」。
- **不许**改 `.codist/agents.json`、`agents_config.py`、`ledger_view.py`、`arch/ratchet.json`（实仓那个）、`arch/` 下任何东西。

理由（写进 draft.md 一句即可）：`.codist/agents.json` 的 `arch` 段是 REQ-184 的配置面，尚未注册；而「某文件允许多少行」的既有权威本来就是棘轮基线（一个事实一个权威），REQ-192 要求的是**消费生效值**，不是新建配置面。

## 要改的地方（仍只动那三个路径）

1. `src/codist/doctor.py`：把上一轮读配置的实现换成上面的棘轮取数；`write-set-margin` 的判据/文案按裁定改；`preflight()` 其余七项与返回结构不动。
2. `src/codist/worker.py`：仍用 `preflight` 返回的 `line_limit` 作为唯一来源（不要第二处 400）；其余上一轮已通过的部分（预检先于选组/探通道、子进程 TEMP/TMP 注入与恢复、`--dispatch-target` 与 `--target` 互斥）**保持**。
3. `tests/test_m10_preflight.py`：把 C-03 夹具改成「夹具根的 `arch/ratchet.json` 给该文件 500 行」：
   - 400 情形（夹具无该文件行 → 回落硬限 400）：450 行文件 → 预检拒 `E_FIELD_OUT_OF_RANGE`，detail 含实测/allowance/负余量；
   - 500 情形（夹具 `arch/ratchet.json` 有该文件行 `{"lines": 500, "owner": "supervisor"}`）：450 行文件 → 预检放行，`line_limit.source == "ratchet"`；
   - 两种情形都走**真实派工入口**（上一轮那套夹具 + fake 通道），并保留 TEMP/TMP 断言（子进程在仓外、父进程恢复）；
   - 既有 `ProtectedScan` 两条、C-01/C-02/C-05 不要改判据（它们已绿）。

## 已经知道的实仓状态（别去「修」它）

- 实仓现在跑 `doctor --preflight worker --json` 仍会是红：`doctor.py`、`worker.py` 超过 rev52 基线允许行数，且 `run/supervisor/wake_packet.json` 可能被督导重启又写出来。这是**已知存量**：督导会在 T04 收口后统一升 ARCH 基线（rev53）并归档唤醒包。**不要**改基线、不要放宽判据、不要把失败降级成警告；在 `draft.md` 的「实仓预检」一行如实写它红在哪两项即可。

## 硬规矩（与 run1 相同）

1. 只写 `src/codist/doctor.py`、`src/codist/worker.py`、`tests/test_m10_preflight.py`（外加你自己的 `draft.md` 与 `run/`）；不 Git、不碰图纸/账本/PRD/ARCH/评审/实仓配置。
2. 不伪造证据；没跑的测试不许写成已跑。
3. 本轮是**收尾轮**：全部证据跑完后写 `dispatch/DRW-0048/T04/draft.md`（首行 `STATUS: draft`），**不要**写 `report.md`（评审由督导另派 astra）。
4. 不建宿主 Goal；写完 draft 立即 idle。
5. 不跑全量套件。

## 证据命令（全部要跑，退出码与输出文件写进 draft.md）

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item -v
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel -v
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit -v
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_doctor_preflight_rejects_invalid_temp -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m codist.doctor --preflight worker --json
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py src/codist/worker.py tests/test_m10_preflight.py
```

（`<py>` 用你 run1 里可用的那个解释器，并在 draft.md 注明是哪一个；`py -X utf8` 返回 112 时按 run1 的办法换直接解释器。）

## draft.md 要有的段落

```
STATUS: draft
## 改动
## 生效行限来源（含 source 取值与棘轮行样例）
## 证据（表格：Case / 命令 / 退出码 / 输出文件）
## 实仓预检现状（红在哪两项、为什么属存量）
## 写集（git status 原始输出 + 没碰什么）
## 与 T03 的对接（--dispatch-target 最小字段集）
## 还没做（run3 待督导按 astra 评审另派）
```
