# DRW-0020 rev1 自评审终审题（r6：只剩一条外部 finding）

只读评审，不改文件、不跑测试套件。允许读文件与 `py -m codist.drawing check drawings/DRW-0020.md --stage list --json`。

被评对象：`drawings/DRW-0020.md` rev1（`codist/drawing@7`，M7，pin PRD rev33 / ARCH rev19，
`drawing_hash=89312655…`）。生成器 `dispatch/DRW-0020/run/build_drawing.py` 同内容。

## r5 的两条 P2 与本次改动

1. **§5.3 / T04-D-01 / authority_of 没同步新接口** → §5.3 的接口表改成
   `worker_receipt#require_receipt_for_submit(submission, requested)`（无收据/不符 → 拒、合法 → 放行，
   `check_receipt` 是它的前置形状校验）；T04/D-01 的 shape 加上这个符号；`authority_of` 加
   `worker_receipt#require_receipt_for_submit`；并补 **W-15**（EP-05 → 该符号，negative 是
   `Receipt.test_c4`，拒绝码 `E_FIELD_MISSING`）消掉 `E_ORPHAN_AUTHORITY`。
2. **W-11 的 negative.cmd 与 D-02 方法名不一致** → 统一为 `test_config_digest_not_string_rejected`。

P3（已顺手改）：第二个 `### 5.3` 重编号为 `### 5.4`；正文与机器块里“四处跨图改动”统一成“五处”。

## 现状

`check --stage list --json` 现在只剩 **1 条**：`E_PLACEHOLDER_MISSING`（`/`）——`reviews/DRW-0020.rev1.placeholder.json`
或评审记录不存在，而 `reviews/**` 是本 worker 的禁区（派工硬规矩第 1 条）。

## 请回答（两件事）

1. r5 的两条 P2 是否真的修完？还有没有**能改在图纸里**的 P0/P1/P2？
2. `E_PLACEHOLDER_MISSING` 是不是唯一剩下的 block？有没有别的问题被它掩盖（例如某条 finding 因为
   短路没报出来）？

## 输出

`[P?] <位置> — <问题> — <改法>`，最后一行 `VERDICT: pass` 或 `VERDICT: changes-requested`。
