"""DRW-0021 rev1 出图脚本：生成机器块与正文，签名 hash 由同一份 block 重算。

只写 `drawings/DRW-0021.md`。不注册、不写实现、不 Git。
用法：`PYTHONPATH=src py dispatch/DRW-0021/build_drawing.py`
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from codist.declarations import drawing_hash

ROOT = Path(__file__).resolve().parents[2]

PRD = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}
TRACE_PRD = dict(PRD)

PREREQ_COMMON = [
    "prd_registered(PRD-0001,33)",
    "milestone_confirmed(M7)",
]
# 跨图依赖：DRW-0020 交付的 worker 运行时模块。谓词闭集只有四种，task_accepted 只认本图
# 任务 id、depends_on 的跨图写法要求目标图已注册，两路都不能在并行出图时成立；包谓词
# 既合法、又能在 DRW-0020 交付前真实为假，是唯一不撒谎的跨图前置。
PREREQ_WORKER = [
    "package_installed(codist.worker_config)",
    "package_installed(codist.worker_receipt)",
    "package_installed(codist.worker_runtime)",
]

LAYERS = [
    {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"],
    },
    {
        "id": "service",
        "may_depend_on": ["domain", "io"],
        "must_not_depend_on": ["cli", "adapter", "agent"],
    },
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {
        "id": "cli",
        "may_depend_on": ["service", "domain", "io"],
        "must_not_depend_on": ["adapter", "agent"],
    },
]

MODULES = [
    {
        "id": "channel_probe",
        "layer": "io",
        "path_prefix": "src/codist/channel_probe.py",
        "responsibility": "按 worker_type 读通道组（供应商+模型+思考强度+通道，可继承全局默认），按优先级串行探针；第一个通过即用，全失败只写 dispatch.deferred（不写 started/ended、不耗预算），并回报实际组 id 与 config_digest",
        "change_reason": "M7/REQ-145：agent 通道只剩评审侧的一套散装约定，worker 侧没有按类型的组、优先级与探针；全失败时还会被当成一次正式派发",
    },
    {
        "id": "submit",
        "layer": "service",
        "path_prefix": "src/codist/submit.py",
        "responsibility": "每类 worker 的固定阶段序列与越级拒绝；提交内容（制品类=草稿/评审报告/findings/收据，代码=代码+收据）；@2 报告与内容哈希绑定、P0/P1 归零与 P2 显式移交；review type 与 worker_type 匹配；代码 worker 在 reviewing 补齐 code 报告",
        "change_reason": "M7/REQ-142、REQ-143：现在没有「提交」这件事，report.md 与督导人工验收就是全部，越级与 stale 都判不了",
    },
    {
        "id": "activation",
        "layer": "service",
        "path_prefix": "src/codist/activation.py",
        "responsibility": "drawing.activated 的写入与判定：幂等键 (drawing id, revision)，同版本重复激活只留一条有效，旧版激活不放行新版本；未激活图纸不得派代码 worker（干跑豁免）；触发器可换而事件与门不变",
        "change_reason": "M7/REQ-150：现在图纸注册完就能派代码 worker，「哪一版已开工」没有可核事实",
    },
    {
        "id": "dry_run",
        "layer": "service",
        "path_prefix": "src/codist/dry_run.py",
        "responsibility": "制品类干跑的只读 runner 与 dispatch/<图>/dry-run.md：artifact_kind=drawing、stage=已出图未开工、runner 只读；豁免「必须已激活」与 current 任务前置；回报任务边界/判据映射/缺口；记录绑定图纸内容哈希与 at，不写仓库、不提交、review 记 not_applicable",
        "change_reason": "M7/REQ-144：REQ-44 只要求「签署前干跑」，没写由谁跑、跑到哪、记录绑什么",
    },
    {
        "id": "teaching",
        "layer": "domain",
        "path_prefix": "src/codist/teaching.py",
        "responsibility": "里程碑收口前的教学增量与冷启动复跑证据判定：踩坑条目必须对到 skill/文档的真实行、写清改了哪几行、复跑撞墙次数（首次里程碑记录冷启动基线，后续必须与上轮对比）；缺一项拒绝收口；零踩坑需写明并列出复查行；教学债与 P2 债同形状（owner+到期）",
        "change_reason": "M7/REQ-152：教学没有升级入口，收口不会因为「没写回教学」被拒，同样的坑反复撞",
    },
    {
        "id": "dispatch",
        "layer": "service",
        "path_prefix": "src/codist/dispatch.py",
        "responsibility": "派工单次执行 once 与手工触发器 main：探针先于 started、干跑分支、激活前置门；M7 只加手工 activate 子命令，tick 触发归 M8",
        "change_reason": "M7/REQ-144、REQ-150：派工路径要消费探针、干跑豁免与激活门，现有 once 只读 spec 就直接跑 runner",
    },
    {
        "id": "closure",
        "layer": "service",
        "path_prefix": "src/codist/closure.py",
        "responsibility": "收口入口接入教学门：M7 起（含 M7）缺教学增量或复跑证据即拒；M6 及更早的既有收口口径不变",
        "change_reason": "M7/REQ-152：收口只判 P2 债与证据，教学增量没有入口，REQ-152 落不了地",
    },
    {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "事件闭集与能力表：drawing.activated 进闭集且只允许 supervisor 发；payload 形状 {drawing:{id,rev}}；dispatch.deferred / dispatch.started 由 DRW-0020 登记，本图只消费",
        "change_reason": "M7/REQ-150：drawing.activated 现在写不进账本，激活没有可核事实（D-M7-3）",
    },
    {
        "id": "doctor",
        "layer": "cli",
        "path_prefix": "src/codist/doctor.py",
        "responsibility": "doctor 的模块/能力清单：channel_probe / submit / activation / dry_run / teaching 必须出现在 doctor 的自检面里，缺一项即报漂移",
        "change_reason": "M7 回归接线：新模块不进 doctor，环境自检看不到它们，部署漂移无法发现",
    },
]

FORBIDDEN_EDGES = [
    {"from": "domain", "to": "service", "reason": "纯判定层不得编排服务层"},
    {"from": "domain", "to": "cli", "reason": "纯判定层不得依赖入口"},
    {"from": "service", "to": "cli", "reason": "服务层不得依赖入口"},
    {"from": "io", "to": "service", "reason": "io 层不得反向编排服务层"},
    {"from": "io", "to": "cli", "reason": "io 层不得依赖入口"},
]
CEILINGS = {"file_lines": 1200, "method_lines": 200, "type_members": 24}

CHANNELS = "{python} -m unittest tests.test_worker_contract.Channels"
LIFECYCLE = "{python} -m unittest tests.test_worker_contract.Lifecycle"
SUBMIT = "{python} -m unittest tests.test_worker_contract.Submit"
ACTIVATION = "{python} -m unittest tests.test_worker_contract.Activation"
DRYRUN = "{python} -m unittest tests.test_worker_contract.DryRun"
TEACHING = "{python} -m unittest tests.test_worker_contract.Teaching"
CLOSURE_M6 = (
    "{python} -m codist.closure check --milestone M6 "
    "--root tests/fixtures/review/p2-debt/closed"
)
DOCTOR = "{python} -m codist.doctor --skills"
LEDGER = (
    "{python} -m codist.ledger verify --schema "
    "--root tests/fixtures/audit/waived"
)

ENTRYPOINTS = [
    {
        "id": "EP-01",
        "kind": "api",
        "created_by": "T01",
        "invoke": CHANNELS,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "resolution_by": ["T03", "T04"],
        "e2e": {"cmd": CHANNELS, "expect_exit": 0},
    },
    {
        "id": "EP-02",
        "kind": "api",
        "created_by": "T02",
        "invoke": LIFECYCLE,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": LIFECYCLE, "expect_exit": 0},
    },
    {
        "id": "EP-03",
        "kind": "api",
        "created_by": "T02",
        "invoke": SUBMIT,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": SUBMIT, "expect_exit": 0},
    },
    {
        "id": "EP-04",
        "kind": "api",
        "created_by": "T03",
        "invoke": ACTIVATION,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": ACTIVATION, "expect_exit": 0},
    },
    {
        "id": "EP-05",
        "kind": "api",
        "created_by": "T04",
        "invoke": DRYRUN,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": DRYRUN, "expect_exit": 0},
    },
    {
        "id": "EP-06",
        "kind": "api",
        "created_by": "T05",
        "invoke": TEACHING,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": TEACHING, "expect_exit": 0},
    },
    {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T05",
        "invoke": CLOSURE_M6,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": CLOSURE_M6, "expect_exit": 0},
    },
    {
        "id": "EP-08",
        "kind": "cli",
        "created_by": "T06",
        "invoke": DOCTOR,
        "auth": "none",
        "limits": {"timeout_s": 60},
        "e2e": {"cmd": DOCTOR, "expect_exit": 0},
    },
    {
        "id": "EP-09",
        "kind": "cli",
        "created_by": "T03",
        "invoke": LEDGER,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": LEDGER, "expect_exit": 0},
    },
]


def w(id_, from_, to_, e2e_cmd, neg_cmd, neg_code, neg_case, neg_exit=0):
    return {
        "id": id_,
        "from": from_,
        "to": to_,
        "negative_case": neg_case,
        "e2e": {"cmd": e2e_cmd, "expect_exit": 0},
        "negative": {"cmd": neg_cmd, "expect_exit": neg_exit, "error_code": neg_code},
    }


WIRING = [
    w(
        "W-01", "entrypoint:EP-01", "channel_probe#probe_serial", CHANNELS,
        "{python} -m unittest tests.test_worker_contract.Channels.test_c3",
        "E_FIELD_OUT_OF_RANGE",
        "配置内的组被错序使用：服务端按组索引校验发现「使用组不是优先级里第一个通过的组」，取越界形态拒绝；新码 E_CHANNEL_PRIORITY_MISMATCH 未登记，负例绑已登记的 E_FIELD_OUT_OF_RANGE（见 §7.1）",
    ),
    w(
        "W-02", "entrypoint:EP-01", "dispatch#once", CHANNELS,
        "{python} -m unittest tests.test_worker_contract.Channels.test_c4",
        "E_CAPABILITY",
        "worker 自己请求改通道：能力表拒绝并留 capability.denied（E_CAPABILITY 是账本既有能力拒绝码）",
    ),
    w(
        "W-03", "entrypoint:EP-02", "submit#stage_chain", LIFECYCLE,
        "{python} -m unittest tests.test_worker_contract.Lifecycle.test_c4",
        "E_REVIEW_RECORD_STALE",
        "同一阶段链上提交后改内容：阶段链按 stale 拒绝（真实返回的既有码）；越级本身在 AC-167/c3 由 E_STAGE_SKIP 验收，见 §7.1",
    ),
    w(
        "W-04", "entrypoint:EP-03", "submit#submit_gate", SUBMIT,
        "{python} -m unittest tests.test_worker_contract.Submit.test_c6",
        "E_REVIEW_RECORD_STALE",
        "提交后制品内容哈希与报告绑定值不符：stale 拒绝（报告不得为改过的内容背书）",
    ),
    w(
        "W-05", "entrypoint:EP-04", "activation#activate", ACTIVATION,
        "{python} -m unittest tests.test_worker_contract.Activation.test_c4",
        "E_CAPABILITY",
        "非督导角色发起 drawing.activated：能力表拒绝（drawing.activated 只允许 supervisor）",
    ),
    w(
        "W-06", "entrypoint:EP-04", "dispatch#main", ACTIVATION,
        "{python} -m codist.dispatch activate --drawing DRW-0001",
        "E_FIELD_MISSING",
        "activate 缺 --revision：工具在写账本前按 E_FIELD_MISSING 退 2（不走 argparse 用法错误）；AC-175/c1 的 E_DRAWING_NOT_ACTIVE 语义留在 X-01（新码未登记，见 §7.1）", 2
    ),
    w(
        "W-07", "entrypoint:EP-05", "dry_run#run", DRYRUN,
        "{python} -m unittest tests.test_worker_contract.DryRun.test_c2",
        "E_CAPABILITY",
        "干跑 runner 带写权：越权 runner 被能力判定拒（干跑只能只读）",
    ),
    w(
        "W-08", "entrypoint:EP-06", "teaching#require_increment", TEACHING,
        "{python} -m unittest tests.test_worker_contract.Teaching.test_c1",
        "E_FIELD_MISSING",
        "收口材料缺教学增量：教学门按必填段缺失拒绝收口",
    ),
    w(
        "W-09", "entrypoint:EP-07", "closure#check", CLOSURE_M6,
        "{python} -m unittest tests.test_worker_contract.Teaching.test_c2",
        "E_FIELD_OUT_OF_RANGE",
        "踩坑条目对不到文档真实行（行号越界/文档不存在）：按取值无效拒绝",
    ),
    w(
        "W-10", "entrypoint:EP-08", "doctor#check_skills", DOCTOR,
        "{python} -m unittest tests.test_worker_contract.Regression.test_c1",
        "E_DOCTOR_MISSING",
        "doctor 的三者一致性清单缺项（5 个新模块任一缺席）：按既有 E_DOCTOR_MISSING 报漂移；测试内部断言拒绝成立",
    ),
    w(
        "W-11", "entrypoint:EP-09", "ledger_core#validate_payload", LEDGER,
        "{python} -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad",
        "E_LEDGER_SCHEMA",
        "drawing.activated 的 payload 缺 drawing.rev：账本按 schema 拒绝（夹具 tests/fixtures/m7/events-bad/，封套合法、只缺该字段）",
        neg_exit=2,
    ),
    w(
        "W-12", "dispatch#once", "channel_probe#probe_serial", CHANNELS,
        "{python} -m unittest tests.test_worker_contract.Channels.test_c2",
        "E_FIELD_MISSING",
        "全失败时 deferred 形状写缺（缺 tried_groups 或 reason）必须被拒；同一条测试同时断言没有 started/ended",
    ),
    w(
        "W-13", "dispatch#main", "activation#activate", ACTIVATION,
        "{python} -m unittest tests.test_worker_contract.Activation.test_c4",
        "E_CAPABILITY",
        "非督导角色发 activate：与 W-05 共用同一条命令（同为 activation#activate 的负例），能力表拒绝",
    ),
    w(
        "W-14", "dispatch#once", "activation#require_active", ACTIVATION,
        "{python} -m unittest tests.activation.require_active.probe",
        "E_LEDGER_SCHEMA",
        "探针造一条 schema 非法的 drawing.activated（缺 drawing.rev），断言 dispatch.once 调 require_active 时在激活读取处拒绝（E_LEDGER_SCHEMA）；未激活的 E_DRAWING_NOT_ACTIVE 原义留在 X-01 与 §7.1",
    ),
    w(
        "W-15", "dispatch#once", "dry_run#run", DRYRUN,
        "{python} -m unittest tests.test_worker_contract.DryRun.test_c4",
        "E_CAPABILITY",
        "干跑尝试写仓库：只读 runner 越权，按能力拒绝",
    ),
    w(
        "W-16", "closure#check", "teaching#require_increment", TEACHING,
        "{python} -m unittest tests.test_worker_contract.Teaching.test_c4",
        "E_REVIEW_DEBT_SHAPE",
        "教学债缺 owner 或到期：与 P2 债同一形状码拒绝，不得无主挂债",
    ),
]

HANDOVER = [
    ("channel_probe", "T01"),
    ("submit", "T02"),
    ("activation", "T03"),
    ("dry_run", "T04"),
    ("teaching", "T05"),
    ("dispatch", "T03"),
    ("closure", "T05"),
    ("ledger_core", "T06"),
    ("doctor", "T06"),
]


def step(n, do, intent, expect, run_id, cmd, expect_exit):
    return {
        "n": n,
        "do": do,
        "intent": intent,
        "expect": expect,
        "run": {"id": run_id, "cmd": cmd, "expect_exit": expect_exit},
    }


TASKS = [
    {
        "task_id": "T01",
        "title": "通道配置与串行探针：按 worker_type 的组、优先级探针、全失败落 dispatch.deferred",
        "kind": "build",
        "depends_on": [],
        "order_reason": "唯一无依赖任务：组形状、config_digest 与探针顺序是 T02/T03/T04 派发路径的共同输入；先把「用哪一组、失败落到哪」定死，后面的提交门与激活门才有同一份事实可消费",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "先写 Channels 的 red 探针：通道组、优先级与 deferred 落点都还没有实现",
                "red",
                "AssertionError: test_c1 期待前两组探针失败后用第三组并记录组 id；entrypoint:EP-01 的串行探针尚未接线",
                "C-01", CHANNELS, 1,
            ),
            step(
                2,
                "跑 Channels 全量：优先级串行、全失败 deferred、组记录与配置拒绝",
                "green",
                "tests.test_worker_contract.Channels 退出 0，AC-170/c1 AC-170/c2 AC-170/c3 AC-170/c4",
                "C-02", CHANNELS, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02"],
            "fail": [
                "前两组探针失败就放弃、或跳过探针直接按第一组派发：第三条显然能用，但「第一个通过即用」已经被跳过，不算完成",
                "全失败仍写 dispatch.started/ended 并计一次消费：事件看起来齐全，预算与重试口径已被污染，不算完成",
                "报告或收据只写「用了某通道」不写实际组 id 与提示词哈希：事后对不上到底走的是哪一组，不算完成",
                "让 worker 自己选组或在提示词里改通道配置：跑通也不算完成，配置选择权只在督导侧",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-02",
                "assert": "前两组失败、第三组通过时实际使用第三组并把组 id 写进报告与收据；全失败只落 dispatch.deferred（tried_groups/reason 齐全），无 started/ended、不耗任何一层预算；实际使用组与配置优先级不符被拒；worker 请求改通道被拒并留 capability.denied",
            },
        ],
        "must_not": [
            "不得为 worker 侧另造一套通道机制：`channel_probe` 是评审与 worker 共用的唯一探针实现，`review_channel` 只做调用适配（本图不改它的符号）；收据必须写清「同一函数、两组配置」的对账",
            "不得在全失败时写 started/ended、计 attempts 或消耗预算；退避只由 deferred.at 的 fold 推算",
            "不得让 worker 改配置、选组或覆盖 config_digest；组的选择与记录只由督导侧工具写",
            "不得把通道组写成只有「供应商+模型」两项：思考强度与通道也是组的一部分，缺一项就不是同一个组",
        ],
        "deliverables": [
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "src/codist/channel_probe.py",
                "shape": "读取 worker/<type> 的通道组（可继承全局默认），每组 {vendor,model,effort,channel}；按优先级串行探针，第一个通过即返回 {group_id,config_digest}；全失败写 dispatch.deferred{dispatch_id,worker_type,artifact_kind,stage,tried_groups,reason}，绝不写 started/ended。这是评审与 worker 共用的唯一探针实现：`review_channel` 只做调用适配，不复制优先级算法（参数化边界写进收据）",
                "req_refs": ["REQ-145"],
                "produces": [{"kind": "symbol", "ref": "channel_probe#probe_serial"}],
                "infrastructure": {
                    "owner": "channel_probe",
                    "reason": "T01 的源码交付物归模块 channel_probe；本图只登记归宿与符号，产物消费关系由 ARCH 与实现承担",
                },
            },
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "src/codist/dispatch.py",
                "shape": "once 在 requested 之后、started 之前调用 channel_probe；started 带实际组 id / runner.effort / config_digest / prompt_sha256；探针全失败只写 dispatch.deferred{dispatch_id,worker_type,artifact_kind,stage,tried_groups,reason}——deferred 没有「实际组」，也不写 started/ended",
                "req_refs": ["REQ-145"],
                "produces": [{"kind": "symbol", "ref": "dispatch#once"}],
                "infrastructure": {
                    "owner": "dispatch",
                    "reason": "T01 对 dispatch.once 的增量交付；模块归属仍按 ARCH 的 dispatch 组件登记",
                },
            },
            {
                "id": "D-03",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 Channels 类 c1…c4：优先级串行（前两组失败用第三组）、全失败 deferred 且无 started/ended、使用组与优先级不符被拒、worker 改通道被拒并留 capability.denied；类内另补一条接缝：评审入口与 worker 入口对同一配置调用同一 probe 函数、得到同一 group_id（证明没有第二套实现）；断言退出码与账本/收据副作用，不用 skipTest 或空断言",
                "req_refs": ["REQ-145"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T01",
                    "reason": "T01 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 Channels 类（见 §3）",
                },
            },
            {
                "id": "D-05",
                "kind": "artifact",
                "name": "src/codist/review_channel.py",
                "shape": "把评审侧的串行探针循环改成调用 channel_probe.probe_serial（同一函数、两组配置），不复制优先级算法；只改调用点，不改 argue/退避的既有符号",
                "req_refs": ["REQ-145"],
                "infrastructure": {
                    "owner": "T01",
                    "reason": "T01 对 review_channel 的调用适配增量；模块归属仍按 ARCH 的 adapters 组件登记",
                },
            },
            {
                "id": "D-04",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T01/receipt.md",
                "shape": "逐条命令与退出码、实际组 id 与 config_digest、deferred 的 try 列表，以及 red 探针在施工前的失败原文",
                "req_refs": ["REQ-145"],
                "infrastructure": {
                    "owner": "T01",
                    "reason": "T01 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {"prd": TRACE_PRD, "req_refs": ["REQ-145"], "ac_refs": ["AC-170"]},
        "touches": ["config", "contract", "time", "errors"],
        "declarations": {
            "authority_of": ["channel_probe#probe_serial", "dispatch#once"],
            "created": [
                {
                    "path": "tests/test_worker_contract.py",
                    "reason": "DRW-0020 首建该测试文件；本图自 T01 起追加 Channels / Submit / Activation / DryRun / Teaching / Regression 类，路径归属按最早声明登记（见 §3）",
                }
            ],
            "config": [
                {
                    "name": "worker/channels",
                    "source": "worker/<type> 的通道配置，可继承全局默认；只读加载，运行时校验",
                    "default": "deepseek-account / deepseek-flash / high / dsh-session",
                    "runtime": "派发前按优先级探针，输出实际组 id、config_digest 与提示词哈希；失败只落 deferred",
                }
            ],
            "contracts": [
                {"name": "codist/worker-receipt@1", "version": "1", "breaking": False},
            ],
            "time": {
                "clock": "deferred.at / started.at 由命令行注入的带时区 ISO-8601，不读墙钟",
                "tz": "Asia/Shanghai",
                "snapshot": "探针结果只写事件封套 at，payload 不另存时间戳；退避由 fold 从 deferred.at 推算",
            },
            "error_taxonomy": ["business_reject", "input", "retryable"],
        },
    },
    {
        "task_id": "T02",
        "title": "提交合同与提交门：阶段序列、四件套、@2 报告与内容哈希、P0/P1/P2、review type、代码 reviewing 补齐",
        "kind": "build",
        "depends_on": ["T01"],
        "order_reason": "提交门要判「这份提交的配置是不是派发时那一次」，而派发事实（实际组、提示词哈希、config_digest）由 T01 写；先有派发身份，再判提交完整",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "先写 Lifecycle 的 red 探针：阶段序列与提交合同还没有实现",
                "red",
                "AssertionError: test_c2 期待 PRD 阶段缺评审报告时提交被拒；entrypoint:EP-02 的阶段序列尚未接线",
                "C-01", LIFECYCLE, 1,
            ),
            step(
                2,
                "跑 Lifecycle 全量：讨论豁免、缺报告、越级、stale、签署不判 stale、代码 reviewing 补齐",
                "green",
                "tests.test_worker_contract.Lifecycle 退出 0，AC-167/c1 AC-167/c2 AC-167/c3 AC-167/c4 AC-167/c5 AC-167/c6 AC-167/c7",
                "C-02", LIFECYCLE, 0,
            ),
            step(
                3,
                "先写 Submit 的 red 探针：提交门对 findings 的处理条件还没有实现",
                "red",
                "AssertionError: test_c2 期待 P1 未闭环时提交被拒；entrypoint:EP-03 的提交门尚未接线",
                "C-03", SUBMIT, 1,
            ),
            step(
                4,
                "跑 Submit 全量：无报告、P0/P1 未清、讨论豁免、argue、waive、stale、P2 移交与未接收",
                "green",
                "tests.test_worker_contract.Submit 退出 0，AC-168/c1 AC-168/c2 AC-168/c3 AC-168/c4 AC-168/c5 AC-168/c6 AC-168/c7 AC-168/c8 AC-168/c9 AC-168/c10 AC-168/c11",
                "C-04", SUBMIT, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02", "C-03", "C-04"],
            "fail": [
                "只按「有没有 report 字段」放行：报告在、哈希不符也过门，等于让改过的制品带着旧评审注册，不算完成",
                "P1 还在、或 argue 未裁决就先收 P2 债放行：债务清单好看，处理条件没达成，不算完成",
                "把讨论阶段也要求 @2 报告（或把代码 worker 塞进提交门）：两个方向各错一半，不算完成",
                "提交之后签署时又判一次 stale：签署只改 confirmation，若把 signing 当内容变化，合法路径永远走不通",
                "代码 worker 在 reviewing 结束前 accepted：报告还没补齐就受理，AC-167/c7 没兑现",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-02",
                "assert": "讨论阶段无报告可提交（review=not_applicable）；PRD 阶段缺报告被拒；类型匹配但越级（跳过本类型第一阶段）被拒；提交后改内容 stale 拒；提交→签署→注册合法路径通过；签署只改 confirmation 不判 stale；代码无报告提交进 completed、reviewing 补齐报告后才 accepted",
            },
            {
                "id": "X-02",
                "kind": "machine",
                "run": "C-04",
                "assert": "需评审阶段无 @2 报告被拒；P0 与 P1 未清各自被拒；讨论阶段豁免放行；argue 未裁决被拒；worker 发 review.waived 被拒并记 capability.denied；报告与内容哈希不符 stale 拒；worker 自挂 P2 债被拒；P2 齐备且督导已接收落账才放行；P2 漏 finding 或债务缺 owner/到期被拒；申请齐全但督导未接收落账被拒",
            },
        ],
        "must_not": [
            "不得把提交门套到代码 worker 上：代码 worker 的提交只带代码与收据，报告与 findings 在 reviewing 补齐后才 accepted",
            "不得让 worker 自己挂 P2 债、自己写 owner/到期，或把 argue 未裁决的 finding 当已处置",
            "不得接受 @1 报告或与内容哈希不符的报告；waive 只有督导能发",
            "不得为提交门另写一套 P0–P3 判定：复用 review_checks.gates 的同一口径（跨图消费；本图不声明 review_checks 模块与符号，避免与 DRW-0016 的属主重复，消费事实由 Submit 测试在施工轮证明）",
            "不得把签署当成内容变更：签署只改 confirmation，不改评审绑定的内容哈希",
        ],
        "deliverables": [
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "src/codist/submit.py",
                "shape": "stage_chain：四类 worker 的固定阶段序列与越级拒绝；submit_gate：提交内容按类型判（制品类=草稿/评审报告/findings/收据，代码=代码+收据）、@2 报告与内容哈希绑定、P0/P1 归零、P2 需显式移交并由督导接收落账、argue 未裁决视为未达成、review type 与 worker_type 匹配；代码 worker 返回 completed 并在 reviewing 补齐 code 报告后才允许 accepted",
                "req_refs": ["REQ-142", "REQ-143"],
                "produces": [
                    {"kind": "symbol", "ref": "submit#stage_chain"},
                    {"kind": "symbol", "ref": "submit#submit_gate"},
                ],
                "infrastructure": {
                    "owner": "submit",
                    "reason": "T02 的源码交付物归模块 submit；本图只登记归宿与符号，产物消费关系由 ARCH 与实现承担",
                },
            },
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 Lifecycle 类 c1…c7 与 Submit 类 c1…c11：按 AC 的判据构造夹具（报告、收据、findings、债务），断言退出码与账本副作用；断言 stale/缺报告/越级/移交未接收等每个拒绝点，不用 skipTest 或空断言。类内另补三条不占 case 编号的接缝测试：review type 与 worker_type 不匹配、缺收据不得提交、收据 config 摘要与 dispatch.requested 的 config_digest 不一致",
                "req_refs": ["REQ-142", "REQ-143"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T02",
                    "reason": "T02 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 Lifecycle / Submit 类",
                },
            },
            {
                "id": "D-03",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T02/receipt.md",
                "shape": "逐条命令与退出码、11 条 Submit case 与 7 条 Lifecycle case 的对照、stale 的哈希前后值、P2 移交与接收的两条落账引用",
                "req_refs": ["REQ-142", "REQ-143"],
                "infrastructure": {
                    "owner": "T02",
                    "reason": "T02 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {
            "prd": TRACE_PRD,
            "req_refs": ["REQ-142", "REQ-143"],
            "ac_refs": ["AC-167", "AC-168"],
        },
        "touches": ["contract", "state", "errors"],
        "declarations": {
            "authority_of": ["submit#stage_chain", "submit#submit_gate"],
            "contracts": [
                {"name": "codist/review@2", "version": "2", "breaking": False},
                {"name": "codist/worker-receipt@1", "version": "1", "breaking": False},
            ],
            "states": [
                {"from": "draft", "to": "submitted", "authority": "REQ-142"},
                {"from": "submitted", "to": "reviewing", "authority": "REQ-142"},
                {"from": "reviewing", "to": "accepted", "authority": "REQ-143"},
            ],
            "error_taxonomy": ["business_reject", "conflict", "input"],
        },
    },
    {
        "task_id": "T03",
        "title": "图纸激活与幂等：drawing.activated、(drawing id, revision) 幂等键、旧版不放行新版、未激活拒派",
        "kind": "build",
        "depends_on": ["T02"],
        "order_reason": "激活绑定的是「已注册的某一版」，而注册前的提交与签署路径由 T02 定；先有提交门，再判哪一版可以开工",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "先写 Activation 的 red 探针：drawing.activated 与幂等键都还没有实现",
                "red",
                "AssertionError: test_c1 期待未激活图纸派代码 worker 被拒；entrypoint:EP-04 的激活门尚未接线",
                "C-01", ACTIVATION, 1,
            ),
            step(
                2,
                "跑 Activation 全量：未激活拒派、同版本幂等、旧版不放行新版、非督导拒绝、两种触发器同事件",
                "green",
                "tests.test_worker_contract.Activation 退出 0，AC-175/c1 AC-175/c2 AC-175/c3 AC-175/c4 AC-175/c5",
                "C-02", ACTIVATION, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02"],
            "fail": [
                "同版本重复激活追加第二条有效事件：账本里两个「有效」，幂等键等于没有，不算完成",
                "旧版本激活被当成新版本的开工凭据：绘图流程看起来连续，版本边界失守，不算完成",
                "把激活绑在图纸 id 上而不绑 revision：幂等与旧版两种反例都判不了，不算完成",
                "把触发器写进门里（只有手工命令能过、tick 走另一条判定）：事件与门随触发器漂移，不算完成",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-02",
                "assert": "未激活图纸派代码 worker 被拒（E_DRAWING_NOT_ACTIVE 口径）；drawing.activated 真写进账本（闭集与能力表在本任务落地，只允许 supervisor）；同图同版本重复激活只留一条有效；旧版本激活不能放行新版本；非督导发起被拒；手工命令与 tick 两种触发器写出同一形状的事件（除 at 外逐字相同）",
            },
        ],
        "must_not": [
            "不得把幂等键写成只含 drawing id：版本是键的一半，否则旧版会替新版开门",
            "不得让非督导角色写 drawing.activated；能力表只允许 supervisor",
            "不得把激活判定写进手工命令本身：触发器可换（M7 手工、M8 tick），事件与门不变",
            "不得为干跑补一条激活事件：干跑豁免「必须已激活」，不是「先激活再干跑」",
        ],
        "deliverables": [
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "src/codist/activation.py",
                "shape": "activate(drawing_id, revision) 写 drawing.activated{drawing:{id,rev}}，键 (id,rev)；重复激活返回既有事件不追加；require_active(drawing_id, revision, mode) 对代码 worker 判「该版本已激活」，干跑模式豁免；旧版本激活不等于新版本已激活",
                "req_refs": ["REQ-150"],
                "produces": [
                    {"kind": "symbol", "ref": "activation#activate"},
                    {"kind": "symbol", "ref": "activation#require_active"},
                ],
                "infrastructure": {
                    "owner": "activation",
                    "reason": "T03 的源码交付物归模块 activation；本图只登记归宿与符号，产物消费关系由 ARCH 与实现承担",
                },
            },
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "src/codist/dispatch.py",
                "shape": "main 增加 activate 子命令（M7 手工触发器），与 M8 的 tick 共用 activation.activate；once 在 requested 之后调用 require_active（artifact_kind=code 时），干跑分支跳过",
                "req_refs": ["REQ-150"],
                "produces": [{"kind": "symbol", "ref": "dispatch#main"}],
                "infrastructure": {
                    "owner": "dispatch",
                    "reason": "T03 对 dispatch.main 的增量交付；模块归属仍按 ARCH 的 dispatch 组件登记",
                },
            },
            {
                "id": "D-03",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 Activation 类 c1…c5：未激活拒派、同版本幂等、旧版不放行新版、非督导拒绝、手工与 tick 同事件；断言事件条数与 payload 相等。本任务同时落 drawing.activated 的闭集登记，测试才能真写账本",
                "req_refs": ["REQ-150"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T03",
                    "reason": "T03 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 Activation 类",
                },
            },
            {
                "id": "D-04",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T03/receipt.md",
                "shape": "逐条命令与退出码、两次激活的账本事件对照（同键只一条）、旧版/新版两次激活各自的判定、两种触发器的事件 diff",
                "req_refs": ["REQ-150"],
                "infrastructure": {
                    "owner": "T03",
                    "reason": "T03 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {"prd": TRACE_PRD, "req_refs": ["REQ-150"], "ac_refs": ["AC-175"]},
        "touches": ["persistence", "state", "time", "errors", "typing"],
        "declarations": {
            "authority_of": [
                "activation#activate",
                "activation#require_active",
                "dispatch#main",
                "ledger_core#validate_payload",
            ],
            "new_types": [
                {"name": "drawing.activated", "kind": "event"},
            ],
            "created": [
                {
                    "path": "tests/activation/",
                    "reason": "W-14 的 require_active 负例探针目录：造一条 schema 非法的激活记录，断言 dispatch.once 在激活读取处拒绝",
                }
            ],
            "idempotency": {
                "key": ["drawing.id", "drawing.revision"],
                "unique": ["账本 (drawing id, revision) 只留一条有效激活"],
                "transaction": "同键重放返回既有事件、不追加第二条；旧版本激活不改变新版本的激活状态",
            },
            "states": [
                {"from": "registered", "to": "activated", "authority": "REQ-150"},
            ],
            "time": {
                "clock": "drawing.activated 的 at 由命令行注入的带时区 ISO-8601，不读墙钟",
                "tz": "Asia/Shanghai",
                "snapshot": "激活时点写事件封套 at，payload 不另存时间戳",
            },
            "error_taxonomy": ["business_reject", "conflict", "input"],
        },
    },
    {
        "task_id": "T04",
        "title": "干跑只读执行：三轴、只读 runner、豁免激活与 current、dry-run.md 绑图 hash 与 at",
        "kind": "build",
        "depends_on": ["T03"],
        "order_reason": "干跑是激活门的唯一豁免，而豁免分支要判「已激活/未激活」两种状态；先有激活事实，才知道自己在豁免什么；干跑记录又必须早于注册，故排在激活之后、收口之前",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "先写 DryRun 的 red 探针：只读 runner 与豁免路径都还没有实现",
                "red",
                "AssertionError: test_c1 期待未激活图纸仍可干跑；entrypoint:EP-05 的干跑分支尚未接线",
                "C-01", DRYRUN, 1,
            ),
            step(
                2,
                "跑 DryRun 全量：未激活可干跑、写权 runner 拒、记录晚于注册拒、写仓库拒、未注册图纸完整成功路径",
                "green",
                "tests.test_worker_contract.DryRun 退出 0，AC-169/c1 AC-169/c2 AC-169/c3 AC-169/c4 AC-169/c5",
                "C-02", DRYRUN, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02"],
            "fail": [
                "干跑顺手写了仓库（哪怕只是格式化）：回报再完整，只读合同已破，不算完成",
                "干跑记录不绑图纸内容哈希或 at：记录在、也和这一稿无关，签署前核对不了，不算完成",
                "干跑记录晚于注册时间：顺序反了，等于事后补一份「看起来跑过」，不算完成",
                "把干跑塞进提交门或要求 review 报告：干跑不提交、review 记 not_applicable，串门就不算完成",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-02",
                "assert": "未激活图纸可干跑（豁免激活与 current 前置）；runner 带写权被拒；干跑记录晚于注册被拒；干跑尝试写仓库被拒；未注册图纸从派发、只读执行到回报被接收走完整成功路径；记录落 dispatch/<图>/dry-run.md 且绑定图纸内容哈希与 at，review 记 not_applicable",
            },
        ],
        "must_not": [
            "不得让干跑写仓库、提交、进提交门，或要求它产出评审报告；review 记 not_applicable",
            "不得把干跑当「先激活再执行」：干跑豁免「必须已激活」，这是 REQ-150 的唯一豁免",
            "不得把记录落进图纸机器块或 confirmation：记录绑内容哈希与 at，落在 dispatch/<图>/dry-run.md",
            "不得让干跑复用可写 runner：runner 只读是干跑合同的一部分，不是配置项",
        ],
        "deliverables": [
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "src/codist/dry_run.py",
                "shape": "run(spec)：校验 artifact_kind=drawing、stage=已出图未开工、runner.readonly；豁免 require_active 与 current 任务前置；产出 {task_boundaries, criteria_map, gaps[]}；写 dispatch/<图>/dry-run.md，绑定图纸内容哈希与 at；不写仓库、不提交、review=not_applicable",
                "req_refs": ["REQ-144"],
                "produces": [{"kind": "symbol", "ref": "dry_run#run"}],
                "infrastructure": {
                    "owner": "dry_run",
                    "reason": "T04 的源码交付物归模块 dry_run；本图只登记归宿与符号，产物消费关系由 ARCH 与实现承担",
                },
            },
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 DryRun 类 c1…c5：未激活可干跑、写权 runner 拒、记录晚于注册拒、写仓库拒、未注册图纸完整成功路径；断言落盘路径、内容哈希绑定与 review=not_applicable",
                "req_refs": ["REQ-144"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T04",
                    "reason": "T04 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 DryRun 类",
                },
            },
            {
                "id": "D-03",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T04/receipt.md",
                "shape": "逐条命令与退出码、dry-run.md 的图纸内容哈希与 at、缺口逐条处置、以及「未写仓库」的 changed 差值",
                "req_refs": ["REQ-144"],
                "infrastructure": {
                    "owner": "T04",
                    "reason": "T04 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {"prd": TRACE_PRD, "req_refs": ["REQ-144"], "ac_refs": ["AC-169"]},
        "touches": ["output", "time", "errors"],
        "declarations": {
            "authority_of": ["dry_run#run"],
            "determinism": {
                "sort_keys": True,
                "clock": "dry-run.md 的 at 由注入时钟给出，不读墙钟",
                "input_hash": "图纸内容哈希（drawing_hash）与记录同一次写盘，记录里同时出现 revN 或 hash 前 8 位",
            },
            "time": {
                "clock": "干跑记录的 at 与注册时点比较都用注入时钟",
                "tz": "Asia/Shanghai",
                "snapshot": "记录里的 at 与图纸内容哈希成对出现，缺一项即判不出「早于注册」",
            },
            "error_taxonomy": ["business_reject", "input"],
        },
    },
    {
        "task_id": "T05",
        "title": "里程碑教学门：教学增量与冷启动复跑证据、缺项拒收口、教学债 owner+到期",
        "kind": "build",
        "depends_on": ["T04"],
        "order_reason": "教学门挂在收口入口，收口要等激活/干跑等前置都成立；且「M7 起生效」的边界要先有 M7 的收口对象，故排在最后一项业务任务",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "先写 Teaching 的 red 探针：教学增量与复跑证据的判定还没有实现",
                "red",
                "AssertionError: test_c1 期待缺教学增量时收口被拒；entrypoint:EP-06 的教学门尚未接线",
                "C-01", TEACHING, 1,
            ),
            step(
                2,
                "跑 Teaching 全量：缺增量拒、踩坑对不到行拒、有复跑与撞墙计数通过、教学债 owner/到期",
                "green",
                "tests.test_worker_contract.Teaching 退出 0，AC-177/c1 AC-177/c2 AC-177/c3 AC-177/c4",
                "C-02", TEACHING, 0,
            ),
            step(
                3,
                "跑 M6 收口夹具：教学门只对 M7 及以后生效，M6 及更早的收口口径不因本图变红",
                "green",
                "codist.closure check --milestone M6 退出 0，输出「L0 … L1 …」与摘要；M6 不受教学门影响，AC-177/c1 的边界成立",
                "C-03", CLOSURE_M6, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02", "C-03"],
            "fail": [
                "只写「已复盘」不写对到哪份文档哪几行：文字再诚恳也判不了教学是否落地，不算完成",
                "后续里程碑有踩坑清单与改动行、却没有上轮撞墙次数对比（或首次里程碑不写 baseline=true 就直接缺省 previous_*）：比较关系不成立，不算完成",
                "把教学债当 P3 放着或自动降级：到期与 owner 都不写，不算完成；教学债与 P2 债同形状",
                "把 M6 及更早的既有收口也拿去判教学门：历史口径被追溯打红，不算完成",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-02",
                "assert": "缺教学增量拒绝收口；踩坑条目对不到文档真实行拒绝；首次里程碑（baseline=true、无上轮数据）用本次冷启动复跑建基线并通过；后续里程碑缺 previous_run/previous_hits 拒绝；有复跑证据与撞墙计数对比则通过；零踩坑时写明「无新增踩坑」并列出复查过的文档行亦通过；教学债必须有 owner 与到期，收口前清零",
            },
            {
                "id": "X-02",
                "kind": "machine",
                "run": "C-03",
                "assert": "M6 收口夹具仍按既有口径通过（教学门不追溯）；只有 M7 及以后的收口要求教学增量与复跑证据",
            },
        ],
        "must_not": [
            "不得只收「教学已更新」的声明：必须有点名到文档与行的对应关系；首次里程碑记录冷启动基线（baseline=true，可无上轮），后续里程碑必须带撞墙次数与上轮的对比",
            "不得把教学债降级成 P3 或免掉 owner/到期；与 P2 债同等处理",
            "不得把教学门追溯套到 M6 及更早的收口上；适用范围自 M7 起",
            "不得让 worker 自己判定教学是否合格：判定在 teaching，收口材料由督导提交、worker 只写候选",
        ],
        "deliverables": [
            {
                "id": "D-01",
                "kind": "artifact",
                "name": "src/codist/teaching.py",
                "shape": "require_increment(milestone, materials)：逐条踩坑 → {doc,lines,changed_lines}；复跑证据 {run_id,wall_hits,baseline,previous_run?,previous_hits?}——首次里程碑（M7）以本次冷启动复跑建基线，baseline=true 时 previous_* 允许缺席；baseline=false 时 previous_run/previous_hits 缺一即拒；零踩坑要写明并列出复查行；教学债与 P2 债同形状校验（owner+due）；scope 从 M7 起生效",
                "req_refs": ["REQ-152"],
                "produces": [{"kind": "symbol", "ref": "teaching#require_increment"}],
                "infrastructure": {
                    "owner": "teaching",
                    "reason": "T05 的源码交付物归模块 teaching；本图只登记归宿与符号，产物消费关系由 ARCH 与实现承担",
                },
            },
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "src/codist/closure.py",
                "shape": "check（与 confirm 的入口）在收口判定前调用 teaching.require_increment；M7 起的里程碑缺教学增量或复跑证据即拒，M6 及更早保持既有口径",
                "req_refs": ["REQ-152"],
                "produces": [{"kind": "symbol", "ref": "closure#check"}],
                "infrastructure": {
                    "owner": "closure",
                    "reason": "T05 对 closure 收口入口的增量交付；模块归属仍按 ARCH 的 closure 组件登记",
                },
            },
            {
                "id": "D-03",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 Teaching 类 c1…c4：缺增量拒、踩坑对不到行拒、有复跑与撞墙计数通过、教学债 owner/到期；类内另补两条接缝：首次 baseline=true 无 previous_* 通过、后续 baseline=false 缺 previous_* 拒绝",
                "req_refs": ["REQ-152"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T05",
                    "reason": "T05 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 Teaching 类",
                },
            },
            {
                "id": "D-04",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T05/receipt.md",
                "shape": "逐条命令与退出码、四条 case 与 M6 夹具的对照、教学债条目（owner/到期）与清零记录、RUN10 冷启动基线（首次）或与上轮撞墙计数的对比（后续）的引用",
                "req_refs": ["REQ-152"],
                "infrastructure": {
                    "owner": "T05",
                    "reason": "T05 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {"prd": TRACE_PRD, "req_refs": ["REQ-152"], "ac_refs": ["AC-177"]},
        "touches": ["output", "time", "errors"],
        "declarations": {
            "authority_of": ["teaching#require_increment", "closure#check"],
            "determinism": {
                "sort_keys": True,
                "clock": "教学材料与复跑证据里的时点由注入时钟给出，不读墙钟",
                "input_hash": "教学增量按 (doc,line,changed_line) 排序去重后参与摘要；同一输入两次判定结论相同",
            },
            "time": {
                "clock": "收口时点与复跑时点由注入时钟给出",
                "tz": "Asia/Shanghai",
                "snapshot": "教学债的 due 与收口时点成对判定，过期即拒",
            },
            "error_taxonomy": ["business_reject", "input"],
        },
    },
    {
        "task_id": "T06",
        "title": "回归接线与收口：新模块进 doctor、两条 docs 对账、十条集成回归",
        "kind": "integration",
        "depends_on": ["T01", "T02", "T03", "T04", "T05"],
        "order_reason": "集成任务：五条业务任务先落地，回归接线（doctor 看见新模块、事件闭集、docs 对账）才有对象；它直接依赖全部前置任务，且不新认领业务判据",
        "prerequisite": PREREQ_COMMON + PREREQ_WORKER,
        "steps": [
            step(
                1,
                "回归：通道探针与 deferred 接线后重跑 Channels",
                "green",
                "tests.test_worker_contract.Channels 退出 0，AC-170/c1 AC-170/c2 AC-170/c3 AC-170/c4 无退化",
                "C-01", CHANNELS, 0,
            ),
            step(
                2,
                "回归：提交后重跑 Lifecycle",
                "green",
                "tests.test_worker_contract.Lifecycle 退出 0，AC-167 的七条 case 仍由 T02 整条认领（本步只回归，不新增认领）",
                "C-02", LIFECYCLE, 0,
            ),
            step(
                3,
                "回归：提交后重跑 Submit",
                "green",
                "tests.test_worker_contract.Submit 退出 0，AC-168 的十一条 case 仍由 T02 整条认领（本步只回归）",
                "C-03", SUBMIT, 0,
            ),
            step(
                4,
                "回归：激活接线后重跑 Activation",
                "green",
                "tests.test_worker_contract.Activation 退出 0，AC-175/c1 AC-175/c2 AC-175/c3 AC-175/c4 AC-175/c5 无退化",
                "C-04", ACTIVATION, 0,
            ),
            step(
                5,
                "回归：干跑分支接线后重跑 DryRun",
                "green",
                "tests.test_worker_contract.DryRun 退出 0，AC-169 的五条 case 仍由 T04 整条认领（本步只回归）",
                "C-05", DRYRUN, 0,
            ),
            step(
                6,
                "回归：教学门接入收口后重跑 Teaching",
                "green",
                "tests.test_worker_contract.Teaching 退出 0，AC-177 的四条 case 仍由 T05 整条认领（本步只回归）",
                "C-06", TEACHING, 0,
            ),
            step(
                7,
                "回归：教学门接入后跑 M6 收口夹具，确认历史口径不变",
                "green",
                "codist.closure check --milestone M6 退出 0；M6 及更早不受教学门影响",
                "C-07", CLOSURE_M6, 0,
            ),
            step(
                8,
                "接线证明：doctor 的自检面必须看见五个新模块",
                "green",
                "codist.doctor --skills 退出 0，输出含 channel_probe / submit / activation / dry_run / teaching 五个模块名；缺一项即 E_DOCTOR_MISSING",
                "C-08", DOCTOR, 0,
            ),
            step(
                9,
                "回归：事件闭集改动后既有账本仍通过 schema 校验",
                "green",
                "codist.ledger verify --schema 退出 0；既有 review.waived / grant.recorded 事件不被新闭集打红（drawing.activated 的正反例由 C-10 覆盖）",
                "C-09", LEDGER, 0,
            ),
        ],
        "done_when": {
            "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07", "C-08", "C-09"],
            "fail": [
                "五个新模块只在代码里有、doctor 看不见：环境自检仍报干净，部署漂移发现不了，不算完成",
                "drawing.activated 只写进正文、没进事件闭集与能力表：事件写不进账本，激活门没有可核事实，不算完成",
                "把 dispatch.deferred 也抢来登记（DRW-0020 已认领同一批事件）：同一事实两处登记，不算完成",
                "docs/WORKER.md 与 docs/DISPATCH-TEMPLATE.md 与图里的口径对不上（阶段、门、repoint 的写法各一份）：文档成了第二真相，不算完成",
            ],
        },
        "expected": [
            {
                "id": "X-01",
                "kind": "machine",
                "run": "C-08",
                "assert": "doctor 输出含 channel_probe / submit / activation / dry_run / teaching 五个新模块；任一缺席按 E_DOCTOR_MISSING 报漂移",
            },
            {
                "id": "X-02",
                "kind": "machine",
                "run": "C-10",
                "assert": "Regression 断言 drawing.activated 在事件闭集内、allowed_roles 只有 supervisor、payload 形状 {drawing:{id,rev}}、越权角色被拒；账本 --schema 校验通过",
            },
        ],
        "must_not": [
            "不得把新模块只写进 docs 而不进 doctor：文档不是接线证据",
            "不得把 DRW-0020 的 dispatch.started / dispatch.deferred 抢来重复登记；本图只把 drawing.activated 补进闭集",
            "不得让两份 docs 与图纸各写一套阶段/门口径；对账以本图与 PRD rev33 为准",
            "不得声称六个 AC 已通过：本图是施工合同，回归步骤在施工轮才可能转绿",
        ],
        "deliverables": [
            {
                "id": "D-02",
                "kind": "artifact",
                "name": "src/codist/doctor.py",
                "shape": "doctor 的模块/能力清单纳入 channel_probe / submit / activation / dry_run / teaching；任一模块缺席或与 ARCH rev19 的 modules 集合不一致即报 E_DOCTOR_MISSING",
                "req_refs": ["REQ-145", "REQ-150"],
                "produces": [{"kind": "symbol", "ref": "doctor#check_skills"}],
                "infrastructure": {
                    "owner": "doctor",
                    "reason": "T06 的源码交付物归模块 doctor；本图只登记归宿与符号",
                },
            },
            {
                "id": "D-03",
                "kind": "artifact",
                "name": "tests/test_worker_contract.py",
                "shape": "新增 Regression 类：doctor 看见五个新模块、drawing.activated 进闭集且只允许 supervisor、dispatch.deferred 的消费不改归属；断言退出码与输出 token",
                "req_refs": ["REQ-145", "REQ-150"],
                "produces": [{"kind": "test", "ref": "tests/test_worker_contract.py"}],
                "infrastructure": {
                    "owner": "T06",
                    "reason": "T06 的测试交付物归该任务；文件由 DRW-0020 首建、本图追加 Regression 类",
                },
            },
            {
                "id": "D-04",
                "kind": "artifact",
                "name": "docs/WORKER.md",
                "shape": "按 REQ-140…152 的口径更新：四类 worker 的阶段与提交内容、通道组与探针、收据、激活与干跑、教学门；与本图 §4/§6 的阶段名与门名逐项对齐",
                "req_refs": ["REQ-142", "REQ-152"],
                "infrastructure": {
                    "owner": "T06",
                    "reason": "T06 的文档交付物归该任务；文档不是契约权威，口径以 PRD 与图纸为准",
                },
            },
            {
                "id": "D-05",
                "kind": "artifact",
                "name": "docs/DISPATCH-TEMPLATE.md",
                "shape": "派工模板补三轴、通道组记录、deferred、激活与干跑豁免、提交门与 review type；与 docs/WORKER.md 同一口径，不另造阶段名",
                "req_refs": ["REQ-142", "REQ-144", "REQ-150"],
                "infrastructure": {
                    "owner": "T06",
                    "reason": "T06 的文档交付物归该任务；模板与 worker 文档必须同源",
                },
            },
            {
                "id": "D-06",
                "kind": "receipt",
                "name": "dispatch/DRW-0021/T06/receipt.md",
                "shape": "十个回归步骤的命令与退出码、doctor 输出里五个模块名、账本 schema 前后的闭集差异、两份 docs 与图的逐项对账表",
                "req_refs": ["REQ-145", "REQ-150"],
                "infrastructure": {
                    "owner": "T06",
                    "reason": "T06 的收据交付物归该任务；本图不声明 produces/consumes 图",
                },
            },
        ],
        "traces": {
            "prd": TRACE_PRD,
            "req_refs": ["REQ-145", "REQ-150"],
            "ac_refs": ["AC-170", "AC-175"],
        },
        "touches": ["errors", "contract"],
        "declarations": {
            "authority_of": ["doctor#check_skills"],
            "created": [
                {
                    "path": "tests/fixtures/m7/events-bad/",
                    "reason": "drawing.activated 缺字段的账本反例夹具（W-11 的负例输入）",
                }
            ],
            "contracts": [
                {"name": "codist/worker-receipt@1", "version": "1", "breaking": False},
            ],
            "error_taxonomy": ["business_reject", "input"],
        },
    },
]



def normalize_block(block: dict) -> None:
    """统一交付物 produces/consumes 与集成步骤。

    产物一律按符号登记（`symbol:module#symbol`），由 T06 的集成交付物显式消费；
    测试文件不登记 produces（派生消费的 step 必须严格早于消费步，同任务里做不到），
    只用 infrastructure 登记归宿。
    """
    symbol_products = {
        ("T01", "src/codist/channel_probe.py"): ["channel_probe#probe_serial"],
        ("T01", "src/codist/dispatch.py"): ["dispatch#once"],
        ("T02", "src/codist/submit.py"): ["submit#stage_chain", "submit#submit_gate"],
        ("T03", "src/codist/activation.py"): ["activation#activate", "activation#require_active"],
        ("T03", "src/codist/dispatch.py"): ["dispatch#main"],
        ("T04", "src/codist/dry_run.py"): ["dry_run#run"],
        ("T05", "src/codist/teaching.py"): ["teaching#require_increment"],
        ("T05", "src/codist/closure.py"): ["closure#check"],
        ("T03", "src/codist/ledger_core.py"): ["ledger_core#validate_payload"],
        ("T06", "src/codist/doctor.py"): ["doctor#check_skills"],
    }
    # T06 只消费 T01–T05 的符号；它自己的两个符号用 not_consumed 显式登记
    all_symbols = [symbol for key, symbols in symbol_products.items() if key[0] != "T06"
                   for symbol in symbols]
    for task in block["tasks"]:
        task_id = task["task_id"]
        for deliverable in task["deliverables"]:
            deliverable.pop("produces", None)
            key = (task_id, deliverable.get("name"))
            if key in symbol_products:
                deliverable["produces"] = [
                    {"kind": "symbol", "ref": ref} for ref in symbol_products[key]
                ]
    t03 = next(task for task in block["tasks"] if task["task_id"] == "T03")
    t03["deliverables"].extend([
        {
            "id": "D-05",
            "kind": "artifact",
            "name": "src/codist/ledger_core.py",
            "shape": "EVENT_TYPES 增加 drawing.activated；allowed_roles 只给 supervisor；validate_payload 把 {drawing:{id,rev}} 交给形状表校验；不改 dispatch.deferred / dispatch.started 的既有归属",
            "req_refs": ["REQ-150"],
            "infrastructure": {
                "owner": "ledger_core",
                "reason": "T03 的源码交付物归模块 ledger_core；本图只登记归宿与符号",
            },
        },
        {
            "id": "D-06",
            "kind": "artifact",
            "name": "src/codist/ledger_shapes.py",
            "shape": "在 payload 形状表里补 drawing.activated 的必填面 {drawing:{id,rev}}：id 为 DRW-xxxx、rev 为正整数；缺字段按 E_LEDGER_SCHEMA 拒。该模块不在 ARCH rev19 的 modules 表里，本图不声明它，只登记交付归宿",
            "req_refs": ["REQ-150"],
            "infrastructure": {
                "owner": "T03",
                "reason": "T03 对形状表的增量交付；模块未进 ARCH 模块表，按交付物归宿登记，架构归属由 M7 收口的 ARCH 升版补",
            },
        },
    ])
    t06 = next(task for task in block["tasks"] if task["task_id"] == "T06")
    for deliverable in t06["deliverables"]:
        if deliverable.get("name") == "src/codist/ledger_core.py":
            deliverable["not_consumed"] = {
                "owner": "T06",
                "reason": "施工前账本闭集还没有调用方：消费者是 T01/T03 写入 drawing.activated 与 deferred 的路径，施工轮由收据证明；本图只登记未消费",
            }
        if deliverable.get("name") == "src/codist/doctor.py":
            deliverable["not_consumed"] = {
                "owner": "T06",
                "reason": "施工前 doctor 清单没有下游消费者：回归由本任务 C-08 步骤执行，消费者在施工轮接线；本图只登记未消费",
            }
        if deliverable.get("name") == "tests/test_worker_contract.py":
            deliverable["consumes"] = [{"kind": "symbol", "ref": ref} for ref in all_symbols]
    # 既有夹具按「本图声明且工作树已存在」登记，避免 E_CREATED_COVERAGE 把消费误判成缺生产者
    t05 = next(task for task in block["tasks"] if task["task_id"] == "T05")
    t05["deliverables"].append({
        "id": "D-05",
        "kind": "artifact",
        "name": "tests/fixtures/review/p2-debt/closed",
        "shape": "既有 M6 收口夹具（本图只消费）：教学门只对 M7 起生效，用它证明 M6 口径不变",
        "req_refs": ["REQ-152"],
        "infrastructure": {
            "owner": "T05",
            "reason": "既有夹具不是本图新建；按「本图声明且工作树已存在」登记消费归属",
        },
    })
    t06["deliverables"].append({
        "id": "D-07",
        "kind": "artifact",
        "name": "tests/fixtures/audit/waived",
        "shape": "既有账本 schema 夹具（本图只消费）：drawing.activated 进闭集后用它跑 --schema",
        "req_refs": ["REQ-145", "REQ-150"],
        "infrastructure": {
            "owner": "T06",
            "reason": "既有夹具不是本图新建；按「本图声明且工作树已存在」登记消费归属",
        },
    })
    # 集成回归补一步：Regression 类自己也要被真实执行
    t06["steps"].append(step(
        10,
        "跑 Regression 类：doctor 清单、事件闭集与能力表、deferred 消费不改归属",
        "green",
        "tests.test_worker_contract.Regression 退出 0，覆盖 doctor 清单与 drawing.activated 闭集两组断言",
        "C-10",
        "{python} -m unittest tests.test_worker_contract.Regression",
        0,
    ))
    t06["done_when"]["evidence"].append("C-10")


def build_block() -> dict:
    return {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0021",
        "revision": 1,
        "milestone": "M7",
        "title": "M7 派发通道、提交门、图纸激活与干跑、里程碑教学门",
        "prd": dict(PRD),
        "architecture": {
            "arch": dict(ARCH),
            "layers": LAYERS,
            "modules": MODULES,
            "forbidden_edges": FORBIDDEN_EDGES,
            "ceilings": dict(CEILINGS),
            "entrypoints": ENTRYPOINTS,
            "wiring": WIRING,
        },
        "entry": "T01",
        "scope": {
            "req_refs": ["REQ-142", "REQ-143", "REQ-144", "REQ-145", "REQ-150", "REQ-152"],
            "ac_refs": ["AC-167", "AC-168", "AC-169", "AC-170", "AC-175", "AC-177"],
        },
        "forbidden": [
            "prd/**",
            "arch/**",
            "drawings/**",
            "ledger/**",
            "reviews/**",
            "reqdiscuss/**",
            "dispatch/**",
        ],
        "handover": [
            {
                "module": module,
                "to_drawing": "DRW-0021",
                "to_task": task,
                "capability_ref": f"dispatch/DRW-0021/dry-run.md#{task}",
            }
            for module, task in HANDOVER
        ],
        "tasks": TASKS,
    }


PROSE = """# DRW-0021 M7 第二张图：派发通道、提交门、激活与干跑、教学门（rev1，codist/drawing@7）

> 本文件是 `DRW-0021` 的 **rev1**，机器块 `revision: 1`、`schema: codist/drawing@7`，
> milestone `M7`。钉 **PRD-0001 rev33** 与 **ARCH-0001 rev19**，两个值都取自账本已注册事实，
> 不凭记忆、不自己算。本图是**施工合同**，不是交付收据：六条 AC 全部是 `cases` 形态，
> 每条由**唯一一个任务整条认领**，`T06` 只做集成回归，不新增业务认领。
> 本图只做静态检查，真正的逐 case 执行与留痕在施工轮与收口。
> 收据落 `dispatch/DRW-0021/T01…T06/receipt.md`；rev1 的静态干跑记录在
> `dispatch/DRW-0021/dry-run.md`。

## 1. 范围：6 条 REQ / 6 条 AC

`scope.req_refs` = PRD-0001 rev33 的 **REQ-142 / REQ-143 / REQ-144 / REQ-145 / REQ-150 / REQ-152**；
`scope.ac_refs` = 它们名下各一条 `cases` 验收：**AC-167（c1…c7，REQ-142）/ AC-168（c1…c11，REQ-143）/
AC-169（c1…c5，REQ-144）/ AC-170（c1…c4，REQ-145）/ AC-175（c1…c5，REQ-150）/
AC-177（c1…c4，REQ-152）**，共 36 个 case。

**不在本图**：REQ-140 / REQ-141 / REQ-146 / REQ-147 / REQ-148 / REQ-149 / REQ-151 归 **DRW-0020**。
本图不声明 `worker_config` / `worker_receipt` / `worker_runtime` 三个模块，也不认领它们的 AC
（AC-165/166/171/172/173/174/176/178）；越界认领会让「谁证明这条合同」变成两处真相。

## 2. pin：当前注册事实

| 上游 | 版本 | hash |
|---|---|---|
| PRD-0001 | rev33 | `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH-0001 | revision 19 | `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |

`arch/REGISTRY.json` 是旧投影（只有 rev3/rev4），**权威是账本 `arch.registered`**；本图按账本取 pin，
不读那个旧文件。**pin 在出图期间前移**：派工时给的是 PRD rev32 / ARCH rev18，出图过程中账本新增
`prd.registered` rev33 与 `arch.registered` rev19，`E_ARCH_STALE` 的 fix 要求本图重钉最新已注册
版本，故本图钉 rev33 / rev19（6 条 REQ、6 条 AC 与 36 个 case 的命令逐字未变，见 §1/§7）。
`docs/plan.milestones.json` 已含 M7（M7 的 after=M6，M6 已收口）。

## 3. 与 DRW-0020 的跨图依赖（写进 prerequisite 与正文）

DRW-0020 交付 worker 运行时的三块基础，本图**消费**它们、不拥有：

1. **类型映射与配置**（REQ-140/147）→ `codist.worker_config`：四类 worker 的 `{artifact_kind,写权}`、
   `worker/<type>.md` 的加载与哈希。本图 T01 的通道组、T02 的 review type 匹配、T03 的写权判定都读它。
2. **收据契约 `codist/worker-receipt@1`**（REQ-148）→ `codist.worker_receipt`：本图 T02 的提交门要求
   「没有收据不得提交」，并按 `config` 段核对实际组/提示词哈希/类型 md 哈希与 `dispatch.requested`
   的 `config_digest` 一致；收据形状与逐字节可复现性归 DRW-0020，本图只消费。
3. **三事件生命周期**（REQ-146）→ `codist.worker_runtime`：`requested → started → ended`，探针全失败走
   `requested → deferred`。本图 T01 只决定「探针失败写 deferred、不写 started/ended」，
   `dispatch.started` / `dispatch.deferred` 的**事件登记**归 DRW-0020；`drawing.activated` 由本图 **T03**
登记进闭集与能力表（T06 只做回归）。

**表达方式与理由**：`prerequisite` 的谓词闭集只有 `prd_registered / task_accepted / milestone_confirmed /
package_installed` 四种，`task_accepted` 只认本图任务 id（写成 `DRW-0020/T01` 会报
`E_PREREQUISITE_UNKNOWN`），`depends_on` 的跨图写法要求目标图已注册（`E_DEPEND_UNKNOWN_DRAWING`），
而 DRW-0020 与本图并行出图、尚未注册。因此本图用
`package_installed(codist.worker_config)` / `package_installed(codist.worker_receipt)` /
`package_installed(codist.worker_runtime)` 表达跨图前置：形状合法，且在 DRW-0020 交付前**真实为假**，
不把一个还没发生的事实写成已成立。DRW-0020 注册后，这两条边应升级成 `depends_on` 的
`DRW-0020/Txx`（见 §7 未证明事项 3）。

**测试文件归属**：六条 AC 的验收命令都指向 `tests/test_worker_contract.py`（PRD rev33 已定死文件名）。
该文件由 DRW-0020 首建，本图在 **T01** 的 `created` 里登记路径归属并追加
`Channels / Lifecycle / Submit / Activation / DryRun / Teaching / Regression` 七个类；
两图都不得整文件重写，只改自己认领的类区段（与 DRW-0019/DRW-0016 对 `tests/test_m5b_checks.py`
的既有做法一致）。

## 4. 任务切分

| 任务 | 认领 | 交付 |
|---|---|---|
| T01 | REQ-145 / AC-170 | 通道组（供应商+模型+思考强度+通道，可继承全局默认）、优先级串行探针、全失败 `dispatch.deferred` |
| T02 | REQ-142、REQ-143 / AC-167、AC-168 | 阶段序列与越级拒绝、提交四件套、`@2` 报告与内容哈希、P0/P1/P2、review type、代码 reviewing 补齐 |
| T03 | REQ-150 / AC-175 | `drawing.activated`、幂等键 `(drawing id, revision)`、旧版不放行新版、未激活拒派、触发器可换 |
| T04 | REQ-144 / AC-169 | `artifact_kind=drawing` / `stage=已出图未开工` / 只读 runner、豁免激活与 current、`dispatch/<图>/dry-run.md` |
| T05 | REQ-152 / AC-177 | 教学增量与冷启动复跑证据、缺项拒收口、教学债 owner+到期、M7 起生效 |
| T06 | 集成（回归锚 AC-170、AC-175） | 新模块进 doctor、`docs/WORKER.md` 与 `docs/DISPATCH-TEMPLATE.md` 对账、十条回归（`drawing.activated` 的闭集登记归 T03） |

依赖：T01 是入口；T02 挂 T01；T03 挂 T02；T04 挂 T03；T05 挂 T04；T06 是唯一 `integration`，
直接依赖 T01…T05。`T06` 的 `traces` 仍写 REQ-145/REQ-150 与 AC-170/AC-175，这是
「回归复跑前提」，整条认领人仍是 T01 / T03，它不是第二条认领。

## 5. 关键契约（施工口径，全部是目标态，不是「已实现」）

**通道组与探针（T01）**：每组 = `{vendor, model, effort, channel}`，按 `worker_type` 各一份、可继承全局默认。
派发时按优先级**串行**探针，第一个通过即用；实际组 id、`config_digest`、提示词哈希写进
`dispatch.started`、报告与收据。**全失败**只写 `dispatch.deferred{dispatch_id,worker_type,artifact_kind,
stage,tried_groups,reason}`：无 `started`/`ended`、不计 `attempts`、不耗任何一层预算；退避由 fold 从
`deferred.at` 推算（REQ-08）。worker 不得改配置、不得选组；请求改通道 → 拒 + `capability.denied`。

**阶段与提交（T02）**：阶段序列固定 —— 需求 `讨论 → PRD`；架构单阶段；工程管理 `milestones` 与
`drawing` 并列；代码 `施工（已激活图的 current 任务）`。越级即拒。提交内容按类型：制品类 =
草稿 + `@2` 评审报告 + findings 清单 + 收据；代码 = 代码 + 收据（报告与 findings 在 reviewing 补齐后
才 accepted）。讨论阶段 `review=not_applicable`。**提交门只关制品类**：`@2` 报告缺席、或报告与内容哈希
不符（stale）、P0/P1 未归零、argue 未裁决、worker 自挂 P2 债、P2 申请未由督导接收落账，一律不得提交；
`waive` 只有督导能发。代码 worker 不走提交门，但 reviewing 结束前必须有 `type=code` 报告。
review type 与 worker_type 匹配：需求→`prd`、架构→`arch`、工程管理→`milestones|drawing`、代码→`code`。

**激活（T03）**：图纸注册后由**督导**发 `drawing.activated{drawing:{id,rev}}`；幂等键 `(drawing id, revision)`，
同版本重复激活只留一条有效；旧版本激活不能放行新版本；未激活图纸不得派**代码** worker（干跑除外）。
触发器可换：M7 用 `codist.dispatch activate` 手工命令，M8 由 tick 触发，**事件与门不变**。

**干跑（T04）**：`artifact_kind=drawing`、`stage=已出图未开工`、runner **只读**；豁免「必须已激活」与
current 任务前置；回报任务边界 / 判据映射 / 缺口；记录落 `dispatch/<图>/dry-run.md`，绑定图纸内容哈希
与 `at`，必须早于该图注册时间；干跑不写仓库、不提交、不进提交门，`review=not_applicable`。
未注册图纸从派发→只读执行→回报被接收是**完整成功路径**，不是失败分支。

**教学门（T05）**：M7 起每个里程碑收口必须附教学增量与冷启动复跑证据：每条踩坑 → 改了哪个
skill/文档的**哪几行**（改前/改后）→ 复跑（如 RUN10）的撞墙次数：**首次里程碑（M7）以本次冷启动复跑建基线**，
后续里程碑必须与上轮对比；缺一项拒绝收口。
零踩坑要写明「无新增踩坑」并列出复查过的文档行。教学债与 P2 债**同等处理**：有 owner 与到期，
收口前清零；不得自动降级。**适用范围自 M7 起**，M6 及更早的既有收口口径不变（T05 的 C-03 用
`tests/fixtures/review/p2-debt/closed` 的 M6 收口夹具证明不追溯）。

## 6. `@7` 判据在本图的落法

- **每步三件套**：T01–T06 的每个 step 都有 `do` / `intent` / `expect` / `run`；`n` 连续。
- **red 是真测试**：T01–T05 各有一对 red→green，red 的 `run.cmd` 就是该 AC 的 unittest 类命令，
  `expect_exit: 1`，`expect` 点名 `AssertionError` 与尚未接线的入口（`entrypoint:EP-0x`）。
  T06 是集成回归，只有 green（它的价值是「接线后不退化」，本图不伪造 red）。
- **AC case 点名**：每条 `cases` 型 AC 的每个 case id 都在认领它的任务某一步 `expect` 里写成
  `AC-167/c1` 形式；T06 只点名它回归的 AC-170/c1…c4 与 AC-175/c1…c5，不替 T02/T04/T05 点名。
- **wiring 负例绑码**：16 条 wiring 都有 `negative{cmd,expect_exit,error_code}`，码都在全仓错误码
  闭集里（`E_FIELD_MISSING` / `E_FIELD_OUT_OF_RANGE` / `E_CAPABILITY` / `E_REVIEW_RECORD_STALE` /
  `E_REVIEW_DEBT_SHAPE` / `E_DOCTOR_MISSING`）。**M7 的新码**（`E_SUBMIT_NO_REVIEW`、
  `E_SUBMIT_OPEN_FINDING`、`E_SUBMIT_DISPUTED`、`E_STAGE_SKIP`、`E_DISPATCH_NO_STAGE`、
  `E_DRAWING_NOT_ACTIVE` 等）目前**尚未登记进任何码表**，本图不为它们造豁免、也不把负例绑到
  未登记的码上：负例改成同一边真实会返回、且已登记的码，并在 `negative_case` 里写明「新码 X 未登记、
  负例绑 Y」的对应关系（见 §7 未证明事项 1）。
- **交付物归宿**：`src/` 交付物用 `produces{kind:symbol}` + `infrastructure{owner,reason}`，符号由
  T06 的集成交付物显式 `consumes`（它在全部前置任务的闭包里），T06 自己的一个符号（`doctor#check_skills`）用
  `not_consumed{owner,reason}` 显式登记未消费；测试文件与收据只用 `infrastructure`（测试文件是
  「被步骤执行的产物」，同任务内 `produces.step` 不可能严格早于执行步，故不登记 produces）。
  被引用的新测试路径由 `created` 覆盖（`tests/test_worker_contract.py` 由 T01 登记、
  `tests/fixtures/m7/events-bad/` 由 T06 登记）；既有夹具（`tests/fixtures/review/p2-debt/closed`、
  `tests/fixtures/audit/waived`）按「本图声明且工作树已存在」登记。
- **模块与层**：`architecture.modules` 只列本图真正消费/修改的 9 个模块（`channel_probe` / `submit` / `activation` / `dry_run` / `teaching` / `dispatch` / `closure` / `ledger_core` / `doctor`），全部在 ARCH rev19 的
  `modules` 里（`E_ARCH_MODULE_UNKNOWN` 为零）；层只用 ARCH 自己声明的 `domain/service/io/cli`。
  `dispatch` / `closure` / `ledger_core` / `doctor` 是与既有图共享的模块，每个都写一条
  `handover{to_drawing:DRW-0021}`，说明本图承接的增量（A5 的属主口径）。`review_checks`
  只被跨图消费（提交门复用 `gates` 口径），本图**不声明**它的模块与符号；`ledger_shapes`
  （payload 形状表）同样不在 ARCH rev19 的模块表里，本图不声明它，只在 T03 的交付物里登记
  「在该文件补 drawing.activated 形状」的写权与归宿。
- **触发器闭集**：`touches` 只用 `config/contract/time/persistence/state/errors/output/typing` 八个词，
  每个词都有对应 `declarations`（`E_ARCH_DECL_MISSING` 为零）。`W_ORDER_DECLARED_ONLY` 的警告
  来自「`depends_on` 只表达顺序、消费关系写在 wiring 与符号 produces/consumes 上」，本图不靠
  `consumes` 伪造跨任务的数据依赖。

## 7. 已知边界与未证明事项

1. **M7 新码未登记**：`E_SUBMIT_*` / `E_STAGE_SKIP` / `E_DISPATCH_*` / `E_DRAWING_NOT_ACTIVE` /
   教学门拒绝码都只在 PRD rev33 里被点名，尚未进 `DRAWING_CODES` / `codes` / `ledger_codes`。
   `code_registry` 不在 ARCH rev19 的模块表里，本图**不声明它**、也不改码表；新码登记与
   `KNOWN_REJECT_CODES` 的并集接线列入 M7 收口债（owner: supervisor，到期: M7 收口前）。
   wiring 负例因此只绑已登记码，对应关系逐条写在 `negative_case`。
2. **注册态前置不在本图**：`drawing check` 的注册门还要求 `reviews/DRW-0021.rev1.placeholder.json`
   （或 `@2` 评审记录）与 `arch/impacts/` 里 (PRD rev33 × ARCH rev19) 的影响面记录；两处都不在
   本 worker 的写权内（`reviews/**`、`arch/**`）。本图只声明它们为注册前置，不伪造。
   `E_IMPACT_GRANT_SHAPE` 是 hold 的附带诊断（既有 `arch/grants/GRANT-M5C-M6-2026-11-12.json`
   的 `expires_at` 需要注入时钟才判得了），影响面记录落地后随之消失。
3. **PRD rev33 的首图评审门与 `@2` 记录不兼容**：`prd_revision.review_gate`（REQ-78/79/80/81）
   读的是 legacy 形状（顶层 `artifact` + `atomicity`/`architecture`/`capabilities`/`reviewer`/
   `blind_extraction` 段），而 `reviews/PRD-0001.rev33.review.json` 是 `codist/review@2` 报告
   （`input.artifact`，无上述段），于是首张钉 rev33 的图会收到 9 条 `E_DECISION_*`。这不是本图
   能改的：要么把该版本评审升级成 legacy 记录，要么让首图门读 `@2`（`src/**` 的改动）；
   同一根因也挡 DRW-0020，本图记录为上游阻塞（见 `blocked.md`）。
4. **跨图边升级**：DRW-0020 注册后，`package_installed(codist.worker_*)` 三条前置应升级为
   `depends_on` 的 `DRW-0020/Txx`，并在两图之间补 handover/依赖边；这一步由督导在 M7 注册期做，
   本图不提前写一个指不到已注册图的边（那会报 `E_DEPEND_UNKNOWN_DRAWING`）。
5. **本图不执行 case**：red 探针在施工轮前应保持失败；T01–T05 的 green 与 T06 的十步回归在施工轮前
   都会失败，这是施工合同，不是「已通过」。
6. **confirmation 的键闭集**：`codist/drawing@7` 的 `confirmation` 只允许
   `{by, at, drawing_hash, capability_ref}` 四键（`E_FIELD_UNKNOWN` 会拒其它键），所以「范围理由」
   写在本节与 §4/§5，不塞进签名对象；代签授权在 `capability_ref` 里。
7. **干跑口径**：`dispatch/DRW-0021/dry-run.md` 是**注册前的静态自检**（解析机器块、`--stage list`、
   pin/scope/认领/`@7` 形式判据），与 REQ-144 的「独立代码 worker 只读干跑」不是同一件事；
   后者的记录同样是这个文件路径，施工/签署前由督导按 REQ-144 补真干跑，本图不声称已经跑过。
"""


def main() -> None:
    block = build_block()
    normalize_block(block)
    digest = drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": (datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()),
        "capability_ref": "operator@2026-11-16T02:00+08:00:authorize-M7-worker-runtime#sign-drawing",
        "drawing_hash": digest,
    }
    text = PROSE.rstrip() + "\n\n<!-- codist-drawing:begin -->\n```codist-drawing\n"
    text += json.dumps(block, ensure_ascii=False, indent=2)
    text += "\n```\n"
    target = ROOT / "drawings" / "DRW-0021.md"
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"written {target} hash={digest} at={block['confirmation']['at']}")


if __name__ == "__main__":
    main()
