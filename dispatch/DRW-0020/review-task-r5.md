# DRW-0020 rev1 自评审终审题（r5）

只读评审，不改文件、不跑测试套件。允许读文件、`py -m codist.drawing check drawings/DRW-0020.md --stage list --json`。

被评对象：`drawings/DRW-0020.md` rev1（`codist/drawing@7`，M7，pin PRD rev33 / ARCH rev19，
`drawing_hash=2e0dee70…`）。生成器 `dispatch/DRW-0020/run/build_drawing.py` 同内容。

## r4 的三条与本次改动

1. **[P1] AC-173/c4 仍是接口测试冒充整条 case** → `Receipt.test_c4` 回到**判定本身**：
   “提交请求不带收据（或收据与 requested 不符）→ `worker_receipt#require_receipt_for_submit` 拒绝；
   带合法收据 → 放行”。不再用“空字典被 schema 拒”当替身；`must_not` 改成“判定在
   `require_receipt_for_submit`，提交入口必须调它，绕过即违例”；`D-02` 与 `X-01` 同步。
   “提交入口有没有真的调它”仍在 §5.3 写明归 DRW-0021 的 Submit 类。
2. **[P1] T06/declarations.contracts 仍写“只复跑、不新增断言”** → 改成“本任务在契约文件里**新增 Docs 类
   与它的断言**（不改 T01–T05 的既有断言），并按类名复跑八个业务类”。
3. **[P2] §5.2 拆成五项后的交叉引用** → doctor 的两处引用改成“第 5 行”；T06 的 `C-09`、`X-02`、`D-02`
   一律改成“§5.2 的**五项**跨图改动 / cross-drawing.md 的**五行**”。

另外：`E_IMPACT_HOLD` 已由另一路在本轮中途解除（`arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`，
`level=none`），本图没有写 `arch/`。当前 `--stage list --json` 是 **9 条** block。

## 请回答（三件事）

1. r4 的三条是否真的修完？逐条对照文件实际内容。
2. 现在 9 条 block 是否全部来自 `reviews/`（PRD rev33 评审记录按 legacy 形状读 + 本图占位）？
   有没有一条其实是图纸内容问题？
3. 还有没有任何**能改在图纸里**的 P0/P1/P2？（P3 只说不动）

## 输出

`[P?] <位置> — <问题> — <改法>`，最后一行 `VERDICT: pass` 或 `VERDICT: changes-requested`。
只报还能改在图纸里的问题。
