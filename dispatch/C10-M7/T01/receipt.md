# DRW-0020 / T01 施工收据

T01 的 C-01 按预期退出 1，C-02、C-03 和 AC-165 / AC-172 的 8 条用例全部退出 0。整体验收卡在既有 doctor 回归合同，恢复方式见 `blocked.md`。既有回归测试未执行，冲突由源码断言和缺失的配置文件定位。

## 四类映射全文

| worker_type | 类型 | artifact_kind | 写权 |
|---|---|---|---|
| `requirements` | 需求 | `reqdiscuss` / `prd` | `append_discussion`（追加讨论文档）/ `write_draft`（PRD 草稿） |
| `arch` | 架构设计 | `arch` | `write_draft`（ARCH 草稿） |
| `management` | 工程管理 | `milestones` / `drawing` | `write_draft`（MILESTONES 草稿 / 图纸草稿，每次一个制品） |
| `code` | 代码 | `code` | `write_active_current_code`（已激活图纸的 current 任务范围内的代码） |

`prepare_dispatch` 先调用 `write_authority`。未知类型返回 `E_WORKER_TYPE_UNKNOWN`，已知类型与制品不匹配返回 `E_WORKER_KIND_MISMATCH`。通过后加载类型 md，按「硬约束 > 项目规则 > 类型 md > skill 教学」整段内联。stage 由调用方提供。

## doctor 漂移

`doctor.check_skills` 调用 `worker_config.skill_drift`，比较常量表、`worker/*.md` 文件名及 `skills/codist-prd/SKILL.md` 上的 worker 类型描述。`doctor --skills` 通过现有路径输出 `E_DOCTOR_MISSING`，三方齐全一致的夹具无该项。

| 夹具变化 | finding 点名位置 |
|---|---|
| 映射表增加 `review` | `worker_config.type_map`，列出配置目录和 skill 缺 `review` |
| 配置目录缺 `arch.md` | `worker/`，点名 `arch` |
| skill 描述删除代码类型 | `skills/codist-prd/SKILL.md`，点名 `code` |

## 事件和字节证据

| 层 | 形状 |
|---|---|
| 变更前和变更后的必填字段 | `dispatch_id, kind, target, runner, timeout_s, prompt, fingerprint` |
| 变更后新增的可选字段 | `worker_type: str, artifact_kind: str, stage: str, worker_md: {sha256: 64hex} / null, config_digest: str` |

`worker/code.md` 的字节 SHA-256 为 `13aeb869f68679cbe40793a4129989fd5912d42438cb719e91f6ed832f800a69`。有 md 时，原始字节对应的 SHA-256 放入 `dispatch.requested.payload.worker_md.sha256`，无 md 记录 `worker_md: null`。`PromptDocs` 以临时账本验证新旧事件的严格读取、CRLF 原文和哈希绑定，以及编辑类型 md 后原派发记录与提示词保持原样。运行时收据消费该事件字段的接线由 T04 交付。

| 文件 | 改前 SHA-256 | 改后 SHA-256 |
|---|---|---|
| `src/codist/ledger_shapes.py` | `c1b484b365c17cc6f5a447677fcc68e8f68329ebef4c49c236eb407bfcdb74d8` | `defa63f5353a85dec02471c2f061ea11452842a696ce7d3b9449a6b533fb9e6f` |
| `src/codist/doctor.py` | `95a2a9da16ab322d1db8d8e08fd3a25c6fb93bff0ac8f650616df54f965f3137` | `2369b8263b16cb2c5750cc4521970d88814f91a95d9f7aac53a9e0470398719a` |

## 命令与退出码

使用 Python 3.12.9，设置 `PYTHONPATH=src`。C-02、C-03 初跑和加严哈希形状后的复验均通过，输出文件保留最终复验。

| 检查 | 命令 | 退出码 | 输出（相对本目录） |
|---|---|---|---|
| C-01 | `python -m unittest tests.worker_config.type_map.probe` | 1（预期红） | `run/01-red.out` |
| C-02 / AC-165 | `python -m unittest tests.test_worker_contract.Types` | 0 | `run/02-types.out` |
| C-03 / AC-172 | `python -m unittest tests.test_worker_contract.PromptDocs` | 0 | `run/03-promptdocs.out` |
| AC-165/c1 | `python -m unittest tests.test_worker_contract.Types.test_c1` | 0 | `run/04-ac-cases.out` |
| AC-165/c2 | `python -m unittest tests.test_worker_contract.Types.test_c2` | 0 | `run/04-ac-cases.out` |
| AC-165/c3 | `python -m unittest tests.test_worker_contract.Types.test_c3` | 0 | `run/04-ac-cases.out` |
| AC-165/c4 | `python -m unittest tests.test_worker_contract.Types.test_c4` | 0 | `run/04-ac-cases.out` |
| AC-172/c1 | `python -m unittest tests.test_worker_contract.PromptDocs.test_c1` | 0 | `run/04-ac-cases.out` |
| AC-172/c2 | `python -m unittest tests.test_worker_contract.PromptDocs.test_c2` | 0 | `run/04-ac-cases.out` |
| AC-172/c3 | `python -m unittest tests.test_worker_contract.PromptDocs.test_c3` | 0 | `run/04-ac-cases.out` |
| AC-172/c4 | `python -m unittest tests.test_worker_contract.PromptDocs.test_c4` | 0 | `run/04-ac-cases.out` |

## 未收口

- 新字段的离线集成调用现有 `dispatch.parse_spec`、`dispatch.requested_payload` 和真实临时账本。生产派发入口的三轴接线由 T02 交付，生命周期由 T03 交付，收据回指由 T04 交付。
- 旧 doctor 回归所需的仓库配置和旧夹具超出 T01 写权，详见 `blocked.md`。全量验证由督导执行。

r1 状态为 blocked。

## r2 兼容修复

`skill_drift` 在缺少 `worker/` 目录或 PRD skill 文件时返回 `[]`。PRD skill 存在但不可读、UTF-8 解码失败或描述格式不符时仍报漂移。两者齐备时仍比较映射表、类型 md 文件名与 skill 描述。

真实仓库现有四类类型说明，旧 skills 夹具和测试断言保持原样。旧 doctor 阻塞已解除，r1 的 `blocked.md` 保留历史记录。

| 文件 | r2 SHA-256 |
|---|---|
| `src/codist/worker_config.py` | `c4f25f7a370ff67f672649217ec08644734f624b621bedec40b9c98536fbfdf2` |
| `worker/requirements.md` | `37f4072d2f94b30fcc2a0392c5f0e3f87a82be9004cc2a0c83f0c77dfe09b9ec` |
| `worker/arch.md` | `9086575dc31739878483e0aa6253d21aed2bc8dd1c1620edbe37edd867dc8b6f` |
| `worker/management.md` | `4b861f8e5d6a76e589aec323a656d518b8a3f6c4ba5da3899dbd74fafd962c06` |

Python 3.12.9，`PYTHONPATH=src`。

| 检查 | 命令 | 退出码 | 输出 |
|---|---|---|---|
| T01 合同 | `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs` | 0（12 条通过） | `run/06-r2-contract.out` |
| 旧 doctor/skills 回归 | `python -m unittest tests.test_skills_inventory tests.test_m6_review` | 0（129 条通过，含 r1 的 8 条失败） | `run/07-r2-existing-doctor.out` |
| 同一探针在实现工作区 | `python -m unittest tests.worker_config.type_map.probe` | 0 | `run/08-r2-red.out` |
| AC-165 / AC-172 | 八次单独调用 `python -m unittest`，覆盖 `Types.test_c1` 至 `Types.test_c4` 和 `PromptDocs.test_c1` 至 `PromptDocs.test_c4` | 逐条 0 | `run/09-r2-ac-cases.out` |
| 漂移边界 | `python -`，直接调用 `skill_drift` 验证真实仓库、缺省路径和 fail-closed 行为 | 0 | `run/10-r2-skill-drift.out` |
| C-01 未实现基线 | `python -m unittest tests.worker_config.type_map.probe`（隔离目录） | 1（预期红） | `run/11-r2-red-baseline.out` |

按 r1 合同，C-01 的退出 1 判据应用于模块尚未实现的基线。隔离基线保留原探针，因缺少 `codist.worker_config` 触发原断言。当前工作区退出 0，表明 `type_map("unregistered")` 已按合同返回 `E_WORKER_TYPE_UNKNOWN`。探针源码与 `type_map` 判据均未修改。

## r3 评审修复

- PRD skill 声明 worker 类型或存在 `worker/` 时，doctor 检查两侧配置。缺任一侧均返回 `E_DOCTOR_MISSING` 并指向对应路径。完整施工根与未声明 worker 类型的旧 skills 夹具均通过。
- `dispatch.request` 将可选字段写入 `dispatch.requested` 并计入 `fingerprint`。测试从账本读回三轴，逐个改变三轴和 `worker_md` 验证指纹变化，同时验证 `fields=None` 的旧键集。
- AC-172/c2 在第二次派发后从第一条事件指向的提示词文件读回内联尾部，确认原始字节与第一次保存的样本一致。实测的两次 SHA-256 分别匹配事件的 `worker_md.sha256`，且两者不同。

| 派发 | 提示词内联尾部实测 SHA-256 |
|---|---|
| `D-first` | `895eb888fddd9222468ffc4d201129739abb8a0ee5441e7f79de2632a39531ee` |
| `D-second` | `254842177acd148cd1f43b48d8c82add13616c3bd7fe2fe0bdfd54a143e0dc1c` |

验证使用 Python 3.12.9 和 `PYTHONPATH=src`。

| 检查 | 结果 | 输出 |
|---|---|---|
| `Types` 与 `PromptDocs` | 14 条通过，退出 0 | `run/12-r3-contract.out` |
| `tests.test_skills_inventory` 与 `tests.test_m6_review` | 129 条通过，退出 0 | `run/13-r3-existing-doctor.out` |
| AC-165 / AC-172 八条用例单独运行 | 逐条退出 0 | `run/14-r3-ac-cases.out` |
| 同一探针在实现工作区 | 退出 0 | `run/15-r3-red-implemented.out` |
| 同一探针在未实现的隔离基线 | 按预期因模块缺失退出 1 | `run/16-r3-red-baseline.out` |
| 真实仓库漂移检查与 c2 实测哈希 | 0 条 `E_DOCTOR_MISSING`，退出 0 | `run/17-r3-snapshots.out` |

## r4 评审修复（P1-2）

`dispatch.request` 通过 `requested_payload` 在调用 `ledger.append` 前校验 `fields`。仅接受 `worker_type`、`artifact_kind`、`stage`、`worker_md`、`config_digest`。其他键返回 `DispatchError`（`invalid_input`）。省略 `fields` 或传 `None` 时，沿用原有键序和指纹输入。

回归用例先向临时账本写入一条有效请求，再经生产 `dispatch.request` 逐一提交十种不允许的键，包括 `fields={"dispatch_id": "other"}`。每次均断言错误分类为 `invalid_input`、`current.jsonl` 与拒绝前逐字节相同。账本校验后仍仅有原始一条事件。

| 命令（Python 3.12.9，`PYTHONPATH=src`） | 退出码 | 结果 |
|---|---|---|
| `python -m unittest tests.test_worker_contract.PromptDocs.test_request_rejects_disallowed_fields_without_appending`（修复前） | 1 | `dispatch_id` 等覆盖未抛出 `DispatchError` |
| `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs` | 0 | 15 条通过，含账本未追加、可选字段正例和 `fields=None` 旧形状 |
| `python -m unittest tests.test_skills_inventory tests.test_m6_review` | 0 | 129 条通过 |

STATUS: done
