# 复审（第 3 轮）：DRW-0003 是否可签

只读仓库 `F:\codist`。对象：`drawings/DRW-0003.md`（`codist/drawing@2`，revision 1，已按第 2 轮评审的 8 条修改。
**注意：本稿已经签名并注册**，所以这次复审的作用是“签后复核”，发现 P0 就要以 rev2 修）。

必读：
1. `drawings/DRW-0003.md`（正文 + 机器块；第 2 轮的处理表在“第 2 轮（codex）的八条”一节）
2. `dispatch/DRW-0003/dry-run.md`（14 条缺口与处置）
3. `src/codist/ownership.py`（`_latest_blocks` 现在按注册表哈希钉版；`handover_map` 读注册产物）
4. `drawings/DRW-0002.md` rev18 的 T12（夹具改指 M6），以及 `tests/fixtures/relations/milestone-not-ready.md`
5. `docs/plan.milestones.json`（M2 的 21 条 REQ）

判定口径：只报**会让这张图签不了**的问题（P0，签后复核就叫“必须 rev2 修”的问题）。最多 5 条，每条给
位置、为什么、最小修法；没有就说“可签”。不要列改进建议。

特别核对：
1. `check` 的退出码是否只表达判据（全绿 0 / 有缺口 2 / 用法错 3），`confirm` 是否先跑同一判据、重复写是否幂等。
2. 冻结门是否只用既有码 `E_MILESTONE_NOT_READY`，消息是否写清“已收口（冻结）”。
3. 本图 scope 是否只有 `REQ-56` / `AC-72`，有没有偷偷留 REQ-73/74/75 的图级收口。
4. `handover` 的生效是否只读注册产物（同版改写不改写权）。
5. `docs/closure/M1.json` 是否用 `writes`；`tests/test_contract_closure_e2e.py` 是否不再匹配模块前缀。
6. M1 的 C-05 依赖的夹具是否已经不会随 M1 收口反转。
