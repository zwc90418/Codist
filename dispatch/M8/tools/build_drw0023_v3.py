"""DRW-0023 机器块 v3：每个模块一条 entrypoint + 一条 wiring，测试交付物 consumes 它测的符号。"""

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
PRD = {"id": "PRD-0001", "rev": 37,
       "hash": "0fe9b7a3f007bce842b5d40df89a6707be28c0be6e259163e8d93fbf46c5d9c4"}
ARCH = {"arch_id": "ARCH-0001", "revision": 29,
        "hash": "c889055e3ec3bfc0d5ed3d3baedf12989543ab2a4fc4c84618fb9a19b49d62d3"}

PLAN = [
    ("T01", [("agents_config", "io",
              "agents.json 唯一读写面：全局与项目覆写合并、defaults 1–5 组继承、max_self_review_rounds 校验（默认 3，0 与负数拒）、旧布局只读兼容、config_digest 脱敏",
              "M8：配置从 reviewers.json / worker/*.json 三分裂收敛到 agents.json 一处"),
             ("config", "cli",
              "`python -m codist.config` 的读/写/校验/连通探针子命令；project 缺省 current 解析为项目根而非启动目录",
              "M8：配置面要有可命令行检查的入口")],
     ["REQ-167"], ["AC-193"], "tests.test_agents_config.AgentsConfig"),
    ("T02", [("channel_adapter", "io",
              "薄通道协议 probe/execute；agy/codex/dsh 原生装配 + 离线 fake；custom-cli 六占位符与 shell=False；按 priority 串行探针与 15m/1h/3h 退避；共用进程基座管 EOF、流式落盘与超时进程树回收",
              "M8：通道各写各的配方、探针与退避散落，收敛成一层薄协议")],
     ["REQ-168"], ["AC-194"], "tests.test_channel_adapter.ChannelAdapter"),
    ("T03", [("worker_status", "io",
              "执行期输出流实时追加落盘，按阶段与流增量原子更新极小 status.json（11 个字段）",
              "M8：worker 执行过程此前完全不可见")],
     ["REQ-162"], ["AC-188"], "tests.test_worker_status.WorkerStatus"),
    ("T04", [("worker_notifier", "io",
              "七种终态原子写 run/inbox/<run_id>.done.json 并经 SupervisorNotifier 交付同一信封；未配置回调空操作不阻塞",
              "M8：终态只靠回执，督导没有可靠到达通知")],
     ["REQ-163"], ["AC-189"], "tests.test_worker_notifier.WorkerNotifier"),
    ("T05", [("ledger_view", "service",
              "ledger view --tier 1|2 只读投影：L1 内联（≤1KB，含自审上限与当前轮次），L2 无活跃事项时完全缺席；删缓存重算逐字节一致",
              "M8：账本只有整本读取面")],
     ["REQ-164"], ["AC-190"], "tests.test_ledger_view.LedgerView"),
    ("T06", [("deferred_resume", "domain",
              "deferred 增可选 resume_after：未验收不提示、依赖 accepted 后立即高亮、恢复或过期即滚出",
              "M8：暂缓任务靠人记，恢复时机无可机检来源")],
     ["REQ-165"], ["AC-191"], "tests.test_deferred_resume.DeferredResume"),
    ("T07", [("worker", "cli",
              "`python -m codist.worker run|status|watch`：按 next 三轴与任务组装四类最小权威依据（内联 L1、按需 L2）；只对禁止写集取快照并收尾核查；不设允许写集",
              "M8：督导手写一次性脚本、上下文靠人工裁剪")],
     ["REQ-160", "REQ-161"], ["AC-186", "AC-187"], "tests.test_worker_entry.WorkerEntry"),
]

SYMBOLS = {
    "agents_config": "agents_config#resolve", "config": "config#main",
    "channel_adapter": "channel_adapter#execute", "worker_status": "worker_status#write_status",
    "worker_notifier": "worker_notifier#deliver", "worker": "worker#main",
    "ledger_view": "ledger_view#build_tier", "deferred_resume": "deferred_resume#resume_hint",
}

CONSUMER = {
    "agents_config": "channel_adapter", "channel_adapter": "worker", "worker_status": "worker",
    "worker_notifier": "worker", "ledger_view": "worker", "deferred_resume": "worker",
}

#: 谁真的消费谁（可复核）：通道读配置；worker 把其余六个模块编排进一次派发。
CONSUMES = {
    "T02": ["agents_config"],
    "T07": ["agents_config", "config", "channel_adapter", "worker_status", "worker_notifier",
            "ledger_view", "deferred_resume"],
}

#: 无仓内消费者的 CLI 入口：必须显式声明 not_consumed 并写理由，否则 E_ARTIFACT_UNUSED。
NOT_CONSUMED = {
    "worker": "worker 是 cli 入口，由督导派工调用；它消费其余六个模块，自己不被仓内模块消费",
}

NEGATIVE = {
    "agents_config": "agents_config.resolve 读到违反 1–5 组的 defaults、max_self_review_rounds=0 或负数时返回 E_FIELD_OUT_OF_RANGE，不静默取默认",
    "config": "config validate 读到非法 agents.json 时返回 E_FIELD_OUT_OF_RANGE，且不写任何文件",
    "channel_adapter": "custom-cli 模板出现六个合法占位符之外的 {input} 时返回 E_FIELD_OUT_OF_RANGE，不下发命令",
    "worker_status": "status.json 的 phase 不在闭集内时返回 E_FIELD_OUT_OF_RANGE，不写半份文件",
    "worker_notifier": "终态不在七种闭集内时返回 E_FIELD_OUT_OF_RANGE，且不写 inbox 信封",
    "worker": "worker run 的 stage 由工具给，worker 自报不符时返回 E_FIELD_OUT_OF_RANGE 且不写 dispatch.started",
    "ledger_view": "ledger view --tier 收到 1|2 之外的取值时返回 E_FIELD_OUT_OF_RANGE，不读 L3/L4",
    "deferred_resume": "resume_after 指向不存在的任务 id 时返回 E_FIELD_OUT_OF_RANGE，不生成恢复提示",
}

FORBIDDEN = ["prd/**", "arch/ARCH-0001*.md", "drawings/DRW-*.md", "ledger/**", "reviews/**",
             "docs/prd-contract-baseline.json", "review_debt.py", "arch_ratchet.py",
             "closure_model.py", "portability.py"]
CEILINGS = {"file_lines": 900, "method_lines": 150, "type_members": 24}


#: 干跑指出的「装配缺口」：这几个模块必须同时改既有文件，否则 AC 的机检条款没有落点。
EXTRA = {
    "T01": {
        "deliverables": [{
            "id": "D-03", "kind": "artifact", "name": "src/codist/review.py",
            "shape": "`codist.review run` 在**调用通道之前**裁决自审轮次：读 agents_config.resolve 的有效上限，"
                     "超限即拒跑并落 max_rounds_reached（AC-193/c3）",
            "req_refs": ["REQ-167"],
            "infrastructure": {"owner": "agents_config", "reason": "T01 为 AC-193/c3 在 run 入口增裁决点"},
            "produces": [{"kind": "symbol", "ref": "review#self_review_round_limit"}],
        }],
        "modified": [{"path": "src/codist/channel_probe.py", "fields": [],
                      "reason": "T01 增 WorkerPlanMissing 子类，让「没有 plan」与「配置非法」可区分（REQ-167/AC-193）"},
                     {"path": "src/codist/review_channel.py", "fields": [],
                      "reason": "T01 把自审轮次拒绝接进通道调用前的路径（REQ-167/AC-193/c3）"},
                     {"path": "src/codist/review.py", "fields": [],
                      "reason": "T01 在 review.run 调通道前增「第 N+1 轮拒绝并落 max_rounds_reached」（AC-193/c3）"}],
    },
    "T05": {
        "deliverables": [{
            "id": "D-02", "kind": "artifact", "name": "src/codist/ledger.py",
            "shape": "在既有 rotate/verify/recover 之外增 `view --tier {1,2}` 子命令，参数校验后委派 ledger_view.build_tier，不新增写路径",
            "req_refs": ["REQ-164"],
            "infrastructure": {"owner": "ledger_view", "reason": "T05 为 REQ-164 增只读子命令"},
            "produces": [{"kind": "symbol", "ref": "ledger#view"}],
        }],
        "modified": [{"path": "src/codist/ledger.py", "fields": [],
                      "reason": "T05 增 view 子命令并接 ledger_view"}],
    },
    "T06": {
        "deliverables": [{
            "id": "D-02", "kind": "artifact", "name": "src/codist/flow_model.py",
            "shape": "`dispatch.skipped` 的事件形状（flow_model 的事件字段表）增可选 `resume_after`（依赖任务 id），形状校验：必须是本图内的已知任务 id，"
                     "未填的既有记录只读兼容；不写第二份状态真值",
            "req_refs": ["REQ-165"],
            "infrastructure": {"owner": "deferred_resume", "reason": "T06 为 REQ-165 增落账字段"},
            "produces": [{"kind": "symbol", "ref": "flow_model#resume_after"}],
        }],
        "modified": [{"path": "src/codist/flow_model.py", "fields": [],
                      "reason": "T06 给 dispatch.skipped 的事件形状增可选 resume_after（REQ-165）"}],
    },
    "T07": {
        "deliverables": [{
            "id": "D-02", "kind": "artifact", "name": "src/codist/codes.py",
            "shape": "登记 `BLOCK_ROUTE_MISMATCH`（stage 由工具给、worker 自报不符即拒）与 worker 侧新码，"
                     "每条带可执行 fix，不删既有码",
            "req_refs": ["REQ-160"],
            "infrastructure": {"owner": "worker", "reason": "T07 登记 REQ-160 的路由拒绝码"},
            "produces": [{"kind": "symbol", "ref": "codes#BLOCK_ROUTE_MISMATCH"}],
        }],
        "modified": [{"path": "src/codist/codes.py", "fields": [],
                      "reason": "T07 登记 BLOCK_ROUTE_MISMATCH 与可执行 fix（REQ-160）"}],
    },
}

#: 干跑要求的「装配真实性」：worker 必须真的按这条链调用，而不是只写 consumes。
T07_CHAIN = ("worker.run 依序调用 agents_config.resolve → channel_adapter.execute → "
             "worker_status.write_status → worker_notifier.deliver，并在组装上下文时调用 "
             "ledger_view.build_tier（L1 内联 / L2 按活跃事项）与 deferred_resume.resume_hint")


def prd_acs() -> dict[str, dict]:
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
    return {a["ac_id"]: a for a in block["acceptance"]}


def cases_of(ac: dict) -> list[tuple[str, str]]:
    v = ac.get("verify") or {}
    if v.get("kind") == "cases":
        return [(c["id"], c["cmd"]) for c in v.get("cases") or []]
    if v.get("cmd"):
        return [("c1", v["cmd"])]
    return []


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    base = json.loads(re.search(r"```codist-drawing\n(.*?)\n```",
                                (ROOT / "drawings" / "DRW-0022.md").read_text(encoding="utf-8"),
                                re.S).group(1))
    acs = prd_acs()
    modules, entrypoints, wiring, tasks, handover = [], [], [], [], []
    n = 0
    for tid, mods, reqs, ac_ids, test_cls in PLAN:
        pairs: list[tuple[str, str, str]] = []
        for ac_id in ac_ids:
            for case, cmd in cases_of(acs[ac_id]):
                pairs.append((ac_id, case, cmd))
        if not pairs:
            raise SystemExit(f"{tid} 无 case")
        test_file = f"tests/{test_cls.split('.')[1]}.py"

        # 每个模块一条 EP + 一条 wiring；invoke 取该任务的一条真实 case 命令
        for k, (mid, layer, resp, why) in enumerate(mods):
            n += 1
            ep = f"EP-{n:02d}"
            ac_id, case, cmd = pairs[k % len(pairs)]
            modules.append({"id": mid, "layer": layer, "path_prefix": f"src/codist/{mid}.py",
                            "responsibility": resp, "change_reason": why})
            entrypoints.append({"id": ep, "kind": "test", "created_by": tid, "invoke": cmd,
                                "auth": "none", "limits": {"timeout_s": 180},
                                "e2e": {"cmd": cmd, "expect_exit": 0}})
            wiring.append({"id": f"W-{n:02d}", "from": f"entrypoint:{ep}", "to": SYMBOLS[mid],
                           "negative_case": NEGATIVE[mid],
                           "e2e": {"cmd": cmd, "expect_exit": 0},
                           "negative": {"cmd": (pairs[1][2] if tid in ("T01", "T02") and len(pairs) > 1
                                        else pairs[-1][2]), "expect_exit": 0,
                                        "error_code": "E_FIELD_OUT_OF_RANGE"}})

        ep0 = [e["id"] for e in entrypoints if e["created_by"] == tid][0]
        steps = [{"n": 1,
                  "do": f"写 {test_file} 的 red 探针：{', '.join(m[0] for m in mods)} 与 {', '.join(ac_ids)} 的机检条款尚未实现",
                  "intent": "red",
                  "expect": f"AssertionError: {pairs[0][0]}/{pairs[0][1]} 尚未实现（测试文件未建时为 ImportError，两者都算 red）；entrypoint:{ep0} 尚未接线；{test_file} 与 src/codist/{mods[0][0]}.py 都不存在",
                  "run": {"id": "C-01", "cmd": pairs[0][2], "expect_exit": 1}}]
        expected = []
        for idx, (ac_id, case, cmd) in enumerate(pairs, start=2):
            cid = f"C-{idx:02d}"
            steps.append({"n": idx,
                          "do": f"实现 {', '.join(m[0] for m in mods)} 并使 {ac_id}/{case} 成立",
                          "intent": "green",
                          "expect": f"{cmd} 退出 0，{ac_id}/{case}；{test_file} 与 src/codist/{mods[0][0]}.py 由本任务创建",
                          "run": {"id": cid, "cmd": cmd, "expect_exit": 0}})
            expected.append({"id": f"X-{idx - 1:02d}", "kind": "machine", "run": cid,
                             "assert": f"{ac_id}/{case}：" + str(acs[ac_id].get("criterion", "")).split("；")[0][:240]})

        deliverables = []
        for k, (mid, _l, resp, _w) in enumerate(mods):
            item = {
                "id": f"D-{k + 1:02d}", "kind": "artifact", "name": f"src/codist/{mid}.py",
                "shape": f"{mid}：{resp[:170]}", "req_refs": list(reqs),
                "infrastructure": {"owner": mid, "reason": f"{tid} 新建的 M8a 模块"},
                "produces": [{"kind": "symbol", "ref": SYMBOLS[mid]}],
            }
            if tid == "T07":
                item["consumes"] = [{"kind": "symbol", "ref": SYMBOLS[m]}
                                     for m in ["agents_config", "config", "channel_adapter",
                                               "worker_status", "worker_notifier",
                                               "ledger_view", "deferred_resume"]]
            if mid in NOT_CONSUMED:
                item["not_consumed"] = {"owner": mid, "reason": NOT_CONSUMED[mid]}
            deliverables.append(item)
        test_item = {
            "id": f"D-{len(mods) + 1:02d}", "kind": "artifact", "name": test_file,
            "shape": f"{test_cls} 离线测试：逐条覆盖 {', '.join(ac_ids)} 的 verify cases，fake 通道与临时 CODIST_HOME，不碰真实用户主目录",
            "req_refs": list(reqs),
            "infrastructure": {"owner": mods[0][0], "reason": f"{tid} 的离线测试夹具"},
        }
        consumed = [{"kind": "symbol", "ref": SYMBOLS[m]} for m in CONSUMES.get(tid, [])]
        if consumed:
            test_item["consumes"] = consumed
        deliverables.append(test_item)
        for extra in EXTRA.get(tid, {}).get("deliverables", []):
            item = copy.deepcopy(extra)
            # 改既有文件的交付物只登记 infrastructure + modified，不 produces 图外符号，
            # 也不占 consumes（否则 produces 指向图内不存在的模块、consumes 指向未产的符号）。
            item.pop("produces", None)
            item.pop("consumes", None)
            item["id"] = f"D-{len(deliverables) + 1:02d}"
            deliverables.append(item)

        tasks.append({
            "task_id": tid,
            "title": f"{', '.join(m[0] for m in mods)}：落地 {', '.join(ac_ids)}"[:80],
            "kind": "build",
            "depends_on": ([] if tid == "T01"
                           else (["T01", "T02", "T03", "T04", "T05", "T06"] if tid == "T07"
                                 else [f"T{int(tid[1:]) - 1:02d}"])),
            "order_reason": f"{', '.join(m[0] for m in mods)} 依赖前序任务的配置/通道面先成立；T01 建配置面，T05 编排其余模块",
            "prerequisite": ["prd_registered(PRD-0001,37)"],
            "steps": steps,
            "done_when": {"evidence": [s["run"]["id"] for s in steps],
                          "fail": [f"未实现 {', '.join(m[0] for m in mods)} 就改 {', '.join(ac_ids)} 相关既有模块",
                                   "把允许写集写进派工合同或沙箱",
                                   "用同一份测试同时通过 red 与 green（red 步必须真的失败）"]},
            "expected": expected,
            "must_not": ["不得修改 prd/**、arch/ARCH-0001*.md、drawings/DRW-*.md、ledger/**、reviews/**",
                         "不得为通过检查而放宽任何既有校验器",
                         "不得把配置值或阈值硬编码在模块常量里"],
            "deliverables": deliverables,
            "traces": {"prd": dict(PRD), "req_refs": list(reqs), "ac_refs": list(ac_ids)},
            "touches": ["contract"],
            "declarations": {
                "authority_of": [SYMBOLS[m[0]] for m in mods],
                "owners": [], "writes": [], "modified": [copy.deepcopy(x) for x in EXTRA.get(tid, {}).get("modified", [])],
                "created": ([{"path": f"src/codist/{m[0]}.py", "reason": f"{tid} 新建 {m[0]}"} for m in mods]
                            + [{"path": test_file, "reason": f"{tid} 新建 {', '.join(ac_ids)} 的离线测试"}]),
                "contracts": copy.deepcopy(base["tasks"][0]["declarations"]["contracts"]),
                "time": {"clock": f"{mods[0][0]} 的 today/now 由调用方注入，不读系统墙钟",
                         "tz": "Asia/Shanghai", "snapshot": "注入时刻与事件 at 比较"},
                "determinism": {"sort_keys": True, "clock": "注入时钟",
                                "input_hash": "输入按 canonical 逐字节哈希"},
                "error_taxonomy": ["business_reject", "input_error"],
            },
        })
        handover.append({"module": mods[0][0], "to_drawing": DRW, "to_task": tid,
                         "capability_ref": f"dispatch/{DRW}/{tid}/prompt.md"})
        for extra in mods[1:]:
            handover.append({"module": extra[0], "to_drawing": DRW, "to_task": tid,
                             "capability_ref": f"dispatch/{DRW}/{tid}/prompt.md"})

    block = copy.deepcopy(base)
    block.update({
        "drawing_id": DRW, "revision": 4,
        "title": "M8a：worker 工具化（配置、通道、入口、状态与通知、账本 L1/L2）"[:80],
        "milestone": "M8", "prd": dict(PRD), "entry": "T01",
        "scope": {"req_refs": ["REQ-160", "REQ-161", "REQ-162", "REQ-163", "REQ-164",
                               "REQ-165", "REQ-167", "REQ-168"],
                  "ac_refs": ["AC-186", "AC-187", "AC-188", "AC-189", "AC-190",
                              "AC-191", "AC-193", "AC-194"]},
        "forbidden": list(FORBIDDEN),
        "architecture": {"arch": dict(ARCH), "layers": base["architecture"]["layers"],
                         "modules": modules,
                         "forbidden_edges": base["architecture"]["forbidden_edges"],
                         "ceilings": dict(CEILINGS), "entrypoints": entrypoints, "wiring": wiring},
        "tasks": tasks, "handover": handover,
    })
    block.pop("confirmation", None)
    digest = declarations.drawing_hash(block)
    block["confirmation"] = {"by": "supervisor", "at": "2026-11-23T15:20:00+08:00",
                             "capability_ref": "operator@2026-11-23T01:45+08:00:M8-NIGHT-AUTOSIGN",
                             "drawing_hash": digest}
    (OUT / "drawing-block.json").write_text(
        json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"v3: tasks={len(tasks)} modules={len(modules)} eps={len(entrypoints)} "
          f"wiring={len(wiring)} hash={digest[:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
