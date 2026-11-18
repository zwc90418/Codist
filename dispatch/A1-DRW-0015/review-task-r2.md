# DRW-0015 rev3 独立评审（r2：回应 r1 的 F2/P1 与 F1/P2）

你上一轮（`dispatch/A1-DRW-0015/codex-r1.md`）对 rev3 给出 fail：P1=1（F2）、P2=1（F1）。
本轮只针对这两条做了图纸修正，对象仍是 `drawings/DRW-0015.md` 的 rev3 / @7 候选。
仍只读审查，不跑测试套件，不改文件。

## 本轮修正（请逐条核对）

- **F1（r1 P2：X-03 仍把不一致分支绑到 C-03）**：
  `T01/X-03` 改为 `kind: "manual"`，**不再绑定 `run`**；断言里写清
  `tests.test_next_stage` 只证明四类事实的一致分支，不一致分支的实现归
  T01/D-01、验证归 T01/D-02 的 `tests/test_next.py`，由评审检查点核。
  `C-03` 的 `do`/`expect` 也明确「不一致分支归 T01/D-02」，不再暗示 C-03 已证明它。
- **F2（r1 P1：X-05 绑 C-05/D-07，要求改本轮不许改的
  `tests/test_impact_affected_lower_bound.py`）**：
  - 候选侧仍是**机器收据**：`T07/X-02` 要求候选文档
    `no_drawing_mapping=true` + 「无图纸可映射」，由 `T07/C-03` 执行
    `tests/test_impact_prd_no_mapping`（本轮唯一允许加强的测试）断言；
  - 记录侧的「缺声明即退 2」需要改 `impact_prd`/`impact` 才能让真实消费者拒收，
    这在本轮写权（`src/**` 一律不许动）之外。因此 `T07/X-05` 改为
    `kind: "manual"`，**不绑定 C-05**，明确写「候选侧机器收据由 X-02/C-03 证明；
    记录侧拒收是 T07 下一施工轮的评审检查点，由 D-07 承接」；
  - `D-07` 的形状不再要求本轮修改 `tests/test_impact_affected_lower_bound.py`，
    而是写清「记录侧缺声明拒收属 T07 下一施工轮（需改 impact_prd/impact，
    本轮写权外，见 X-05），不在本文件里伪造」；
  - `must_not` 与 `done_when.fail` 仍保留「缺声明不得放行」的失败条件。
  - 说明：`tests/test_impact_prd_no_mapping.py` 只能加强候选侧（flag/文案/exact diff/
    注册索引来源），无法让未修改的 `impact_prd.floor_findings` 在空下限时拒收——
    该函数在 `floor` 为空时直接返回 `[]`，这是 r1 也承认的「消费者拒收仍未落地」。
    本轮按派工单硬规矩（只许改那一个测试文件、`src/**` 不许动）把它降为 manual
    检查点，并保留 T07 的施工义务；如果评审认为这仍必须是机器断言，请明确写
    P1 并说明应改哪个 `src` 文件，由督导裁决是否扩大写权。

## 事实（已更新）

- 图纸：`drawings/DRW-0015.md`，`revision 3`，`schema codist/drawing@7`；
  md sha256 `c96d8b730ea24f58b6493a091415e6811725fa70df387cac46b7189a21cf70ec`，
  93700 字节；`drawing_hash`（去 confirmation）
  `58b5ecee0c45a4cc8109e52520fa7b304b3f1da815afdf90982ae20404cf2e34`。
- 8 任务 / 38 步 / 45 交付物 / 15 wiring / 7 入口；PRD-0001 rev33 / ARCH-0001 rev19。
- 干跑：`dispatch/DRW-0015/dry-run.md` 的 `## rev3 干跑` 已按新 hash 重跑 38/38
  （注册副本里 `--stage full` + `plan --write` 后全绿），逐条证据在
  `dispatch/A1-DRW-0015/run/dryrun/`；`G-1..G-5` 的处置已按上述修正更新。
- F3 的测试文件未再改动（仍是 r1 已核过的两版 PRD 夹具 + 绝对 head 路径 +
  exact diff + 注册索引来源断言）。

## 输出要求

- 逐条给 finding（id/severity/path/message/summary）；重点回答：
  1. F1 的 run 绑定歧义是否已消除；
  2. F2 在「不改 src、只许改一个测试文件」的硬约束下，候选侧机器收据 + 记录侧
     manual 检查点 + D-07 承接，是否足以把 r1 的 P1 降为 note/pass-with-notes；
  3. 若仍认为 F2 必须是机器断言，请指出具体应改的 `src` 文件与函数。
- `conclusion`：`pass` / `pass-with-notes` / `fail`，并给 P0/P1/P2/P3 计数。
