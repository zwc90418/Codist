# T06 第 6 轮审查裁决（R3 修轮）

> 督导裁决，2026-10-24 22:35 +08。审查方：codex（`dispatch/DRW-0002/review-round6-codex.md`，判**不能收**：3 条实现 p1 + 1 条口径 p1）。
> 我逐条复现了 4 条 p1 与 2 条 p2（脚本在仓库外），**全部成立**。**第 4 条 p1 是我的口径错，不是 worker 的创意**，先认账。

## 0. 我的复现

| # | 反例 | 实测 |
|---|---|---|
| p1-1 | 凭据文件有记录键、但没写 `kind` | `credential_state → unset`；`doctor` 退 2，`E_DOCTOR_MISSING: credentials: record key absent`（合同：只看记录键在不在 → 应 `set`） |
| p1-2 | `--paths-from` 里放一个非法 UTF-8 文件 | `清理 0 处，冻结 0 处`，**退 0**（应退 3） |
| p1-3 | `GET /?token=FAKE1`、`x = "password=FAKE2"`、`url?api_key=FAKE3` | 三条全不报；只有行首 `password=FAKE4` 报（我的口径没有"只能行首"） |
| p1-4 | `https://example.com`、`http://127.0.0.1:55087` | 都报 `E_PORT_PATH`（`s:/`、`p:/`） |
| p2-5 | `password=set`、`secret: unset` | 都报 `E_PORT_SECRET`（占位符不是凭据） |
| p2-7 | `HANDOFF_TWO_MACHINES.md` 的 clone 从 HTTPS 改 SSH；`HANDOFF.md` 把"当时某解释器可用"改成"本机用启动器解析" | 已知：为绕开误报改写了协议与历史事实 |

**口径认错**：任务书 §5 写的盘符形状 `[A-Za-z]:[\\/]` 是我钉窄了 —— 它必然命中任何 `scheme://`。T06 忠实执行了口径，但它导致的"改文档迁就规则"不可接受。R3 按下面的新口径改。

## 1. 本轮必修（F1–F8）

### F1（p1）`credential_state` 只看记录键在不在

- 记录键存在（无论有没有 `kind`、值能否解析）→ `set`；文件缺失/不可读 → `unset`。
- **不要**改 `_record_keys`（那是 `_read_secret` 的语义）；在 `credential_state` 里按"键路径存在"判。
- 反例进测试：有键无 `kind` → `set`；有键但值畸形 → `set`；空文件 / 只有别的记录 → `unset`。

### F2（p1）扫描读不了就是输入错误，不是"干净"

`portability` 里任何 `OSError` / `UnicodeError` 都不许吞：抛 `InputError`（静态消息，点名文件，**不回显异常文本与文件内容**）→ 退 3。若确实需要跳过二进制文件，必须在合同里写明跳过规则，本轮不做。

### F3（p1）行内明文凭据要扫到

- 判据：键名边界出现在**行内任意位置**（不锚行首），后跟 `:` 或 `=`，值非空（允许引号、`?`/`&` 查询参数、`,`/`)` 结尾）。
- 覆盖：`GET /?token=…`、`x = "password=…"`、`url?api_key=…`、`secret: …`、`Authorization: Bearer …`、私钥块。
- 排除：值恰好是 `set` / `unset` / 空 / 占位符 `<...>`；YAML 的结构字段（如 `secret:` 后面没有值、只作字段名并跟注释）。
- 输出只给位置与静态说明，**永不回显值**。

### F4（p1）盘符口径收紧 + 文档恢复 + 豁免表重算

- 盘符正则改为带左边界：`(?<![A-Za-z0-9_])[A-Za-z]:[\\/]`（UNC、`/mnt/`、`/home/`、`/Users/` 规则不变）。
- **恢复被误报逼改的文档**：
  - `docs/DSH-BRIDGE.md`：`POST /api/session/list` 恢复成带 scheme 的 URL；`127.0.0.1:55087` 恢复为 `http://…`；YAML 示例恢复 `secret:` 字段（值写占位说明）；
  - `docs/HANDOFF_TWO_MACHINES.md`：clone 恢复 HTTPS（SSH 只能作为旁注，不能替换默认）；
  - `docs/HANDOFF.md`：恢复原文关于解释器的事实，不要新增"启动器解析"这种未证实的说法；
  - `docs/HANDOFF-SUPERVISOR.md` 里被删除 scheme 的 URL 示例同样恢复。
- **豁免表重算**：收紧后重新跑 `--all`，只保留仍然命中的条目；因 URL 误报产生的豁免（如 `src/codist/dsh_bridge.py`）必须删掉；`冻结 m 处` 数字按实算更新，`C-04` 仍要 0。

### F5（p2）`doctor` 的 `credentials` 细节要能区分三种原因

`record key absent` / `unreadable` / `unparsable` 三种静态说明（不打印路径与值）；公共状态仍是 `set`/`unset`。`E_DOCTOR_MISSING` 只在**缺依赖**时报，凭据 unset 是否算缺项按现有行为（unset → 2）保持，但 message 要写清原因。

### F6（p2）`--root` 的越界与链接

`--paths-from` 的每个条目解析到 `--root` 后，用真实路径（跟符号链接/junction）确认仍在 root 内；越界 → 退 3。条目本身是绝对路径或含 `..` → 退 3（现有行为保留）。

### F7（p2）文档只参参数化机器位置，不动事实

按 F4 的四条恢复；其余 8 份文档的改动只允许"机器位置 → 仓库相对/占位"，不许改协议、版本、事实性陈述。改完在收据里列"恢复了哪几处、为什么原来那处是误报导致的"。

### F8（p3）测试补齐

每个新判据一条：F1 三态、F2 两类读失败、F3 四种行内写法 + 四种不该报（`set`/`unset`/空/`<placeholder>`/YAML 结构字段）、F4 URL 不报 + `F:\` 仍报、F6 越界退 3。夹具里继续只用假值。

## 2. 授权（仅 R3）

- `src/codist/doctor.py`、`src/codist/portability.py`、`src/codist/dsh_bridge.py`（只动 `credential_state`）、`tests/test_doctor.py`、`tests/test_portability.py`、`docs/PORTABILITY-EXEMPTIONS.json`。
- `writes` 的 8 份 docs：**允许**按 F4/F7 恢复（这是本任务 `writes` 内的回改，不算新越界）；`AGENTS.md` 第 10 行不动。
- 不许：`drawings/**`、`prd/**`、`ledger/**`、码表、`CHECK_MODULES`、别的任务的文件。

## 3. 复跑（写进收据 §R3）

```powershell
{python} -m unittest tests.test_doctor
{python} -m unittest tests.test_portability
{python} -m unittest discover -s tests -t .        # 期望 0 FAIL / 0 skip
{python} -m codist.portability check --all         # 0，并报新的冻结数
{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky   # 2
{python} -m codist.doctor                          # 0，credentials: set
```

外加**我的 6 条反例**（写成测试，不只手跑）：p1-1 无 `kind`、p1-2 坏 UTF-8、p1-3 三种行内、p1-4 两个 URL、p2-5 两个占位符。

## 4. 记账

- 收据追加 §R3：F1–F8 逐条 → 改法 → 测试名 → 修前/修后；**恢复的文档清单**与原因；豁免表增删明细（删了哪条、为什么）。
- 我这边入册：口径错误（盘符正则）记一条 G-36，写进 inventory，避免下次再钉同样的窄口径。
- 提交信息带 `T06-R3`。
