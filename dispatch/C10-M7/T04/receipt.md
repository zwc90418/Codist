# C10-M7 · DRW-0020/T04 收据

REQ-148 / AC-173 的收据校验、序列化和提交前判定均已通过定向验收。

## r1 命令与退出码

使用 Python 3.12.14 和 `PYTHONPATH=src`。表中测试参数均传给 `python -m unittest`，完整命令及输出见对应日志。

| 步骤 | 测试参数 | 退出码 | 日志 |
|---|---|---:|---|
| C-01 施工前红探针 | `tests.worker_receipt.check_receipt.probe` | 1，`test_missing_fields_listed` 断言失败 | `run/01-red.out` |
| C-02 | `tests.test_worker_contract.Receipt` | 0，9 项 | `run/02-receipt.out` |
| AC-173/c1…c5，逐条运行 | `tests.test_worker_contract.Receipt.test_c1` 至 `test_c5` | 0、0、0、0、0 | `run/03-ac-173-c1.out` 至 `run/03-ac-173-c5.out` |
| 指定回归 | `tests.test_worker_contract` 的 `Types`、`PromptDocs`、`Stage`、`Events`、`Budget`，以及 `tests.test_dispatch_events`、`tests.test_skills_inventory`、`tests.test_m6_review` | 0，211 项 | `run/04-regression.out` |
| 红探针转绿和两条形状负例 | `tests.worker_receipt.check_receipt.probe`、`Receipt.test_receipt_unknown_key_rejected`、`Receipt.test_config_digest_not_string_rejected` | 0，3 项 | `run/05-shape-edges.out` |

## 合法收据

`tests/fixtures/worker/receipt/complete.json` 的完整评审态收据，以下为便于阅读的缩进展示。

```codist/worker-receipt@1
{
  "artifact": {
    "hash": "2df82084f623bd87e27766e1bf37cc94b35396de23bf6d7a3686aa70baaa94e6",
    "id": "fixture-arch",
    "kind": "arch",
    "rev": 1
  },
  "at": "2026-11-20T01:25:01.250+00:00",
  "budget": {
    "duration_s": 1.25,
    "ended_at": "2026-11-20T01:25:01.250+00:00",
    "started_at": "2026-11-20T01:25:00.000Z"
  },
  "by": "fixture-worker",
  "config": {
    "config_digest": "c4936af12f16a0aba8c1dad878ba55eea5cc65510c3f610e078ce68004f941ba",
    "group_id": "offline-primary",
    "prompt_sha256": "f13e1ab362793270a81e32ac6db86919622e322ca34079a019b5190add7e6140",
    "worker_md_sha256": "1f04e655cccc6da4b7d476848163714d698dae6b77ce52e70cedcf7cab734b6e"
  },
  "gates": [
    {
      "cmd": "python -m unittest tests.test_worker_contract.Receipt",
      "exit_code": 0,
      "output_sha256": "1e2f00608a512e8f9d59046cf58f7e2f6b262e10d02127daf2065a280f41948b"
    }
  ],
  "propose": [
    {
      "kind": "continue",
      "reason": "离线夹具"
    }
  ],
  "review": {
    "conclusion": "pass-with-notes",
    "counts": {
      "P0": 0,
      "P1": 0,
      "P2": 1,
      "P3": 0
    },
    "handoff": [
      "F-001"
    ],
    "report_sha256": "ff5b5ab849bc822eb6bc7de95244bac7f89fb3b33d782eebf30cb5c159f9a9e3"
  },
  "schema": "codist/worker-receipt@1",
  "stage": "arch",
  "worker_type": "arch"
}
```

## 字节证据

- `missing-fields.json` 返回 `E_FIELD_MISSING`，缺键按序为 `at`、`by`、`schema`。
- 第一次序列化使用原键顺序和 `PYTHONHASHSEED=1`，SHA-256 为 `bb983a872c108b7fcabe2af7095ccac63e81780d8796d11de962046795cf3309`。
- 第二次序列化递归反转对象键顺序，使用 `PYTHONHASHSEED=2`，SHA-256 为 `bb983a872c108b7fcabe2af7095ccac63e81780d8796d11de962046795cf3309`。
- 两个进程均退出 0，规范 UTF-8 输出均为 1075 字节且逐字节相等。原始输出见 `run/06-serialization.out`。
- r1 版 `src/codist/worker_receipt.py` 的 SHA-256 为 `87e02babd2bb897657f7ac12b580dfd0f13c986d043efbbd835564cca17acd0d`。

## r1 接口与边界

- `config.config_digest` 使用 `canonical.content_hash`，输入是 `group_id`、`prompt_sha256`、`worker_md_sha256` 组成的对象。类型 md 缺失用 `null`。校验同时核对该摘要与 `dispatch.requested.payload.config_digest`。
- `serialize` 从 `dispatch.started.at` 和 `dispatch.ended.at` 复制原文，收据顶层 `at` 取 `dispatch.ended.at`，`budget.duration_s` 取两事件间的秒数。c5 使用临时账本生成真实封套，并断言等价但不同字节的时间被拒。
- `require_receipt_for_submit(submission, requested)` 通过时正常返回，拒绝时抛 `ReceiptError`。调用方提供已验证的 `requested` 封套，在 `submission` 传入 `receipt` 以及同一派发的 `started`、`ended` 封套。代码 `pending` 另须调用方从提交历史确认 `first_submission=True`。
- 未证明项是 DRW-0021 提交入口的实际调用、首提上下文的来源、通道生产者生成同口径摘要，以及 `accepted` 前补齐代码评审。T04 的离线测试直接验证判定接口。
- 本轮验证范围为上表定向命令。无全量、`arch check`、Git 写入或注册操作。

## r2 两条 P1

- 提交判定先按 `dispatch_id` 绑定事件，再核对 `started.payload` 的提示词哈希和已记录的 `group_id`。类型 md 哈希优先取 `started.payload.worker_md_sha256`，该键缺省时取 `requested.payload.worker_md`。合法一致放行，配置摘要相同但事件字段不同返回 `E_RECEIPT_CONFIG_MISMATCH`，并列出不符的收据字段。当前事件 schema 的 `group_id` 为可选字段，缺省时仍按其余可核对字段判定。
- `not_applicable` 仅在 `stage=discussion` 的需求讨论收据中有效。`test_c4` 同时修改收据和 `requested` 的阶段，验证 `prd`、`build`、`reviewing` 均以 `E_FIELD_OUT_OF_RANGE` 拒绝。

| 验证 | 退出码 | 日志 |
|---|---:|---|
| 修复前反例 | 1，7 条断言失败 | `run/07-r2-red.out` |
| `Receipt` 全类 | 0，11 项 | `run/07-r2-receipt.out` |
| AC-173/c1…c5 逐条 | 0、0、0、0、0 | `run/07-r2-ac-173-c1.out` 至 `run/07-r2-ac-173-c5.out` |
| 指定回归 | 0，211 项 | `run/07-r2-regression.out` |

## DRW-0021/T01 r2 摘要接缝

- `check_receipt(receipt, requested=None, started=None)` 始终以 `group_id`、`prompt_sha256`、`worker_md_sha256` 重算收据摘要。`started.payload` 有 `group_id` 时，以该事件的实际配置字段为准。类型 md 哈希键缺省时，沿用 `requested.payload.worker_md.sha256` 回退。
- 没有 `started` 或 `started` 未记录 `group_id` 时，继续核对 `requested.payload.config_digest`。提交校验把 `started` 传给 `check_receipt`，由其调用 `_check_started_config`，再校验派发 ID 与事件时间。
- `Receipt.test_requested_plan_digest_yields_to_actual_group` 验证配置集摘要与实际组摘要不同仍可提交，照抄配置集摘要或换成另一组重新计算摘要均被拒。`Receipt.test_c2` 保留无 `started` 的摘要不一致负例。字段闭集、序列化、`at` 和 `not_applicable` 边界用既有断言覆盖。

| 检查 | 结果 | 证据 |
|---|---|---|
| `Receipt` 全类 | 退出 0，12 项 | [收据](run/drw-0021-r2-config-seam-receipt.out) |
| AC-173/c1–c5 | 逐条退出 0 | [c1](run/drw-0021-r2-config-seam-ac-173-c1.out) · [c2](run/drw-0021-r2-config-seam-ac-173-c2.out) · [c3](run/drw-0021-r2-config-seam-ac-173-c3.out) · [c4](run/drw-0021-r2-config-seam-ac-173-c4.out) · [c5](run/drw-0021-r2-config-seam-ac-173-c5.out) |
| 指定回归 | 退出 0，227 项 | [回归](../../DRW-0021/T01/run/drw-0021-r2-config-seam-regression.out) |

STATUS: done
