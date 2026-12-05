# DRW-0015 rev1/rev2 注册的严格门豁免（REQ-64 / AC-83）

- **授权**：`operator@2026-11-07:choose-A`（操作员原话「我选A」：保持图纸先行，用一次留痕豁免把图先注册掉）。
- **对象**：`drawings/DRW-0015.md` rev1（`drawing_hash = 481f9de2…`，`drawing.validated` **seq187**）与 rev2
  （`drawing_hash = 3a2117ba349e10a8de46c9fb2ced27e3424ad421646b2c9028c8efac37b1b975`，`drawing.validated` **seq188**；
  rev2 只加 7 条 `handover[]`，任务/AC/范围不变）。账本当时 188。
- **实际使用的命令**：`{python} -m codist.drawing check --stage full --no-strict drawings/DRW-0015.md`。
- **被跳过的判定**：REQ-64 严格门对 `E_AC_UNREACHABLE` 的 block 化。
  strict 复跑同一份图（`--stage list`，默认 strict）**只有这一条**：

  ```text
  E_AC_UNREACHABLE /acceptance/48/verify/cmd: AC-49 的 `-m codist.next` 解析不到 src/codist/next.py
  ```

  其余门（占位、pin、模块/层、AC 绑定、干跑、确认签名）全部按默认判定通过，没有被豁免。
- **为什么是豁免而不是改图**：这张图就是 `codist.next` 的施工合同。写 stub 消红灯会让 AC-49 假绿；
  改 AC 会绕开 REQ-64/AC-83 的正式修订路径。AC-69 的收紧（「目标暂不存在 → 只 warning」）本来就是
  M5 要落的事，本豁免是它的**先行形态**，不是绕过它。
- **收口条件（本豁免到期）**：
  1. 施工轮 T01 交付 `src/codist/next.py` 后，`drawing check --stage list drawings/DRW-0015.md`
     （默认 strict）必须退 0；
  2. 按 M5 的 AC-69 收紧（PRD 下一版）把分级规则正式落成；此后**任何**新图不得再用 `--no-strict`。
- **痕迹**：账本 seq187 记录的是「用豁免注册」这一事实本身；本文件与 `dispatch/M5/dispatch.md` 同步记。
