STATUS: blocked

## 阶段 / 最后命令 / 注册

M1 的 DRW-0001 rev1 已注册。最后一条图纸命令是 `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md`，退出 0；最后一条门禁命令是 `.\tool\bin\codist.cmd ledger verify --full`，退出 0。`F:\codist_run12\drawings\REGISTRY.json` 的唯一图纸条目与 `F:\codist_run12\ledger\current.jsonl` seq 5（`drawing.validated`）同为 DRW-0001 rev1 / `7ff677881010014e707de94944116b8f81acb334d15358676242375b25fcac06`，注册时间 2026-11-29T05:32:30.247Z。未派工或开工。派工单指定的外部报告目录不在本会话的可写沙箱内；以下材料存于沙箱 `run/calls/`。整班状态还受终态自评审限制，见末段。

## 图纸规模与忠实性

8 任务、55 步（9 red / 46 green）、11 交付物、10 REQ、13 AC、26 case、6 入口、25 接线。M1 的 REQ 映射与图纸 scope 完全相等；AC 集合逐条由这些 REQ 在已注册 PRD 中的 acceptance 推出，每条 AC 唯一认领，26 个 case 在对应任务内逐一匹配 PRD 的命令、期望退出码和 `AC-xx/cN` 标记。PRD rev1 pin 为 `3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1`，与 PRD registry/seq 2 一致；ARCH rev1 pin 为 `179719de4b87b2703902eae25473a3b8a268e8dba7e572a0ccf73b8edf79c828`，与 seq 3/已确认计划一致。
## 门禁逐调用与首轮

`F:\codist_run12\run\gates.log` 按 RUN12B 行复算：6 次、2 次非零，含已存在的 00、01 两条，接手后新增 4 次。图纸 full 两次（2, 0）。首轮是已留档的 01 list：`W_E2E_COVERS_DECLARED` 3 条，E 码 0；未覆盖首轮原件和 `F:\codist_run12\run\first-round.json`。见 `F:\codist_run12\run\calls\00-ledger-verify.out.txt` 至 `F:\codist_run12\run\calls\05-ledger-verify.out.txt`。00 是移交的占位说明，不是本班重跑，也不是原始 stdout/stderr；05 是实际的空输出成功复验。

| 编号 | 子命令 | exit | diagnostic 分布 |
|---|---|---:|---|
| 00 | ledger verify --full（移交） | 0 | 无（移交占位） |
| 01 | drawing check drawings/DRW-0001.md --stage list（移交） | 0 | W_E2E_COVERS_DECLARED ×3 |
| 02 | drawing check drawings/DRW-0001.md | 2 | E_CONFIRMATION_MISSING ×1；W_E2E_COVERS_DECLARED ×3 |
| 03 | drawing check drawings/DRW-0001.md --stage list | 2 | E_DRY_RUN_OPEN ×1；E_PLACEHOLDER_SHAPE ×1；E_RESOLUTION_ORDER ×6；W_E2E_COVERS_DECLARED ×3 |
| 04 | drawing check drawings/DRW-0001.md | 0 | W_E2E_COVERS_DECLARED ×3 |
| 05 | ledger verify --full | 0 | 无 |

## 实报判据、fix 原文及教学

- `E_CONFIRMATION_MISSING` ×1（02）。fix：补 confirmation{"by":"operator","at":"<UTC>","drawing_hash":"<当前重算值>"}。码表 §8.9 给出字段，但本码建议未列本次授权的 supervisor 形状；drawing skill 的「自检与修复循环」与码表同节的 `E_CONFIRMATION_BY_INVALID` 补足 supervisor + capability_ref。按派工的授权原文写 supervisor，从工具自己的解析器和哈希函数取重算值；没有署名 operator。父级图纸输入未重签。
- `E_DRY_RUN_OPEN` ×1（03，消息为「干跑记录不是这一稿」）。fix：把 dry-run.md 里每条缺口标成已处置（有落点或 DEC）。这条通用 fix 没说哈希过期怎么修；WORKER.md 的 DryRun 直接给出 `drawing_hash` / `at` 绑定和先于注册时刻的要求。刷新字段，保留缺口，不把作者自核改称独立干跑。
- `E_PLACEHOLDER_SHAPE` ×1（03，`/artifact/hash`）。fix：按 placeholder@1 重写占位：artifact{kind,id,rev,hash}、reason、target_milestone、固定模板 prompt、created_by、at。码表 §8.19 给形状，报错路径与当前值足以定位；只刷新 `artifact.hash`，保留原有占位身份与终审债务。flow 的注册前评审记录明确占位不等于通过。
- `E_RESOLUTION_ORDER` ×6（03，EP-01 到 EP-06 各一条）。fix：resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来。flow 的「入口解析归属」给出首次触达、去重、排除创建者；码表 §8.16 也给形状。两处都未明确分支按 wiring 声明顺序作 FIFO 广度优先遍历，这句话能让作者在首跑前自行复算。此处按官方给出的 `T05 → T06 → T02 → T04 → T01 → T03` 更新六处，没删任务、步骤或入口。
- `W_E2E_COVERS_DECLARED` ×12（01、02、03、04 各 3，EP-04/05/06）。fix：e2e 用 target + 逐字节规范 unittest 命令声明了它证明的模块；确认 covers 正是 invoke 指向的模块、且这条测试真的覆盖它；能同签名时优先同签名。drawing skill「当前 @7 必读判据」与码表 §8.16 给出可照写的 ASCII dotted target、精确命令、covers 三件套；明确不证明真实覆盖。保留隔离轮转、隔离恢复和只读查询的测试型 e2e；图纸补明必须调用公开入口并查副作用。没有把 warning 当拒绝或声称已覆盖。

## M9 门禁观察与退化信号

按冻结产物实报作观察，不推断未报规则通过了真实行为。新版工具已进入图纸判据；实报的 e2e covers 在冻结码表标为 M6 N2，resolution 顺序是 §8.16 的存量码，本班不把它们重新归为 M9 新码。没有观测到步骤三件套、red 测试性、负例缺码/未知/复用、case 缺覆盖或 E2E mismatch 拒绝。码表 §8.21 与 flow「写证据」直接给步骤三件套、指边探针和可观察断言样式；§8.22 与 drawing skill 给闭集负例和逐 case 点名形状，但没有一句逐边证明「输入先通过更早的校验，再在被点名的边或声明的映射处返回所填拒绝码」，这部分仍须查合同或后续实跑。WORKER 不替作者给产品负例码或公开入口测试样板。

作者改动：补齐 EP-06 的 `--since-seq`；把 W-02/03/12/13 的前置校验写清；W-15 用独立查询探针区分投影与外层拒写，W-17 区分 operator 能力拒绝和 W-19 worker 守卫；W-20 区分截断暂存事件与一般快照 I/O；W-23 用实际封套编码失败及验链映射，不拿内容路径码冒充；W-24 把主机名拒绝绑定到轮转快照清单内容合同，不错误归给原始封套编码。W-23 的 AC-09/c2 仍由 T01 原步验证。25 个负例保留 10 种码。图纸没有 `ac_verdicts` 字段；既有 26 个 `expected` machine 声明与 26 个 AC case 保留，未为过门新增强断言占位、未用同一拒绝码填满、未把 9 个 red 改绿。图纸不是实现或实跑证明。

## 自评审与授权原文

终态自评审：r1 尝试 2 次，完成 0 轮。初次 `codex exec`（`gpt-6.2-astra`、`high`、`read-only`）退出 1，无法初始化 app-server：`拒绝访问。 (os error 5)`。把评审进程的临时目录与 CODEX_HOME 改到可写沙箱后重试，WebSocket TLS 失败，HTTPS 回退报 `invalid peer certificate: UnknownIssuer`；持续等待网络时停止，外层会话退出 1。两份 `-o` 文件均为空。题目及进程原文：`F:\codist_run12\run\calls\RUN12B-review-task-r1.md`、`F:\codist_run12\run\calls\RUN12B-codex-r1-session.out.txt`、`F:\codist_run12\run\calls\RUN12B-codex-r1-retry-session.out.txt`。这是整班卡点之一，不是官方门禁拒绝，无 `E_*` 或 `fix`。P0/P1/P2/P3 均未知，不能记作 0/0/0/0，未用上班 r4 替代。本班自评审、独立终审、独立干跑和开工许可均不同。

`confirmation` 原文：

```json
{
  "by": "supervisor",
  "at": "2026-11-29T13:32:18.226+08:00",
  "drawing_hash": "7ff677881010014e707de94944116b8f81acb334d15358676242375b25fcac06",
  "capability_ref": "operator@2026-11-29:RUN12 冷启动复跑授权（RUN12B 为同一授权的门禁注册续跑）；范围仅 F:\\codist_run12 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"
}
```

签名只覆盖沙箱 DRW-0001 rev1；发生在 02 的 `E_CONFIRMATION_MISSING` 之后。干跑绑定时间 `2026-11-29T13:32:18.154+08:00`，早于代签 `2026-11-29T13:32:18.226+08:00` 和注册时刻。账本写入者是 `codist.drawing` / `validator`，不是 operator 或代签身份。
