# backlog P 施工规格：评审通道支持非 code 类型

> 来源：`docs/M10-BACKLOG.md` 的 **P 条**（2026-12-01 实测）。这是 PRD rev52 / 后续任何 PRD·ARCH 升版注册的前置条件。
> 本文件是**派工时的需求规格**，不是图纸；落图纸时按此写 C-01..C-0n 与 X 断言。

## 现状（实测，2026-12-01T00:47）

```
py -X utf8 -m codist.review run --type prd --artifact prd/PRD-0001.md --report reviews/PRD-0001.rev52.review.json
→ E_FIELD_MISSING /channel/probe: 读不到 reviewers.json：FileNotFoundError: ... 'reviewers.json'
```

两处根因：

1. `src/codist/review_channel.py:373`：`legacy = type_value != "code" or legacy_config_present(root)`。非 code 类型**无条件**走旧文件 `reviewers.json`；D-CH7 只给 `code` 接了 `agents.json` 的回退。
2. `.codist/agents.json` 的 `review` 是**平铺数组**（被当作 code 组），`_agents_probe_data` 却用 `review.get(type_value)` 取组——即使放开第 1 条，`prd`/`arch`/`drawing`/`milestones` 也拿不到组。

## 要做的（最小、不新增能力语义）

- `src/codist/agents_config.py`：`review` 段**同时**接受两种形状——平铺数组（等价于 `{"code": [...]}`，向后兼容）与按类型分组的对象（键闭集 = `review_schema.TYPES`）。解析结果统一成 `Mapping[str, tuple[Group,...]]`。
- `src/codist/review_channel.py`：`probe` 的 `legacy` 判据改为**只有旧文件真实存在才走旧路径**（`legacy_config_present(root)`），否则对**任意类型**走 `_agents_probe_data`；缺失该类型的组时给可执行 fix（点名 `review.<type>` 该写在哪）。
- `reuse`（配置复用声明）保持**只对 code 生效**，不得扩展到非 code：非 code 类型没有 reuse 语义，扩过去会伪造"复用同一份配置"的证明。
- 不改：探针串行/回退、`review.failed` 退避、报告只读与哈希绑定、`codist/review run` 的命令行、`reviewers.json` 只读兼容（有该文件的项目行为不变）。

## 验收（离线可判）

- C-01 无 `reviewers.json`、`agents.json.review` 为平铺数组 → `type=code` 的 probe 与今天完全一致（复用现有 D-CH7 用例）。
- C-02 无 `reviewers.json`、`agents.json.review = {"code": [...], "prd": [...]}` → `type=prd` 的 probe 选到 `prd` 组，报 `config_sha256`/`probe_sha256`/`actual_group`，且 `type=code` 仍选 code 组（互不串组）。
- C-03 有 `reviewers.json` 的项目：任意类型仍走旧文件，行为不变（两态对照，防回归）。
- C-04 `type=prd` 但 `agents.json.review` 里没有 `prd` 组 → 拒绝码 + fix 文案点名 `review.prd`，不静默落到 code 组。
- C-05 `reuse` 仍只对 `code` 生效：`type=prd` 不受 `review-reuse.json` 缺失/漂移影响（负例）。

## 集成证明（施工后由督导执行，不写进离线用例）

1. 在 `.codist/agents.json` 的 `review` 里补 `prd` 组（codex / `gpt-6.2-astra` / high / read-only，priority 1）。
2. `py -X utf8 -m codist.review run --type prd --artifact prd/PRD-0001.md --report reviews/PRD-0001.rev52.review.json` 真跑一次，拿到 `codist/review@2` 报告。
3. `py -X utf8 -m codist.prd check prd/PRD-0001.md --stage full` → exit 0；`py -X utf8 -m codist.prd register prd/PRD-0001.md` 注册 rev52。

## 边界

- **不许**手工创建 `reviewers.json`（OPS-LOG 明令）；**不许**在 `prd register` 上开口子；**不许**降低报告只读/哈希绑定判据。
- 若 `agents.json` 的 `review` 形状解析改动会让既有 code 用例变红，按"形状兼容优先"处理：平铺数组必须先按 `{"code": 数组}` 解释，再加按类型分组。
