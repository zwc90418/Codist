# C10-M7 · DRW-0020/T06 独立复审

T06 做集成：七入口逐条、八业务类同轮、Docs 类、`docs/WORKER.md`、`cross-drawing.md`。请只读审查。

## 要读

- `drawings/DRW-0020.md` §3 T06、§4、§5.2
- `docs/WORKER.md`
- `dispatch/DRW-0020/T06/cross-drawing.md`
- `tests/test_worker_contract.py` 的 `Docs`
- `dispatch/C10-M7/T06/receipt.md`、run

## 重点

1. C-01..C-07 是否逐入口、C-08 是否显式列八个类（不带 DRW-0021 类）、C-09 是否只跑 Docs。
2. `docs/WORKER.md` 七节是否对应七类契约、每节有可复跑命令、内容不是只复述 PRD。
3. `cross-drawing.md` 五行是否覆盖 §5.2 五项、每行有属主/施工任务/验收命令/退出码/前后 sha；第 5 行 doctor 接线。
4. `Docs` 是否只查结构/命令在场，没有冒充教学评审；既有断言未改。
5. 未授权文件/改注册图纸账本/Git。

边界：只读、不跑套件、不改文件；`arch check` 红由 rev25 处理。结论 `dispatch/C10-M7/T06/codex-review.md`，最后 `REVIEW: pass|block`。
