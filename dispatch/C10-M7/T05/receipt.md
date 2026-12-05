# C10-M7 · DRW-0020/T05 r2 收据

REQ-149 / REQ-151 的生产请求边界、拒绝留痕、doctor 权限表比对和自评审边界通过定向验收。

## 命令与退出码

使用 Python 3.12.9，设置 `PYTHONPATH=src`。表内测试目标均用 `python -m unittest -v` 运行。r2 最终命令、输出和退出码逐条保存在 `run/r2-verified-*.out`。

| 步骤 | 测试目标或命令 | 退出码 |
|---|---|---|
| C-02 | `tests.test_worker_contract.Authority` | 0，9 项 |
| C-03 | `tests.test_worker_contract.SelfReview` | 0，5 项 |
| AC-174/c1 | `tests.test_worker_contract.Authority.test_c1` | 0 |
| AC-174/c2 | `tests.test_worker_contract.Authority.test_c2` | 0 |
| AC-174/c3 | `tests.test_worker_contract.Authority.test_c3` | 0 |
| AC-174/c4 | `tests.test_worker_contract.Authority.test_c4` | 0 |
| AC-174/c5 | `tests.test_worker_contract.Authority.test_c5` | 0 |
| AC-176/c1 | `tests.test_worker_contract.SelfReview.test_c1` | 0 |
| AC-176/c2 | `tests.test_worker_contract.SelfReview.test_c2` | 0 |
| AC-176/c3 | `tests.test_worker_contract.SelfReview.test_c3` | 0 |
| AC-176/c4 | `tests.test_worker_contract.SelfReview.test_c4` | 0 |
| 指定回归 | `tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Events tests.test_worker_contract.Budget tests.test_worker_contract.Receipt tests.test_dispatch_events tests.test_skills_inventory tests.test_m6_review` | 0，222 项 |
| Skills 检查 | `python -m codist.doctor --skills --root .` | 0，无 worker 类型漂移 |

首轮 `run/r2-ac-174-c2.out` 记录了错误码注册表不匹配。修正后，账本能力拒绝抛 `CapabilityError`，非 current 请求抛携带 `E_FIELD_OUT_OF_RANGE` 的 `WorkerRequestError`。

## 四类权限表

`proposal.raised`、`note.recorded`、`finding.disputed` 经 `append_worker_event` 写账本。本地操作经 `authorize_worker_request` 使用同一权限判定和拒绝审计。`review.trigger` 申请按配置发起自评审。`review.report.verify` 读取收据并校验哈希。

| Worker 类型 | 允许事件与请求全文 |
|---|---|
| 需求 `requirements` | `coverage.candidate.write`、`finding.disputed`、`note.recorded`、`prd.draft.write`、`proposal.raised`、`reqdiscuss.append`、`review.report.verify`、`review.trigger` |
| 架构 `arch` | `arch.draft.write`、`finding.disputed`、`note.recorded`、`proposal.raised`、`review.report.verify`、`review.trigger` |
| 工程管理 `management` | `drawing.draft.write`、`finding.disputed`、`milestones.draft.write`、`note.recorded`、`proposal.raised`、`review.report.verify`、`review.trigger` |
| 代码 `code` | `code.write`、`finding.disputed`、`note.recorded`、`proposal.raised`、`review.report.verify`、`review.trigger` |

草稿写入须由调用方确认注册状态为 `False`。代码写入须匹配调用方从已激活图纸提供的 `current_task`。需求 worker 可提交锚点候选判定，最终判定由督导或人类负责。`Authority.test_c4` 通过 `doctor.check_skills` 核对生产权限表的类型、类型映射和项目声明。移除 `code` 后，doctor 在 `worker_runtime.worker_events` 报 `E_DOCTOR_MISSING`。

## 拒绝留痕

`run/r2-ledger-doctor-readback.json` 保存临时账本 `verified_events()` 的完整回读结果。生产边界以 validator 身份追加拒绝，`payload.actor_id` 和 `payload.actor_role` 保存实际请求者身份。回读包含三条拒绝和一条获准的 `note.recorded`。下面是第一条拒绝的关键字段。

```json
{
  "type": "capability.denied",
  "actor": {"id": "codist.worker_runtime", "role": "validator"},
  "object": {"id": "PRD-fixture", "kind": "prd"},
  "payload": {
    "actor_id": "offline-req-23",
    "actor_role": "worker",
    "attempted_type": "prd.registered",
    "reason": "event is not allowed for this actor type"
  }
}
```

## SHA-256 证据

| 对象 | 改前 | 改后 |
|---|---|---|
| `src/codist/worker_runtime.py` r1 → r2 | `f14d67b4ed762fd4a85f2595cda2ff769c7593ec462b224eaf6b1586989b1386` | `d69121e0657fb3a488b102d959b518138b6b7035f0a2511591501dec90efbfe9` |
| 另行篡改的离线报告 | `236f68230602f55fac5143c8b7f2f3aa36fa148a821c1e7d7d1c33ae3473cb2a` | `2b57b1b0077aa06e4ba9ae9b757063023a1a1e2b1a9a1b125a4bb23c1a18cc1c` |
| ARCH 制品仅重签 `confirmation` | `46962e79b2ac7e6da41506b413cde7a914744b849323a54a43ae868aabbe8c8a` | `46962e79b2ac7e6da41506b413cde7a914744b849323a54a43ae868aabbe8c8a` |

报告写入请求被拒后仍保留原哈希。另行篡改报告的夹具前后均为 18 字节，测试恢复原 `mtime` 后，T04 收据的 `review.report_sha256` 仍检出字节变化。ARCH 重签后原报告可继续使用。正文改动后内容哈希变为 `19743b548a869b8f9a2e23b01b0f6dd9aaef5a013e7e1038facb45b2f0460ad4`，判为 `E_REVIEW_RECORD_STALE`。

## 调用方验收

DRW-0021 的 `Submit` 验收覆盖真实提交入口接线和锚点候选字段确认。运行时调用方负责认证角色、解析注册状态与激活图纸的 current 任务，并提供来自配置的评审组、模型和 rubric，以及可信收据和制品内容哈希。

STATUS: done
