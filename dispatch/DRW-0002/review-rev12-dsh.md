**能派**：10 条相对 rev11 全部有机器落点，rev12 已按 seq 58 注册（`db28693b…`）；新洞只剩 1 条 p2（新码未进码表）+ 3 条 p3 收据口径，不阻断派工。

机械基线：hash/confirmation/frozen json 一致；`drawing check`、`plan --check`、`milestones check` 均 0；`milestones propose --prd` 仍 2（AC-29 已登记给 rev24）；M1 32/32 REQ、40/41 AC；工作树干净。

10 条核对：p1 账本事实（五条断言）、`--require-checks` 不看注册表、T08 单调重建、doctor 全离线、T03 22、D-01 八步、T05 C-08/X-08、T07 X-04 负例、删 T08 X-06、T10 X-01→C-12，均成立。

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p2 | [DRW-0002.md:1226](drawings/DRW-0002.md:1226)、[:1232](drawings/DRW-0002.md:1232) | 新错误码 `E_REGISTRY_MISMATCH` 未进 T01 D-04 的新码预登记清单，`src/codist/drawing_codes.py` 全仓也没有此码；但 D-05/X-09 第③条要求它，T01 C-07 `test_drawing_codes_have_fix` 会红（或输出时 KeyError）。 | D-04 `:1226` 清单无 `E_REGISTRY`；D-05 `:1232`；X-09 `:1288`；grep 无此码 | 把 `E_REGISTRY_MISMATCH` 加进 D-04、`docs/DRAWING-CODES.md` 与码表，带 fix 与归属。 |
| 2 | p3 | [DRW-0002.md:3271](drawings/DRW-0002.md:3271)、[:3265](drawings/DRW-0002.md:3265) | T08 X-02 的 `run` 仍是 C-02（`sources baseline --write`，合法重建），但 assert 写“删锚点/降级后重建被拒且旧字节保留”；该负例实际在 C-01 `test_anchor_baseline`，X-01 已覆盖。 | X-02 `:3271`；C-02 `:3303`；X-01 `:3265`；C-01 `:3303` 上方 | X-02 改 run C-01，或拆成 C-02 正例 + C-01 负例两条 X。 |
| 3 | p3 | [DRW-0002.md:1381](drawings/DRW-0002.md:1381) vs [:1232](drawings/DRW-0002.md:1232) | T01 C-10 的 action 仍写“四条断言”，D-05/X-09/DEC-14 是五条（第⑤条是 `--require-checks` 缺一项→2）；命令本身是 `test_check_registry`，五条都在测试里，只是正文计数残留。 | C-10 action `:1381`；D-05 `:1232`；X-09 `:1288` | 四条→五条。 |
| 4 | p3 | [DRW-0002.md:1075](drawings/DRW-0002.md:1075)、[:1089](drawings/DRW-0002.md:1089) | W-14 的 negative 已改成 `tests.test_doctor` 且 `expect_exit: 0`，不是“反向”；真正的 CLI 负例在 W-15 的 `doctor --credentials … --json`（2）。当前 W-14 只是正例复跑。 | W-14 negative `:1075`；W-15 negative `:1089`；negative_case `:1070` | 把 W-14 的 negative 改成带缺记录夹具的 `doctor --credentials …`（2），或在 W-14 注明负例由 W-15 承担。 |

**能进入派工**：10 条已落，先补 #1 的 `E_REGISTRY_MISMATCH` 码表登记即可；#2–#4 是 p3 收据口径，施工中改。

全程只读，未改仓库任何文件。
