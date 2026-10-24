# T06 第 8 轮审查裁决（R5 修轮）

> 督导裁决，2026-10-24 23:35 +08。审查方：codex（`dispatch/DRW-0002/review-round8-codex.md`，判**不能收**：2 条 p1 + 2 条 p2 + 1 条 p3）。
> 我逐条复现：**2 条 p1、2 条 p2 全部成立**。这轮不用认口径错——是我上一轮写得不够严（"最近祖先"留了歧义、tab 规则没写怎么取缩进）。

## 0. 我的复现

| # | 反例 | 实测 | 应然 |
|---|---|---|---|
| p1-1a | `records:` + **空格+tab 混合缩进**的记录键 | `set` | `unset`（含 tab 的行不参与） |
| p1-1b | `records:` + 两空格再 tab 再键名 | `set` | `unset` |
| p1-2 | `password=<VAR>-R7`、`{VAR}-R7`、`$VAR-R7`、`${VAR}-R7`、`%VAR%-R7` | 五条全 **0 命中** | 各报 1 |
| p2-3 | `with self.subTest(token=token):` 被当凭据（靠豁免表冻结整个测试文件） | 命中 | 不该冻结；改名即可 |
| p2-4 | `outer:` 下再套 `records:` 再记录键 | `set` | `unset`（canonical 是**根路径**，不是"最近祖先叫 records"） |
| p3-5 | 收据写"到期即拒" | 实现是 `expiry < today` | 有效至 2026-11-06（含当天），11-07 起拒 |

## 1. 本轮必修（F1–F4）

### F1（p1）canonical 记录键 = **根路径**，且缩进里的 tab 让该行出局

- **取缩进**：用整行减去 `lstrip()` 得到的**完整空白前缀**（不是 `lstrip(" ")`）；前缀里只要含 `\t`，**该行整行不参与**层级走查（既不当祖先、也不当键）。
- **canonical 判据**：命中键 `client-connection/browser-session` 时，它的祖先栈必须**恰好**是 `[("records", 0)]`——`records` 在缩进 0，且中间没有别的层。`outer: → records: → 键`、`records: → wrong/key: → 键` 都必须是 `unset`。
- 反例进测试：空格+tab 混合、两空格+tab、`outer` 套 `records`、正常两空格（必须仍 `set`）。

### F2（p1）占位符必须按**完整 token** 判

现在遇到 `<`、`{`、`$`、`%` 的闭合就提前返回，把 `-R7` 这类后缀丢了。改成：

1. 先取完整 token：从键后第一个非空白开始；若以 `{`、`<`、`${`、`%` 开头，先吃到配对的闭合符（`}`、`>`、`}`、`%`），**再继续吃**到终止符（空白、`&`、`,`、`)`、`]`、`}`、`;`、`#`、`` ` ``）；
2. 再对**整个 token** 判占位：完整匹配 `^<.+>$`、`^\{.+\}$`、`^\$\{[A-Za-z_][A-Za-z0-9_]*\}$`、`^\$[A-Za-z_][A-Za-z0-9_]*$`、`^%[A-Za-z_][A-Za-z0-9_]*%$` 才是占位；其余（含 `<VAR>-R7`、`{VAR}-R7`、`$VAR-R7`、`${VAR}-R7`、`%VAR%-R7`）都是凭据。
- 反例进测试：上述五个正例 + 五个纯占位负例（`<VAR>`、`{VAR}`、`$VAR`、`${VAR}`、`%VAR%`）。

### F3（p2）撤销 `tests/test_contract_checklist.py` 的冻结（督导授权一行改动）

- 授权改 `tests/test_contract_checklist.py` **仅一处**：`with self.subTest(token=token):` → `with self.subTest(ref=token):`（不动断言、不动期望值）。
- 从 `docs/PORTABILITY-EXEMPTIONS.json` **删掉** `tests/test_contract_checklist.py` 条目，重算冻结数（应回到 9 条、按实测计数），并核对 `--all` 仍 `清理 0 处`。
- **不放宽检测规则**。这一条是本轮唯一授权的跨任务文件改动；`scope_drift` 自审里会多一条 `tests/test_contract_checklist.py`（T04 的 OWNERS 路径），在收据里单独点名。

### F4（p3）收据措辞

`due` 语义写成"**有效至 2026-11-06（含当天），11-07 起拒绝（`expiry < today`）**"；§R5 与 §8 的相关措辞一起改准。

## 2. 授权文件

`src/codist/dsh_bridge.py`（仅 `credential_state` 与其私有辅助）、`src/codist/portability.py`、`tests/test_portability.py`、`tests/test_doctor.py`、`tests/test_contract_checklist.py`（**仅那一行**）、`docs/PORTABILITY-EXEMPTIONS.json`（删一条）、`dispatch/DRW-0002/T06/receipt.md`（追加 §R5）。
**禁止**：`drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务文件。

## 3. 复跑与收据

全量 `unittest discover`、C-01…C-06、`doctor`、`portability --all`、本轮 5+5 条反例、上一轮 13 条不许回退；`scope_drift` 自审按 R3 配方（基线 `39eb451`）重跑，把"授权但声明不到"的条目逐条点名。

§R5 结尾写 `R5 完成`；收据最后一行仍 `T06 回执结束。`
