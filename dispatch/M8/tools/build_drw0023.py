"""构建 M8a 图纸（DRW-0023 rev1）的机器块：以 DRW-0022 为形状母本，重写 M8a 的全部内容。

只用一张已注册图纸的**形状**做母本，内容（模块、入口、接线、任务、AC 映射）全部按 M8a 需求重写。
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "M8A"
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations  # noqa: E402

DRW = "DRW-0023"
REV = 1
PRD = {"id": "PRD-0001", "rev": 37,
       "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"}
ARCH = {"arch_id": "ARCH-0001", "revision": 29,
        "hash": "c889055e3ec3bfc0d5ed3d3baedf12989543ab2a4fc4c84618fb9a19b49d62d3"}

# 模块 → (层, 职责, 变更理由, 任务, AC)
MODULES = [
    ("agents_config", "io", "REQ-167/AC-193",
     "agents.json 的唯一读写面：全局 ~/.codist 与项目 .codist 覆写合并、defaults 1–5 组继承、max_self_review_rounds 校验（默认 3、0 与负数拒）、旧布局只读兼容、config_digest 脱敏",
     "M8：配置从 reviewers.json/worker/*.json 三分裂收敛到 agents.json 一处，旧文件只读兼容",
     "T01", "AC-193"),
    ("config", "cli", "REQ-167/AC-193",
     "`python -m codist.config` 的读/写/校验/连通探针子命令；默认 project=current 解析为项目根而非启动目录",
     "M8：把配置面做成可命令行检查的入口，避免 worker 与评审各自解析配置",
     "T01", "AC-193"),
    ("channel_adapter", "io", "REQ-168/AC-194",
     "薄通道协议 probe(group)->ProbeResult 与 execute(group,request)->ExecResult；agy/codex/dsh 原生装配 + 离线 fake；custom-cli 六占位符、shell=False；按 priority 串行探针与 15m/1h/3h 退避；共用进程基座管 EOF、流式落盘与超时进程树回收",
     "M8：通道各写各的配方、探针与退避散落在 dispatch 里，收敛成一层薄协议",
     "T02", "AC-194"),
    ("worker_status", "io", "REQ-162/AC-188",
     "run 执行期把通道输出流实时追加落盘，按阶段与流增量原子更新极小 status.json（run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity）",
     "M8：worker 执行过程此前完全不可见，只能等回执；status 只做 io，不做判定",
     "T03", "AC-188"),
    ("worker_notifier", "io", "REQ-163/AC-189",
     "七种终态原子写 run/inbox/<run_id>.done.json（终态分类、耗时、收据与报告路径、建议督导动作），经窄接口 SupervisorNotifier 交付同一信封；默认为文件信箱，可选本地命令回调，未配置为空操作且不阻塞",
     "M8：终态只靠 worker 自己在回执里写，督导没有可靠到达通知；通知接缝独立成 io 模块",
     "T04", "AC-189"),
    ("worker", "cli", "REQ-160/AC-186、REQ-161/AC-187",
     "`python -m codist.worker run|status|watch` 标准入口：依 codist.next 三轴与任务（含 kind:align）组装四类最小权威依据；派发前只对禁止写集取快照、收尾逐项核查并留痕；不设任何允许写集",
     "M8：督导手写一次性派发脚本、上下文靠人工裁剪、越权只能事后发现",
     "T05", "AC-186"),
    ("ledger_view", "service", "REQ-164/AC-190",
     "ledger view --tier 1|2 只读投影：L1 默认随派发内联（目标≤1KB，含自审上限与当前轮次），L2 无活跃事项时完全缺席、有则滚动聚合 override/grant/waiver、deferred 恢复提示、未结 note 与上轮失败摘要；删缓存重算逐字节一致",
     "M8：账本只有整本读取面，worker 拿不到紧凑当前态，只能整扫事件",
     "T06", "AC-190"),
    ("deferred_resume", "domain", "REQ-165/AC-191",
     "跳过任务的 deferred 增可选 resume_after（依赖任务 id）：未验收只显示暂缓事实、不发恢复提示；依赖一经 accepted 立即高亮待恢复原任务；恢复或过期后从 L2 滚出；未填的既有记录保持原行为",
     "M8：暂缓任务靠人记，恢复时机没有任何可机检的提示来源",
     "T07", "AC-191"),
]

ENTRYPOINTS = [
    ("EP-01", "api", "T01", "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home"),
    ("EP-02", "cli", "T01", "{python} -m codist.config validate --help"),
    ("EP-03", "api", "T02", "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree"),
    ("EP-04", "api", "T03", "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase"),
    ("EP-05", "api", "T04", "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox"),
    ("EP-06", "cli", "T05", "{python} -m codist.worker run --help"),
    ("EP-07", "api", "T06", "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte"),
    ("EP-08", "api", "T07", "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume"),
]

WIRING = [
    ("W-01", "entrypoint:EP-01", "agents_config#resolve",
     "agents_config.resolve 收到违反 1–5 组约束的 defaults、max_self_review_rounds=0 或负数时返回 E_FIELD_OUT_OF_RANGE，不静默取默认",
     "{python} -m unittest tests.test_agents_config.AgentsConfig.test_global_project_and_default_inheritance_with_isolated_home",
     "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction"),
    ("W-02", "entrypoint:EP-02", "config#main",
     "config validate 读到非法 agents.json 时返回 E_FIELD_OUT_OF_RANGE，且不写任何文件",
     "{python} -m unittest tests.test_agents_config.AgentsConfig.test_cli_project_root_and_probe",
     "{python} -m unittest tests.test_agents_config.AgentsConfig.test_validation_and_receipt_redaction"),
    ("W-03", "entrypoint:EP-03", "channel_adapter#execute",
     "custom-cli 模板出现六个合法占位符之外的 {input} 时返回 E_FIELD_OUT_OF_RANGE，不下发命令",
     "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_offline_adapter_contract_custom_cli_and_process_tree",
     "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_backoff_without_channel"),
    ("W-04", "entrypoint:EP-04", "worker_status#write_status",
     "status.json 的 phase 不在闭集内时返回 E_FIELD_OUT_OF_RANGE，不写半份文件",
     "{python} -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase",
     "{python} -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes"),
    ("W-05", "entrypoint:EP-05", "worker_notifier#deliver",
     "终态不在七种闭集内时返回 E_FIELD_OUT_OF_RANGE，且不写 inbox 信封",
     "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_all_terminal_states_use_atomic_inbox",
     "{python} -m unittest tests.test_worker_notifier.WorkerNotifier.test_no_callback_does_not_block"),
    ("W-06", "entrypoint:EP-06", "worker#main",
     "worker run 的 stage 由工具给，worker 自报不符时返回 E_FIELD_OUT_OF_RANGE 且不写 dispatch.started",
     "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_routes_all_artifacts_and_align",
     "{python} -m unittest tests.test_worker_entry.WorkerEntry.test_route_mismatch_blocks_started"),
    ("W-07", "entrypoint:EP-07", "ledger_view#build_tier",
     "ledger view --tier 收到 1|2 之外的取值时返回 E_FIELD_OUT_OF_RANGE，不读 L3/L4",
     "{python} -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte",
     "{python} -m unittest tests.test_ledger_view.LedgerView.test_excludes_closed_items_and_higher_tiers"),
    ("W-08", "entrypoint:EP-08", "deferred_resume#resume_hint",
     "resume_after 指向不存在的任务 id 时返回 E_FIELD_OUT_OF_RANGE，不生成恢复提示",
     "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume",
     "{python} -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint"),
]

FORBIDDEN = [
    "prd/**", "arch/ARCH-0001*.md", "drawings/DRW-*.md", "ledger/**",
    "reviews/**", "docs/prd-contract-baseline.json", "review_debt.py",
    "arch_ratchet.py", "closure_model.py", "portability.py",
]

CEILINGS = {"file_lines": 900, "method_lines": 150, "type_members": 24}


def task_skeleton(base: dict, spec: dict) -> dict:
    t = copy.deepcopy(base)
    t.update({
        "task_id": spec["id"],
        "title": spec["title"][:80],
        "kind": "build",
        "depends_on": spec["depends_on"],
        "order_reason": spec["order_reason"],
        "prerequisite": ["prd_registered(PRD-0001,37)", "arch_registered(ARCH-0001,29)"],
        "steps": spec["steps"],
        "done_when": spec["done_when"],
        "expected": spec["expected"],
        "must_not": spec["must_not"],
        "deliverables": spec["deliverables"],
        "traces": {"prd": dict(PRD), "req_refs": spec["reqs"], "ac_refs": spec["acs"]},
        "touches": spec["touches"],
        "declarations": spec["declarations"],
    })
    return t


def run(cid: str, cmd: str, code: int) -> dict:
    return {"id": cid, "cmd": cmd, "expect_exit": code}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "drawings" / "DRW-0022.md").read_text(encoding="utf-8")
    base = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
    build_task = base["tasks"][0]

    # 层定义直接沿用 ARCH rev29 的层（与 DRW-0022 相同五层）；模块改写为 M8a 的 8 个。
    layers = base["architecture"]["layers"]
    modules = [
        {"id": mid, "layer": layer, "path_prefix": f"src/codist/{mid}.py",
         "responsibility": resp, "change_reason": why}
        for mid, layer, _req, resp, why, _task, _ac in MODULES
    ]

    entrypoints = [
        {"id": eid, "kind": kind, "created_by": creator, "invoke": cmd,
         "auth": "none", "limits": {"timeout_s": 180}, "e2e": {"cmd": cmd, "expect_exit": 0}}
        for eid, kind, creator, cmd in ENTRYPOINTS
    ]

    wiring = [
        {"id": wid, "from": src, "to": dst, "negative_case": neg,
         "e2e": {"cmd": e2e, "expect_exit": 0},
         "negative": {"cmd": negcmd, "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}}
        for wid, src, dst, neg, e2e, negcmd in WIRING
    ]

    by_task = {}
    for mid, _layer, _req, _resp, _why, task, ac in MODULES:
        by_task.setdefault(task, []).append((mid, ac))

    tasks = []
    for idx in range(1, 8):
        tid = f"T{idx:02d}"
        pairs = by_task.get(tid, [])
        mids = [m for m, _a in pairs]
        mods = ", ".join(mids)
        acs = [a for _m, a in pairs]
        primary = mids[0]
        primary_resp = next(r for m, _l, _q, r, _w, _t, _a in MODULES if m == primary)
        ep = [e[0] for e in ENTRYPOINTS if e[2] == tid]
        test = ENTRYPOINTS[[e[0] for e in ENTRYPOINTS].index(ep[0])][3]
        tasks.append(task_skeleton(build_task, {
            "id": tid,
            "title": f"{mods}：落地 {', '.join(acs)}",
            "depends_on": [] if idx == 1 else [f"T{idx - 1:02d}"],
            "order_reason": f"{mods} 依赖前一任务的配置/协议面先成立，按 io→service→cli 的顺序落盘",
            "steps": [
                {"n": 1, "do": f"写 {acs[0]} 的 red 探针：{mods} 尚未存在",
                 "intent": "red",
                 "expect": f"{test} 因模块缺失而失败",
                 "run": run("C-01", test, 1)},
                {"n": 2, "do": f"实现 src/codist/{primary}.py 并接到 {ep[0]} 上",
                 "intent": "green",
                 "expect": f"{test} 通过且逐字节可复现",
                 "run": run("C-02", test, 0)},
            ],
            "done_when": {"evidence": ["C-01", "C-02"],
                          "fail": [f"未实现 {mods} 就改 {', '.join(acs)} 相关既有模块",
                                   "把允许写集写进派工合同或沙箱"]},
            "expected": [{"id": "X-01", "kind": "machine", "run": "C-02",
                          "assert": f"{', '.join(acs)} 的机检条款全部成立：{mods} 按职责落盘，入口 {ep[0]} 可跑，负例返回 E_FIELD_OUT_OF_RANGE"}],
            "must_not": ["不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
                         "不得为通过检查而放宽任何既有校验器",
                         "不得把配置或阈值硬编码在模块常量里"],
            "deliverables": [{
                "id": "D-01", "kind": "artifact", "name": f"src/codist/{primary}.py",
                "shape": f"{mods}：{primary_resp[:160]}",
                "req_refs": [dict(PRD), *[{"id": a} for a in acs]],
                "infrastructure": {"owner": primary, "reason": f"{tid} 新建的 M8a 模块"},
                "produces": [{"symbol": ep[0], "kind": "entrypoint"}],
            }],
            "reqs": [req.split("/")[0] for m, _l, req, _x, _y, _t, _a in MODULES if m in mids],
            "acs": acs,
            "touches": ["contract"],
            "declarations": {
                "authority_of": [f"{primary}#main" if primary in ("config", "worker") else f"{primary}#resolve"],
                "owners": [], "writes": [], "modified": [],
                "created": [{"path": f"src/codist/{primary}.py", "reason": f"{tid} 新建 {mids[0]}"}],
                "contracts": [],
                "time": {"clock": f"{primary} 的时钟由调用方注入 today/now，不读系统墙钟",
                         "tz": "Asia/Shanghai", "snapshot": "注入时刻与事件 at 比较"},
                "determinism": {"sort_keys": True, "clock": "注入时钟",
                                "input_hash": "输入按 canonical 逐字节哈希"},
                "error_taxonomy": ["business_reject", "input_error"],
            },
        }))

    block = copy.deepcopy(base)
    block.update({
        "drawing_id": DRW,
        "revision": REV,
        "title": "M8a：worker 工具化（配置、通道、入口、状态与通知、账本 L1/L2、延迟恢复）",
        "milestone": "M8",
        "prd": dict(PRD),
        "entry": "T01",
        "scope": {
            "req_refs": ["REQ-160", "REQ-161", "REQ-162", "REQ-163", "REQ-164", "REQ-165",
                         "REQ-167", "REQ-168"],
            "ac_refs": list(dict.fromkeys(a for _m, _l, _q, _r, _w, _t, a in MODULES)),
        },
        "forbidden": list(FORBIDDEN),
        "architecture": {
            "arch": dict(ARCH),
            "layers": layers,
            "modules": modules,
            "forbidden_edges": base["architecture"]["forbidden_edges"],
            "ceilings": dict(CEILINGS),
            "entrypoints": entrypoints,
            "wiring": wiring,
        },
        "tasks": tasks,
        "handover": [
            {"module": mid, "to_drawing": DRW, "to_task": task,
             "capability_ref": f"dispatch/{DRW}/{task}/prompt.md"}
            for mid, _l, _q, _r, _w, task, _a in MODULES
        ],
    })
    block.pop("confirmation", None)
    digest = declarations.drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-23T13:10:00+08:00",
        "capability_ref": "operator@2026-11-23T01:45+08:00:M8-NIGHT-AUTOSIGN",
        "drawing_hash": digest,
    }
    (OUT / "drawing-block.json").write_text(
        json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"block built: tasks={len(tasks)} modules={len(modules)} eps={len(entrypoints)} "
          f"wiring={len(wiring)} hash={digest[:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
