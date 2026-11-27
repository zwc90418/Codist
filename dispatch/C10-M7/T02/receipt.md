# DRW-0020/T02 收据

REQ-141 / AC-166 的指定验收均通过。直接 CLI 以 operator 身份发起派发时返回 `E_CAPABILITY`，并追加 `capability.denied`。旧规格在可信督导入口仍能写旧形状的事件对。旧 CLI 测试与新权限规则的冲突、独立评审启动失败均记在 `blocked.md`。

## 命令与退出码

本轮使用 Python 3.12.9，设置 `PYTHONPATH=src`。日志中的 `python` 指实际执行的 3.12 解释器。

| 顺序 | 命令 | 退出码 | 日志 |
|---|---|---:|---|
| 1 | `python -m unittest tests.worker_runtime.check_axes.probe` | 1（预期红） | `run/01-red.out` |
| 2 | `python -m unittest tests.test_worker_contract.Stage` | 0（9 条） | `run/02-stage.out` |
| 3 | `python -m unittest tests.test_worker_contract.Stage.test_c1` | 0 | `run/03-ac-cases.out` |
| 4 | `python -m unittest tests.test_worker_contract.Stage.test_c2` | 0 | 同上 |
| 5 | `python -m unittest tests.test_worker_contract.Stage.test_c3` | 0 | 同上 |
| 6 | `python -m unittest tests.test_worker_contract.Stage.test_c4` | 0 | 同上 |
| 7 | `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_skills_inventory tests.test_m6_review` | 0（144 条） | `run/04-regression.out` |
| 补充 | `python -m unittest tests.worker_runtime.check_axes.probe` | 0 | `run/05-targeted-followup.out` |
| 补充 | `python -m unittest tests.test_dispatch_events.DispatchCliTest` | 1（3 条旧 CLI 成功契约失败） | `run/05-targeted-followup.out` |
| 补充 | `python -`（用临时根实取 next、started 计数和拒绝事件） | 0 | `run/06-event-evidence.out` |
| 评审 | `codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C . -o dispatch/C10-M7/T02/run/07-review.md -` | 1 | `run/07-review-console.out` |
| 评审重试 | 同一命令在 `exec` 后加 `--ephemeral` | 1 | 同上 |

## 四种 Stage 输入

| 来源 | 测试输入 | 判定 |
|---|---|---|
| `codist.next --json` | 工具返回 `prd`。分别送入声明 `prd` 和 `arch` 的规格 | 一致时三轴原样落 `dispatch.requested`。不一致时 `BLOCK_ROUTE_MISMATCH` |
| 可信调用方显式传参 | `once(expected_stage="discussion")`，规格也声明 `discussion` | 通过，runner 收到已校验的 stage |
| 缺输入 | 三轴规格缺 stage、stage 为空，或有声明但调用方未提供工具阶段 | `E_DISPATCH_NO_STAGE` |
| worker 自行声明 | 经 `fields` 改写规格里的 stage，或加 `worker_stage` | 两种都拒绝，账本无追加 |

实测数据来自临时账本。测试用 CLI 子进程和真正的 `Ledger.verified_events()` 读取拒绝证据。

| 阻断 | `dispatch.started` 前→后 | runner |
|---|---:|---|
| 声明与 next 不符 | 0→0 | 0 次 |
| 缺 stage | 0→0 | 0 次 |
| 两制品 | 0→0 | 0 次 |
| operator 从 CLI 发起 | 0→0 | 探针文件未创建 |

operator 证据取自 `run/06-event-evidence.out`。CLI 退出 2。该临时账本仅一条事件。

```json
{"type":"capability.denied","actor":{"id":"codist.ledger","role":"validator"},"object":{"id":"D-stage-operator","kind":"dispatch"},"payload":{"actor_id":"codist.flow","actor_role":"operator","attempted_type":"dispatch.requested","reason":"role not allowed"}}
```

## 文件摘要与未证明项

- `src/codist/dispatch.py` 修改前 SHA-256 `6fa885c64bb60616c2ef64fd0369b596ef3085490695e4e865406ff74f06c5fe`。
- `src/codist/dispatch.py` 修改后 SHA-256 `47bb81b58dd8be9078cab6108909c3f66ab71051d97b5d9486348237cb49bbe7`。
- T02 证明了 runner 前拒绝与 started 计数。预算计量与三事件生命周期由 T03 验证。
- 显式 stage 参数在可信 Python 调用入口验证。现有公开 CLI 缺可信督导身份通道，成功派发证据来自可信 API。
- 独立评审未出结论。触发命令受沙箱拒绝，见 `blocked.md`。

STATUS: blocked

## r2 · 旧 CLI 验收冲突

绝对与相对 `--root` 均断言 operator 派发退出 2，且 stderr 首行以 `E_CAPABILITY` 开头。临时账本只有一条 `capability.denied`，其中 `payload.actor_role=operator`、`payload.attempted_type=dispatch.requested`，审计事件由 validator 写入。认证失败改由可信 `dispatch.once(spec=...)` 验证，断言返回码 1、`outcome=error` 及事件中的 `tier=4`、`BLOCK_AUTH_REQUIRED`。原有 API 成对写入与幂等用例通过。

Python 3.12.9，`PYTHONPATH=src`。逐项日志记录实际命令和退出码。

| 验证 | 结果 | 日志 |
|---|---|---|
| `tests.test_dispatch_events` | 35 条通过，退出 0 | `run/08-r2-dispatch-events.out` |
| `Stage`、`Types`、`PromptDocs`、`tests.test_skills_inventory`、`tests.test_m6_review` | 153 条通过，退出 0 | `run/08-r2-regression.out` |
| AC-166 的 `c1`–`c4`、3 条图纸形状负例、1 条 operator 权限审计 | 8 条分别运行，退出码均为 0 | `run/08-r2-ac-166.out` |

旧 CLI 验收冲突已关闭。原轮独立评审状态见上文。

STATUS: done

## r3 · T01 写权与 operator 审计顺序

- P1：真实 `dispatch.once` 复用 `check_axes`，由 T01 的 `write_authority` 判定 worker 对制品的写权。可信督导提交 `requirements` + `drawing` 且 stage 相符时，返回 `E_WORKER_KIND_MISMATCH`，runner 调用 0 次，账本为空，`dispatch.started` 为 0。
- P2：入口取得有效 `dispatch_id` 后先校验发起角色。真实 CLI 提交两制品夹具时退出 2，返回 `E_CAPABILITY`，账本只写一条 `capability.denied`。可信督导提交同一文件时返回 `E_DISPATCH_MULTI_ARTIFACT`，runner 调用 0 次，账本没有新增事件。原有 operator 审计及可信 API 用例通过。

Python 3.12.9，`PYTHONPATH=src`。

| 验证 | 结果 | 日志 |
|---|---|---|
| 两条新入口用例修复前 | 均复现，退出 1 | `run/09-r3-red.out` |
| `Stage` + `tests.test_dispatch_events` | 46 条通过，退出 0 | `run/09-r3-stage-dispatch.out` |
| AC-166 的 `c1`–`c4`、3 条图纸形状负例、1 条 operator 审计 | 8 条逐条退出 0 | `run/09-r3-ac-166.out` |
| `Types`、`PromptDocs`、`tests.test_skills_inventory`、`tests.test_m6_review` | 144 条通过，退出 0 | `run/09-r3-regression.out` |

独立只读复审启动时，沙箱拒绝初始化 app-server（Windows 错误 5）。复审未产出结论，见 `run/09-r3-review-console.out`。

STATUS: done
