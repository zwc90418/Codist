STATUS: blocked
# DRW-0054 rev1｜两任务出图回执

**结论：候选正本和 JSON 已产出；唯一阻塞为 DRW-0054 rev1 的 `E_PLACEHOLDER_MISSING`（`/`）。** 现行校验器在 `list` 也要求评审记录或绑定图哈希的占位。本班无权代写，未注册、未派工，也不写 `STATUS: done` 回执。

## 制品与证据

- 候选正本：`dispatch/DRW-0054/draft/DRAW-0054.md`；候选 JSON：`dispatch/DRW-0054/draft/DRW-0054.rev1.json`，是图纸解析器出具的机器块镜像，不是注册投影。前版 `drawings/DRW-0054.rev1.json` 未动，不用于本次登记。
- 从仓库根跑 `py -X utf8 -m codist.drawing check --stage list dispatch/DRW-0054/draft/DRAW-0054.md` 及同命令加 `--json`：启动器两次退出 **112**（找不到已注册解释器）。设置 `PYTHONPATH=src` 后用本机 Python 3.12.9 可执行文件跑同一模块与参数：文本和 JSON 均退出 **2**，**1 block、0 warning**；前版另外 11 条已消除。
- 只读复核退出 **0**：候选 JSON 与解析块一致；两任务分别追溯 REQ-190 / AC-216、REQ-192 / AC-218，八个 case 的完整方法名与原命令均逐字覆盖；5 个唯一 authority 均被 5 条 wiring 消费，9 个 wiring 方法可解析。用 Python 3.12.9 运行两组既有离线用例，**10 + 4 全过，退出 0 / 0**；新施工用例尚未编写或运行。
- 登记 `drawing_hash`：`1c4bb6ee6c19357b4cdc56ef8a457a997fb4ef4a72741cad3d8ce334cec3eeda`（校验器与独立规范化计算一致）。文件 SHA-256：Markdown `cfe3ad843859dcdfe6957578bdda642ddddb719ba15d9c5273df48933d8bebf7`；JSON 镜像 `3397754be8f717f4874ff799a4a3e140ee2ef93c42dec8e2d3dc7e8fc230825a`。镜像哈希不是正式 `json_hash`。

## 为何收为两任务

T01 只把已收口里程碑的合法显式重派接到原守卫；T02 只修实际预检/扫描与临时目录创建侧。两个写集共用 `worker.py` 与一份新测试，因此 T01 创建后，T02 等受理再追加。评审清单生产者、暂停后恢复留下一轮全量 PRD 评审；pin/BOM 诊断、跨里程碑追溯、新模块和 `supervisor_budget` 不进本图。`supervisor_queue` 有 DRW-0025 属主，匹配逻辑放 `worker`，不抢写权。

## 督导接手

1. 用上述最终 `drawing_hash` 另起独立评审，按登记门要求落 `reviews/DRW-0054.rev1.review.json`，或在获准时写 `reviews/DRW-0054.rev1.placeholder.json` 并记债。补件后重跑文本及 JSON 两式，只有退出 0 且 `findings=[]` 才办理登记；旧 JSON 镜像不能代替校验器产物。
2. 施工前按生效棘轮复量并记所需额度：T01 `worker` 457→477（+20）、T02 再到 489（累计 +32），`channel_adapter` 450→475（+25）；由督导按既有审批门落实所需 `ratchet.allocated`，不是本班给额度。`supervisor_wake` 398→≤400，`supervisor_preview` 399→≤400，不提硬限；禁碰模块零增量。

本班只写上述两份候选和本回执；未改源码、测试、文档、运行目录或账本，未生成占位、未跑评审、未启动宿主 Goal。
