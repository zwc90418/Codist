VERDICT: pass-with-notes  
COUNTS: P0=0 P1=0 P2=0 P3=1  
FINDINGS: [P3] rev74 机器块 `title` 仍写 PRD rev48，并将 `supervisor_recovery_projection` 标为 `planned`。同一机器块的 `prd.rev` 已为 53，模块 `status` 已为 `existing`。保留 r1 的标题修订建议，不阻断注册。[标题](dispatch/M10/ARCH-0001.rev74.md:1509) · [PRD pin](dispatch/M10/ARCH-0001.rev74.md:1513) · [模块状态](dispatch/M10/ARCH-0001.rev74.md:3080)

COVERAGE: 正文 SHA-256 `32e641e4b4839c1ed48f53e3964cb3920828e062ae033f0fcb64cff54f9f43a1`、机器块 artifact hash `4de7a8e0ae8f5479e04f4a2c71f1bc5402825ff2039ee96157ef3370fef365f5` 均已复算匹配。固定同一组 58 张已注册图纸，分别以 PRD52/ARCH73、PRD53/ARCH74 调用只读候选提取函数，两次结果均与 `machine-candidates.json` 的 47 条逐项相等，包括 `detail`。其中 40 条为入口缺生产声明，7 条为 REQ 缺组件认领，增量均为零。下列 P3 是候选在本次增量中的判级，finding 计数仅含标题一条。未运行测试套件，未修改文件。[候选清单](dispatch/M10/ARCH74/machine-candidates.json) · [提取规则](src/codist/doc_facts.py:179)

```json
{
  "coverage_lines": {
    "macro": {
      "conclusion": "pass-with-notes",
      "focus": ["technology", "build_buy", "structure"],
      "evidence": ["REQ-92", "REQ-93", "REQ-94", "REQ-210", "REQ-211"]
    },
    "micro": {
      "conclusion": "pass-with-notes",
      "focus": ["components", "layers", "lifecycle", "dependencies"],
      "evidence": ["REQ-94", "REQ-210", "AC-236", "REQ-211", "AC-237"]
    }
  },
  "rubric": {
    "schema": "codist/review-rubric@1",
    "fundamental": false,
    "lenses": {
      "arch": {
        "guards": {
          "entry_smoke": {
            "real_entry_e2e": true,
            "offline_external_isolation": true,
            "evidence": [
              {
                "design_point": "既有 ledger CLI 到本地账本",
                "observation": "tests/test_ledger_e2e.py:24、84、129–131 的夹具创建临时目录，通过子进程运行 codist.ledger rotate、verify --full、recover，覆盖真实入口与本地持久化。此处依据夹具源码判定；新增两模块仍为 planned。"
              },
              {
                "design_point": "督导的外部评审通道",
                "observation": "tests/test_supervisor_wake.py:137、223 在 channel_adapter.execute 边界注入 publish_fake_review，使督导流程可以离线消费评审返回。"
              }
            ]
          },
          "startup_config": {
            "centralized": true,
            "startup_validated": true,
            "evidence": [
              {
                "module": "codist.supervisor",
                "observation": "src/codist/supervisor.py:362–369 的 check-config 与真实 run 入口均调用 agents_config.resolve，run 在首个 tick 前解析配置。rev74 未引入第二个配置入口；谱系的 6 次正式评审失败或 3 轮修复阈值由 REQ-211、AC-237/c3 固定。"
              }
            ]
          },
          "narrow_design": {
            "narrow_flat": true,
            "responsibility_sliced": true,
            "io_separated": true,
            "speculative_framework": false,
            "evidence": [
              {
                "module": "ledger_time_view",
                "observation": "rev74 modules 将其登记为 ledger/domain/planned，REQ-210 给它单一有效时间和可见前缀职责。domain.depends_on 为空，持锁、读钟和追加由写入边界执行。"
              },
              {
                "module": "supervisor_lineage",
                "observation": "rev74 modules 将其登记为 supervisor/domain/planned，REQ-211 给它谱系连接、计数、清零和阈值判定职责。task.blocked 的追加与收件箱落盘沿用外层边界。模块差分只新增这两个具体模块。"
              }
            ]
          },
          "simple_stack": {
            "overlapping_libraries": false,
            "unneeded_reimplementation": false,
            "unneeded_distributed_components": false,
            "evidence": [
              {
                "design_point": "rev73 与 rev74 的 technology、build_buy 和 modules",
                "observation": "两版 technology、build_buy 逐项相等，沿用 Python 标准库、JSON 和本地文件锁。新增项是两个域内判定模块，分别对应 AC-236、AC-237；本次差分没有新增库、存储、队列或服务进程。"
              }
            ]
          },
          "shared_writes": {
            "concurrent_shared_writes": true,
            "protected": true,
            "evidence": [
              {
                "module": "codist.ledger_store",
                "observation": "共享对象是既有事件账本。src/codist/ledger_store.py:267、352、376–377 显示 append 在调用方持锁或自行取 OS 文件锁的路径内执行。REQ-210、AC-236/c1 要求生效后在同一次持锁中读钟一次、判门、追加，并保留 REQ-87 CAS。这里分别核对了现有锁和计划中的时点约束。"
              },
              {
                "module": "codist.supervisor",
                "observation": "src/codist/supervisor.py:375–381 的既有收敛提交路径在锁内重读账本头和活动任务，再以 locked=True 追加。rev74 的两个 planned 域模块均未增加独立写入口。"
              }
            ]
          }
        }
      },
      "biz": {
        "conclusion": "support",
        "evidence": [
          "rev74 的 prd.rev=53。components 中 ledger 增加 REQ-210，supervisor 增加 REQ-211；target_state[id=M10C] 同时列出 ledger_time_view、supervisor_lineage 和这两条 req_refs。两项地基需求均能从目标回指到组件及验收条件。",
          "PRD-0001.md:2577、7169–7170 将单一可见账本细化为可区分的结果。历史事件 at 依次为 10:00、10:02、09:59 时，冷启、常驻、裁决在 10:01 均只见 seq 1，在 10:02 均见 seq 1–3。ledger_time_view 的计划职责与这项共同判据一致。",
          "PRD-0001.md:2588、7198–7199 要求承接和修复沿谱系累计，仅本谱系 accepted 清零。第 6 次正式评审失败或第 3 轮修复先到即触发 @3 阻塞和一条收件箱记录。supervisor_lineage 与 M10C 目标为该规则指定了归属；生效点仍是地基图纸的 drawing.activated。",
          "rev74 将 supervisor_recovery_projection 从 planned 转为 existing。src/codist/supervisor_recovery_projection.py:317 有投影实现，src/codist/supervisor_resume.py:13 已引用。另两个新增模块登记为 planned。"
        ]
      },
      "break": {
        "conclusion": "support",
        "evidence": [
          "arch/ARCH-0001.rev73.md 与 dispatch/M10/ARCH-0001.rev74.md 的机器块仅 revision、prd、components、modules、target_state、confirmation 六个顶层字段有差异。layers 连同每层 depends_on、adrs、technology、build_buy 均相等。两个新模块均落在既有 domain 层，符合 REQ-94。rev74 第 675 行的棘轮 marker 与 rev73 相同，仍指向 rev67 基线及同一摘要。",
          "以下入口观察均核对 drawings/<图号>.md 的 architecture.entrypoints[].invoke。按 src/codist/doc_facts.py:179–191、211–224，每个所列入口调用的 src/codist/<模块>.py 均未出现在该图任何任务的 declarations.created 或 deliverables 中。两次提取逐项得到同一结果。omissions 的任务引用取自该入口的 created_by，REQ 引用取自该任务的 traces.req_refs。",
          "DRW-0001 rev30：EP-04=plan，EP-06=dsh_bridge，EP-07=prd，EP-08=drawing，EP-09=milestones。",
          "DRW-0002 rev26：EP-01=drawing，EP-03=doctor，EP-04=portability，EP-05=sources，EP-06=ledger，EP-07=scope_drift，EP-08=prd。",
          "DRW-0010 rev3：EP-01=arch_cli rebuild。DRW-0013 rev2：EP-01=drawing check。",
          "DRW-0014 rev3：EP-08=prd_revision scan，EP-10=sources check，EP-12=drawing check。DRW-0016 rev5：EP-05=ledger verify，EP-07=impact status。",
          "DRW-0017 rev1：EP-01=drawing check，EP-02=arch check。DRW-0018 rev4：EP-01=drawing check。",
          "DRW-0019 rev5：EP-02=closure check，EP-03=review run，EP-04=review tick。后两个入口调用同一模块的不同子命令，各保留一项。",
          "DRW-0021 rev2：EP-09=ledger verify。DRW-0022 rev2：EP-10=doctor --skills，EP-11=review_debt，EP-12=prd，EP-13=sources，EP-14=claims，EP-15=milestones，EP-16=impact，EP-17=doctor 无参数，EP-18=plan，EP-19=portability，EP-20=ledger。",
          "DRW-0024 rev2：EP-06=review check。DRW-0045 rev1：EP-02=arch check。DRW-0047 rev6：EP-03=arch check。",
          "对七个 req_without_component 逐个查 prd/PRD-0001.rev52.json 与 PRD53 的 requirements，再查 ARCH73、ARCH74 的 components[].req_refs。REQ-203 宿主生成受审清单、REQ-204 暂停后裁决恢复、REQ-205 常驻督导消费重派与预检入口、REQ-206 验收缺陷重开预算、REQ-207 文档评审真实执行、REQ-208 宿主逐项判覆盖、REQ-209 失败关闭与独立性复核，七条在两个 PRD 版本中逐条相同，在两份 ARCH 中各自的组件命中数均为 0。rev74 的组件引用差分仅增加 REQ-210、REQ-211。"
        ]
      }
    },
    "omissions": [
      {"kind":"entrypoint_without_producer","subject":"EP-01@DRW-0002","severity":"P3","evidence":["REQ-21","DRW-0002/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-01@DRW-0010","severity":"P3","evidence":["REQ-86","DRW-0010/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-01@DRW-0013","severity":"P3","evidence":["REQ-63","DRW-0013/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-01@DRW-0017","severity":"P3","evidence":["REQ-117","DRW-0017/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-01@DRW-0018","severity":"P3","evidence":["REQ-124","DRW-0018/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-02@DRW-0017","severity":"P3","evidence":["REQ-117","DRW-0017/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-02@DRW-0019","severity":"P3","evidence":["REQ-15","DRW-0019/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-02@DRW-0045","severity":"P3","evidence":["REQ-182","DRW-0045/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-03@DRW-0002","severity":"P3","evidence":["REQ-05","DRW-0002/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-03@DRW-0019","severity":"P3","evidence":["REQ-19","DRW-0019/T02"]},
      {"kind":"entrypoint_without_producer","subject":"EP-03@DRW-0047","severity":"P3","evidence":["REQ-182","DRW-0047/T03"]},
      {"kind":"entrypoint_without_producer","subject":"EP-04@DRW-0001","severity":"P3","evidence":["REQ-04","DRW-0001/T04"]},
      {"kind":"entrypoint_without_producer","subject":"EP-04@DRW-0002","severity":"P3","evidence":["REQ-05","DRW-0002/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-04@DRW-0019","severity":"P3","evidence":["REQ-19","DRW-0019/T02"]},
      {"kind":"entrypoint_without_producer","subject":"EP-05@DRW-0002","severity":"P3","evidence":["REQ-28","DRW-0002/T08"]},
      {"kind":"entrypoint_without_producer","subject":"EP-05@DRW-0016","severity":"P3","evidence":["REQ-110","DRW-0016/T03"]},
      {"kind":"entrypoint_without_producer","subject":"EP-06@DRW-0001","severity":"P3","evidence":["REQ-55","DRW-0001/T07"]},
      {"kind":"entrypoint_without_producer","subject":"EP-06@DRW-0002","severity":"P3","evidence":["REQ-01","DRW-0002/T09"]},
      {"kind":"entrypoint_without_producer","subject":"EP-06@DRW-0024","severity":"P3","evidence":["REQ-14","DRW-0024/T04"]},
      {"kind":"entrypoint_without_producer","subject":"EP-07@DRW-0001","severity":"P3","evidence":["REQ-01","DRW-0001/T01"]},
      {"kind":"entrypoint_without_producer","subject":"EP-07@DRW-0002","severity":"P3","evidence":["REQ-61","DRW-0002/T02"]},
      {"kind":"entrypoint_without_producer","subject":"EP-07@DRW-0016","severity":"P3","evidence":["REQ-110","DRW-0016/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-08@DRW-0001","severity":"P3","evidence":["REQ-54","DRW-0001/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-08@DRW-0002","severity":"P3","evidence":["REQ-28","DRW-0002/T08"]},
      {"kind":"entrypoint_without_producer","subject":"EP-08@DRW-0014","severity":"P3","evidence":["REQ-101","DRW-0014/T08"]},
      {"kind":"entrypoint_without_producer","subject":"EP-09@DRW-0001","severity":"P3","evidence":["REQ-54","DRW-0001/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-09@DRW-0021","severity":"P3","evidence":["REQ-150","DRW-0021/T03"]},
      {"kind":"entrypoint_without_producer","subject":"EP-10@DRW-0014","severity":"P3","evidence":["REQ-101","DRW-0014/T08"]},
      {"kind":"entrypoint_without_producer","subject":"EP-10@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-11@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-12@DRW-0014","severity":"P3","evidence":["REQ-101","DRW-0014/T08"]},
      {"kind":"entrypoint_without_producer","subject":"EP-12@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-13@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-14@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-15@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-16@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-17@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-18@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-19@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"entrypoint_without_producer","subject":"EP-20@DRW-0022","severity":"P3","evidence":["REQ-153","DRW-0022/T06"]},
      {"kind":"req_without_component","subject":"REQ-203","severity":"P3","evidence":["REQ-203","AC-229","codist/2026-11-30-supervisor-dispatch#02"]},
      {"kind":"req_without_component","subject":"REQ-204","severity":"P3","evidence":["REQ-204","AC-230","codist/2026-11-30-supervisor-dispatch#03"]},
      {"kind":"req_without_component","subject":"REQ-205","severity":"P3","evidence":["REQ-205","AC-231","codist/2026-11-30-supervisor-dispatch#04"]},
      {"kind":"req_without_component","subject":"REQ-206","severity":"P3","evidence":["REQ-206","AC-232","codist/2026-11-30-reopen-after-close#04"]},
      {"kind":"req_without_component","subject":"REQ-207","severity":"P3","evidence":["REQ-207","AC-233","codist/2026-12-01-m10b-doc-review#02"]},
      {"kind":"req_without_component","subject":"REQ-208","severity":"P3","evidence":["REQ-208","AC-234","codist/2026-12-01-m10b-doc-review#03"]},
      {"kind":"req_without_component","subject":"REQ-209","severity":"P3","evidence":["REQ-209","AC-235","codist/2026-12-01-m10b-doc-review#04"]}
    ]
  }
}
```