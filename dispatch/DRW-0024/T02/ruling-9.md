# 裁定九：code 轴的 delta 机制与预筛收据的生产接缝（2026-11-24T01:40+08:00）

你第 7 轮（第 8 次停）的两条都成立，且第一条是我在裁定七里一刀切造成的：我写"`review_model.py` 不许改"，
而 AC-18/c4 的 delta 轴**就在** `review_model.py:500`（code 轴被硬编码成 baseline、`revisions=[]`）。
现在放开到"等量替换"，并把 c3 的生产接缝补上（我已落脚本，不是让你等）。

## 1. 授权：`review_model.py` **等量替换**（净行数 ≤ 0，仍受 617 行上限）

`axes(root, type, artifact)` 对 `type == "code"` 的 `mode` 判据改成：

- 调用方**注入了** `prior_report`（一个对象，至少含 `report_sha256` 与 `round`）→ `mode = "delta"`，
  并把 `prior_report_sha256`、`round` 放进返回值；
- 没注入 → `mode = "baseline"`，**不许**从目录 glob、账本或时间戳去猜有没有上一版；
- 注入的 `prior_report` 形状不合法（缺 `report_sha256`/`round`、不是 64 位小写 hex）→
  `E_FIELD_OUT_OF_RANGE`，**不许降级成 baseline**（这与 `review_model.py:74` 的既有原则同一条）。

换掉那 6 行（`kind, artifact_id, revision = "code", ...; revisions = []`）即可，别重写整个函数；
`review_model.py` 净增必须为 0，`py -X utf8 dispatch/M8/tools/src_slack.py` 里它的余量不得变小。

## 2. 两个权威输入（你问的"前报与轮次"）

- **前报**：调用方显式给 —— `review run --prior-review <path>`（你新增这个参数，可缺省）。
  `review run` 读该文件、算 sha256、把 `{report_sha256, round}` 注入 `axes`。**不**扫 `reviews/` 目录。
- **轮次**：账本里该任务 `review.requested` 的条数 + 1（由 `review run` 从事件派生后注入），
  **不读墙钟、不自造默认值**、不把它写进账本。
- **delta_diff 的哈希**：取**束里的 diff 哈希**（`code_bundle.CodeBundle.diff_hash`，T01 已算好），
  不要在 `review_model` 里重算 diff。

## 3. c3 的生产接缝：我已经落了（`dispatch/M8/tools/build_code_bundle.py`）

派工侧产束器，它跑本地硬门禁并把退出码写进 `code_facts`：

```
py -X utf8 dispatch/M8/tools/build_code_bundle.py --drawing DRW-0024 --task T02 \
    --changed <paths> --diff <task.diff> --tests-cmd "<回归命令>"
```

产出 `dispatch/DRW-0024/T02/code-bundle.json`，其中 `code_facts` 形如
`{"diff_path": “…”, "arch_check": {"exit": 0}, "tests": {"exit": 0, "cmd": "…”}`。

**权威口径**（写进你的实现注释与回执）：

- `review run` **只读**束并校验两个键；**不跑**门禁、**不补**默认值；
- 缺键 / 类型不对 → `E_FIELD_MISSING`，退出非 0，`execute` 0 次；
- 任一 `exit != 0` → 预筛红：退出非 0，`execute` 0 次，不写 `review.requested`；
- 你的 c3 用**临时根里的夹具束**（自己写 `code-bundle.json`）验两条：红（exit≠0）与缺键。

## 4. 额度（不变）

`review.py` ≤ +14、`review_channel.py` ≤ +18、`review_lenses.py` ≤ 400、`review_model.py` 净 ≤ 0；
`channel_adapter.py`、`code_bundle.py` 仍**不许改**（产束接缝在派工侧脚本里，已就位）。

放不下就 propose 并给精确缺口；自评审前先跑 `arch check`，必须 exit 0 且不新增 `E_ARCH_RATCHET*`。
