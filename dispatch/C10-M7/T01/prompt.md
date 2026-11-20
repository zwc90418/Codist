# C10-M7 · DRW-0020/T01：worker 类型闭集、映射表与类型 md 加载

## 0. 定位

M7 第一轮施工。只做 `DRW-0020` 的 **T01**：

- REQ-140 / AC-165：四类 worker 闭集，类型 → `{artifact_kind, 写权}` 唯一映射；未知类型/类型与制品不匹配拒绝；doctor 报“映射表 / `worker/` 配置目录 / skill 描述”三者漂移。
- REQ-147 / AC-172：`worker/<type>.md` 可选；有则整段内联进提示词，`sha256` 记入 `dispatch.requested` 并由收据回指；改一行不追溯；与门禁矛盾时不生效；无 md 记 `none`，派发照常。

合同在 `drawings/DRW-0020.md` 的 §3 T01、§4、§5.2 第 1/5 行；PRD 在 `prd/PRD-0001.md` 的 REQ-140/147、AC-165/172。**先读这三处**，不要只看本 prompt。

## 1. 允许改的文件（只许这些）

| 文件 | 内容 |
|---|---|
| `src/codist/worker_config.py` | 新建：`type_map` 四类闭集 → `{artifact_kind, 写权}`；`write_authority`；`load_type_md`；`skill_drift` |
| `tests/test_worker_contract.py` | **只追加** `Types` 与 `PromptDocs` 两个类；不得改现有 `ReviewEntry` |
| `tests/worker_config/type_map/probe.py` | 新建：C-01 红探针（未知类型必须被拒） |
| `tests/fixtures/worker/config/` | 新建：四类合法夹具 + 三种漂移反例（映射表多一类 / 配置目录缺一片 / skill 描述少一条） |
| `worker/code.md` | 新建：代码 worker 类型 md 样本（写权边界、三件事、不自裁/不选通道/不改报告） |
| `src/codist/ledger_shapes.py` | 只给 `dispatch.requested` 增加**可选**键：`worker_type` / `artifact_kind` / `stage` / `worker_md` / `config_digest`；不动必填面与信封 |
| `src/codist/doctor.py` | 只加一条 `worker_config#skill_drift` 接线，输出走 `E_DOCTOR_MISSING`；不改其他检查 |
| `dispatch/C10-M7/T01/` | `prompt.md`（本文件）、`receipt.md`、`run/*.out`、`blocked.md`（如需） |

**禁止**：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`milestones/`、`docs/`、其他测试；写 Git；注册任何东西；跑全量 `unittest discover`。

## 2. 必做顺序

1. 跑 C-01 红探针并留证：
   `python -m unittest tests.worker_config.type_map.probe`，预期 exit 1（模块/符号尚未实现），把输出存 `run/01-red.out`。
2. 实现 `worker_config` 与夹具、类型 md；把 `dispatch.requested` 可选键加上；接 doctor 漂移。
3. 跑 C-02：
   `python -m unittest tests.test_worker_contract.Types`，exit 0；存 `run/02-types.out`。
4. 跑 C-03：
   `python -m unittest tests.test_worker_contract.PromptDocs`，exit 0；存 `run/03-promptdocs.out`。
5. 逐条跑 8 个 AC case（AC-165/c1..c4、AC-172/c1..c4），每条 exit 0；存 `run/04-ac-cases.out`。
6. 只跑这些；**不要跑全量套件**，全量由督导在注册/提交前跑。

## 3. 实现口径（以图为准）

- 四类闭集必须写死在常量表里，**不要**做成开放枚举/插件；扩类只能改 PRD。
- 映射表至少表达：`需求` / `架构设计` / `工程管理` / `代码`，以及各自可写的 `artifact_kind` 与写权；类型与制品不匹配在入口拒。
- `load_type_md("code")` 读仓库根 `worker/code.md`：存在则返回全文 + 字节 sha256；不存在返回 `None`（记录为 `none`，不报错）。哈希只由字节决定，不读时钟。
- `skill_drift` 比较三者：`worker_config.type_map`、`worker/` 下有哪些类型 md、`skills/` 里的 worker 类型描述；缺任一或数量/类型不一致 → 漂移清单；doctor 必须能看到（不要只在私有函数里判）。
- `dispatch.requested` 的 `worker_md` 形状为 `{sha256: <64hex>}` 或 `null`；`config_digest` 为字符串；`stage` 为字符串；只加可选键，旧事件仍能严格解析。
- 类型 md 与门禁矛盾时，门禁优先：md 只做提示词补充，不得改变拒绝判据（C-03 会验证）。
- 测试必须是真入口：`Types` 走 `worker_config` + `doctor` 的真实检查表；`PromptDocs` 走 `dispatch.requested` 的真实 payload / 内联文本，不要只测 mock。

## 4. 收据

写 `dispatch/C10-M7/T01/receipt.md`：

- 结论先行（T01 是否完成、哪条 AC 由哪条命令证明）；
- 四类映射表全文；
- 三类漂移的判定路径与点名位置；
- `worker/code.md` 的 sha256，`dispatch.requested` 前后形状；
- `ledger_shapes.py`、`doctor.py` 改动前后的 sha256；
- 每条命令 + 退出码 + 输出文件；
- 未完成/未证明项（如有）如实写，不粉饰。

## 5. 边界与失败

- 不写 Git；不注册；不跑全量；不碰 `dispatch/DRW-0019/**`。
- 遇到无法在允许文件内解决的问题：写 `dispatch/C10-M7/T01/blocked.md`，说明具体文件/规则/最小修法，然后停；不要扩大改动。
- 完成后在 `codex-worker.md`/最终回复末尾写 `STATUS: done`（或 `STATUS: blocked`）。
