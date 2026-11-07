{
  "extractor": "codex",
  "source": "coldstart-gaps.md",
  "requirements": [
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#02",
      "title": "D1 复用优先是判断义务，不是硬门",
      "text": "架构设计的每个技术选型必须明确记录复用判定与理由，标准库、成熟开源件和现成框架能用则用，不能用须说明原因，并将此要求落实到架构模板和评审问题清单。机器只检查判定与理由是否齐备，理由是否成立由评审判断；不得引入依赖准入白名单，也不得仅因未使用标准库而拒绝注册。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#03",
      "title": "D2 评审严格性不变，但要让 agent 看见流程",
      "text": "工具必须在开工时和进入每个阶段前，一次列全该阶段缺少的评审记录、占位、干跑、上游 pin 和影响面记录，并为顺序或前置条件不满足设置独立于内容错误的错误分类。评审早于注册、事后补票无效及占位豁免生效点的规则保持不变，不新增评审债通道。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#04",
      "title": "D3 AC 命令允许规范化等价，但必须留痕",
      "text": "允许执行与 AC verify 命令语义等价但写法不同的命令，条件是图纸声明 ac_id、原命令、实际命令及理由，替换命令通过命令解析门和运行器白名单，并由账本记录替换。收口报告必须列出替换条数，不得声称按原文逐条执行了所有 AC；未声明的替换仍按未执行处理。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#06",
      "title": "D5 PRD 侧影响候选：不能只有 ARCH 的 diff",
      "text": "必须对两版 PRD 的需求与验收项增删改生成确定性 diff，经已注册图纸的 scope 映射到模块和组件形成候选集，影响记录的 affected 不得少于该候选集。新项目尚无图纸时，记录必须明确写明“无图纸可映射”，不得留空冒充无影响。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#07",
      "title": "新 M5 的范围：从一个空目录走到第一张图纸",
      "text": "M5 必须以重跑冷启动实验作为唯一验收方式：使用同样的 27 份讨论且不给设计意见，从空目录完成 PRD、架构、里程碑到第一张图纸的流程，撞门禁次数须显著低于 26 次。范围包括带阶段预检并一次列全缺口的 codist next、幂等且不写账本的空骨架初始化、与 python -m 等价的统一入口、重算摘要并写签名且不改内容的幂等确认、claims init 增量合并、PRD 侧影响候选、可运行性分级、skill 与码表枚举同步及空账本判据统一，原 M5 的评审机器不在本里程碑内。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#09",
      "title": "空目录开工：init 生成骨架",
      "text": "codist init <项目> 必须作为空目录开工的唯一入口，生成 prd/、arch/、drawings/、docs/、reviews/、dispatch/、ledger/、reqdiscuss/<项目>/ 和 OWNERS.json。重复执行必须幂等，不修改已有文件、不写账本事件，也不生成需求或设计内容。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#10",
      "title": "统一入口：子命令与模块入口等价",
      "text": "codist <子命令> 必须与 python -m codist.<module> 的对应命令语义一致且退出码相同，--help 必须能发现各阶段命令。可编辑安装后，在施工项目目录中使用命令不得要求设置 PYTHONPATH。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#11",
      "title": "升版重签：prd confirm 重算摘要",
      "text": "codist prd confirm 必须作为升版重签的唯一路径，重新计算当前需求与验收的内容摘要并写入 confirmation，不改变被确认内容，对同一内容重复确认必须幂等。摘要与待确认内容不符时必须拒绝，不得签入不一致的摘要。"
    }
  ],
  "notes": [
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#01",
      "reason": "本节列举实验问题，并重申文中所称已写入 PRD 的 codist.next 范围及其实施优先级，没有新增可验收要求。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#05",
      "reason": "本节明确将评审机器与评审债顺延到 M6，并排除实验发现进入基线或收口判据，属于延期与范围排除。"
    },
    {
      "anchor": "codist/2026-11-07-coldstart-gaps#08",
      "reason": "本节集中声明明确不做的事项及范围边界，不另行抽取为新增需求。"
    }
  ]
}