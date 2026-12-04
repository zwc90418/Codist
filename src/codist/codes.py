"""PRD 校验码闭集与 finding 构造。

码表见 ``docs/PRD.draft.md`` §5.2。闭集的意义：校验器不许临时发明分类；
新增码必须先改契约文档，再加进这里（R4 单一事实来源、R6 错误分类）。

每个码都必须带 ``fix``（可执行的下一步），由 ``tests/test_codes_have_fix.py``
强制——只报错不给路的门禁，操作员没法用。
"""

from __future__ import annotations

from collections.abc import Container
from dataclasses import dataclass


def is_known(code: object, known: Container[str]) -> bool:
    """判断候选值是否属于调用方提供的拒绝码集合。"""
    return isinstance(code, str) and code in known


@dataclass(frozen=True, slots=True)
class Code:
    """一个校验码：固定严重度 + 一句可执行的修正建议。"""

    fix: str
    severity: str = "block"


CODES: dict[str, Code] = {
    # 结构
    "E_BLOCK_MISSING": Code("在正文后加恰好一个 ```codist-prd 围栏，围栏内放 JSON 对象"),
    "E_BLOCK_DUPLICATE": Code("删掉多余围栏，只保留一个 codist-prd 块"),
    "E_BLOCK_NOT_JSON": Code("按 JSON 语法修正：去掉注释与尾逗号，检查引号与括号配对"),
    "E_DOC_BOM": Code("以 UTF-8 无 BOM 重新保存文件"),
    "E_SCHEMA_UNKNOWN": Code("把 schema 改为 codist/prd@2"),
    "E_FIELD_MISSING": Code("补上该必填字段"),
    "E_FIELD_UNKNOWN": Code("删掉或改正未定义字段（重点查拼写）"),
    "E_TYPE_MISMATCH": Code("按字段表改正类型（字符串 / 整数 / 数组 / 对象 / 布尔）"),
    # 标识
    "E_ID_FORMAT": Code("按字段表改正 id 格式：PRD-0001 / REQ-01 / AC-01 / Q-01"),
    "E_ID_DUPLICATE": Code("给重复的 id 重新编号，并同步所有引用"),
    "E_REVISION_NOT_MONOTONIC": Code("把 revision 改为 registry 里最大 revision + 1"),
    "E_REVISION_REWRITTEN": Code("同 revision 的机器块已被改过：恢复原内容，或升 revision 后重签"),
    # 语义
    "E_REQ_EMPTY": Code("至少写一条需求"),
    "E_REQ_INFERRED_NO_RATIONALE": Code("给 inferred 需求补 rationale：为什么这样推断"),
    "E_REQ_NO_AC": Code("给该需求至少挂一个验收条目"),
    "E_AC_ORPHAN": Code("把该验收挂到至少一条需求上，或删掉它"),
    "E_AC_UNVERIFIABLE": Code(
        "按 verify 形状重写：command{cmd,expect_exit} / file{path,contains} / "
        "manual{steps,why,judge,due} / cases{cases,setup?}"
    ),
    "E_CMD_NOT_PORTABLE": Code("命令以 {python} 开头，去掉绝对路径、盘符与 ~"),
    "E_AC_CASE_UNBOUND": Code(
        "在 criterion 里按整词逐个点名每个 case id（如 c1、c2）；没被点名的 case 删掉或补进 criterion"
    ),
    "E_OUT_OF_SCOPE_EMPTY": Code("至少写一条不做什么（item + reason）"),
    "E_OPEN_QUESTION_BLOCKING": Code("先解决该 blocking 问题，或改成 blocking:false 并写清理由"),
    # 一致性
    "E_CONFIRMATION_MISSING": Code("让操作员确认后写入 confirmation{by:'operator', at, digest}"),
    "E_CONFIRMATION_STALE": Code("看差异后重新确认，并把当前 req/ac 存进 confirmation.projection"),
    "E_REGISTRY_MISMATCH": Code("registry、账本事件与产物不一致：跑 prd register 重建索引与产物"),
    # 实现时补的两个空洞（见 docs/PRD.draft.md 变更记录）
    "E_FIELD_OUT_OF_RANGE": Code("按字段约束改正取值：长度、范围、枚举"),
    "E_PREFLIGHT_HEADER_MISSING": Code("按报错模板在 prompt 前 10 行插入机器头，重跑 py -m codist.next preflight --prompt-file <p>"),
    "E_PREFLIGHT_TEST_MISSING": Code("将报错中的 tests.test_* 改成 tests/ 下实际存在的模块，再运行该 unittest 命令"),
    "E_PREFLIGHT_WRITE_UNAUTHORIZED": Code("从 prompt 的 write= 移除越权路径，或先请督导更新已注册图纸/修补单，再重跑预检"),
    "E_AC_UNKNOWN_REF": Code("把引用改成已定义的 AC id，或补上该验收条目"),
    # 需求可追溯性：PRD 里的每条需求都必须有来路（见 reqdiscuss/codist/2026-10-21-traceability.md）
    "E_REQ_NO_SOURCE": Code(
        "给该需求补 source_refs，指向它来自的 reqdiscuss 章节锚点（跑 codist.sources index 查 id）"
    ),
    # 术语表（REQ-28 / AC-57）：术语必须在 PRD 自己的术语表里有定义与来源
    "E_TERM_UNDEFINED": Code("在 PRD 术语表定义该术语，或改掉这个词"),
    "E_TERM_NO_SOURCE": Code("给术语定义补 source_refs 回指 reqdiscuss 锚点"),
    "E_SRC_COVERAGE_OPEN": Code(
        "先跑 codist.sources check --prd <该文件>，把每个未判定 / 未回指的锚点改绿后再注册"
    ),
    # 需求侧一致性（warning）
    "E_REQ_REF_UNKNOWN": Code(
        "把名字改成闭集里已有的，或先在 EVENT_TYPES / 谓词闭集里登记；规模不一致就把数字改准",
        severity="warn",
    ),
    "E_AC_UNREACHABLE": Code(
        "把验收命令指向已存在的模块或测试文件；测试还没交付就先交付它，别让 AC 悬空",
        severity="warn",
    ),
}


def spec(code: str) -> Code:
    """取码的定义；闭集之外直接报错，不允许静默放过。"""
    try:
        return CODES[code]
    except KeyError as exc:  # pragma: no cover - 只在写错码名时触发
        raise KeyError(f"未登记的校验码：{code}") from exc


WORKER_CODES: dict[str, Code] = {
    "BLOCK_ROUTE_MISMATCH": Code("重跑 py -m codist.next --json，按工具给出的三轴和目标重新派发"),
    "BLOCK_WORKER_DENYLIST": Code("核对错误路径或本轮 denylist.json，向督导申请修复后重新派发"),
    "BLOCK_WORKER_CONTEXT": Code("核对账本当前任务、注册 pin 与制品；修复缺失或漂移后重跑 worker run"),
}


def finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条校验结果。字段顺序固定，便于人读与测试比对。"""
    code_spec = spec(code)
    return {
        "code": code,
        "severity": code_spec.severity,
        "path": path,
        "message": message,
    }


CODE_REVIEW_FINDING_CODES = frozenset({
    "BIZ_NOT_IMPLEMENTED", "BIZ_AC_MISMATCH", "BIZ_WIRING_MISSING", "BIZ_WIRING_STRICT_PARSE_MISSING",
    "BREAK_UNDECLARED_FILE", "BREAK_API_CHANGED", "BREAK_TEST_REMOVED", "BREAK_FORBIDDEN_HIT",
    "ARCH_LAYER_VIOLATION", "ARCH_GOD_TYPE", "ARCH_DUPLICATE_TRUTH", "ARCH_NAMING",
})

REVIEW_BLOCK_CODES = {
    "E_REVIEW_FILE_MISSING": Code("传入已有的 codist/review@2 JSON 报告路径；不要传 review.md"),
    "E_REVIEW_LINE_NOT_JSON": Code("将报告保存为 UTF-8 JSON 对象，修正解析位置的引号、逗号或括号"),
    "E_REVIEW_SEQ_GAP": Code("从原始收据恢复缺失的序号；无法恢复就重跑评审"),
    "E_REVIEW_NO_START": Code("重跑评审，保留通道的开始收据"),
    "E_REVIEW_NO_END": Code("等评审完整结束再提交；没有结束收据就重跑"),
    "E_REVIEW_PASS_ORDER": Code("按题面给定的 pass 顺序重跑评审"),
    "E_REVIEW_PASS_UNCLOSED": Code("完成该 pass 并补齐其结束收据，再提交报告"),
    "E_REVIEW_FINDING_OUTSIDE_PASS": Code("将 finding 归回产生它的 pass，再导出报告"),
    "E_REVIEW_DUP_FID": Code("给重复 finding 改用唯一 ID，并同步所有引用"),
    "E_REVIEW_SEVERITY_INVALID": Code("按真实影响将 finding 的 severity 填为 P0、P1、P2 或 P3"),
    "E_REVIEW_PASS_FIELD_MISSING": Code("按评审题面补齐该 pass 的必填字段和证据"),
    "E_REVIEW_LOCUS_INVALID": Code("将 finding 的 path 和行号指向受审制品中的实际位置"),
    "E_REVIEW_CODE_UNKNOWN": Code("按实际问题选用 CODE_REVIEW_FINDING_CODES 中的码，非代码报告维持原分类"),
    "E_REVIEW_BLAST_UNREPORTED": Code("在三透镜作答的 break 栏为每条未声明路径补一条 finding 并重出绑定报告"),
    "E_REVIEW_FORBIDDEN_HIT": Code("撤回命中禁止写集的改动并重新生成受审束，再跑评审"),
    "E_REVIEW_VERDICT_MISMATCH": Code("用现有放行规则重算结论；未解决的阻断项不得判通过"),
    "E_REVIEW_PACKAGE_MISMATCH": Code("按当前受审制品和派工收据重新生成绑定报告，不复用旧报告"),
}
REVIEW_JSONL_FORBIDDEN = "E_REVIEW_JSONL_FORBIDDEN"


# 其他入口的终态码：不进 drawing_finding 的闭集，由 drawing_codes 再导出并统一登记进码表文档。
OTHER_CODES: dict[str, dict[str, str]] = {
    **{code: {"group": "评审报告", "owner": "T04", "fix": spec.fix} for code, spec in REVIEW_BLOCK_CODES.items()},
    "E_REVIEW_RECORD_MISSING": {
        "group": "评审报告", "owner": "T04",
        "fix": "生效后不支持关闭收据门；移除 --no-placeholder，补齐本版文档评审收据后重试",
    },
    REVIEW_JSONL_FORBIDDEN: {"group": "评审报告", "owner": "T04", "fix": "归档并移出 reviews/ 下的 review.jsonl；仅保留 @2 JSON 报告作为放行依据"},
    **{code: {"group": "8.5 架构", "owner": "C4", "fix": fix}
        for code, fix in {
            "E_ARCH_BLOCK_JSON": "将 ARCH 文件保存为 UTF-8，修正机器块为合法 JSON 对象",
            "E_ARCH_MODE": "声明 standard 或 minimal",
            "E_ARCH_MINIMAL_LIMIT": "minimal 最多三个组件、单部署、无并发；否则选 standard",
            "E_ARCH_MINIMAL_WAIVER": "填写 minimal 豁免与非空理由",
            "E_ARCH_BOUNDARY_MISSING": "为组件补一条边界反例",
            "E_ARCH_CLOCK_READ": "修复缺失源码；改用注入时钟或登记有效的限期例外",
            "E_ARCH_COMPONENT_UNKNOWN": "引用已声明的组件 ID",
            "E_ARCH_DRIVER": "声明至少一条驱动，按契约填写场景、优先级和预算",
            "E_ARCH_EVIDENCE_KIND": "为真实证据声明合法类型",
            "E_ARCH_EVIDENCE_MISSING": "声明至少一条带证据的现状断言",
            "E_ARCH_EVIDENCE_UNKNOWN": "引用仓库内实际存在的证据",
            "E_ARCH_GAP_INCOMPLETE": "写全差距的现状、目标、owner 与期限",
            "E_ARCH_GAP_MISSING": "声明现状与目标之间的差距",
            "E_ARCH_LAYER_IMPORT": "移除未获基线豁免的越层导入，改用已允许的依赖方向",
            "E_ARCH_LAYER_IMPORT_INPUT": "修复不可扫描的 Python 源码或越层允许清单格式",
            "E_ARCH_LAYER_IMPORT_OVERDUE": "移除到期例外对应的越层导入",
            "E_ARCH_MIGRATION_ORDER": "按原切片顺序和期限排列迁移步骤",
            "E_ARCH_MIGRATION_STEP": "写全迁移切片及连续步骤",
            "E_ARCH_MODULE": "补齐模块声明",
            "E_ARCH_MODULE_DUPLICATE": "每个源码模块只映射一次",
            "E_ARCH_MODULE_GHOST": "将 planned 模块列入目标态",
            "E_ARCH_MODULE_MISSING_FILE": "提供源码或将模块声明为 planned 并列入目标态",
            "E_ARCH_MODULE_STATUS": "声明 existing 或 planned",
            "E_ARCH_MODULE_UNMAPPED": "为漏项补 existing 映射",
            "E_ARCH_MODULE_UNREADABLE": "指向包含可读 src/codist Python 模块的工作区；不能用空目录核验模块映射",
            "E_ARCH_PLAN_ONLY_CLAIM": "以实现或物化产物证明现状，不引用计划代替",
            "E_ARCH_PRD_HASH": "钉到账本登记的 PRD 内容 hash",
            "E_ARCH_PRIORITY": "为架构驱动填写正整数优先级",
            "E_ARCH_RATCHET": "修复规模基线、源码或不完整的审批",
            "E_ARCH_RATCHET_GROWTH": "退回基线或提供足额授权",
            "E_ARCH_RATCHET_NEW": "移除新增违规或将新文件降到行数上限以内",
            "E_ARCH_TARGET_MISSING": "声明目标态及有效的模块和需求引用",
            "E_ARCH_TYPE": "按 ARCH 契约修正字段类型",
            "W_ARCH_BUDGET_UNCALIBRATED": "实测预算后记录校准结果",
            "W_ARCH_LAYER_IMPORT_STALE": "从越层允许清单删除源码中已不存在的导入边",
            "W_ARCH_RATCHET_APPROVED": "复核审批依据与行数上限",
            "W_ARCH_SCOPE_UNRESOLVED": "在钉住的 PRD 中确认层与模块契约对应的需求",
        }.items()
    },
    "E_ARCH_CLOCK_STRUCTURE": {"group": "8.5 架构", "owner": "C8-A",
        "fix": "恢复 clock.py 的核准字节和精确文件名，移除同名遮蔽条目。有意改动须同步更新 CLOCK_SEAL 并走评审",
    },
    "E_LEDGER_SCHEMA": {
        "group": "9.1 账本", "owner": "T09",
        "fix": "按 11 字段封套与 type 闭集修正事件；坏段先归档再修",
    },
    "E_PAYLOAD_TOO_LARGE": {
        "group": "9.1 账本", "owner": "T09",
        "fix": "把 payload 压到 4 KiB 以内，或拆成多条事件",
    },
    "E_PORT_PATH": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "改成仓库相对 POSIX 路径",
    },
    "E_PORT_HOSTNAME": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "主机名只放运行时配置，不进仓库",
    },
    "E_PORT_SECRET": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "删掉明文凭据，改用 DSH_HOME 下的凭据文件",
    },
    "E_PORT_EXEMPTION_EXPIRED": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "续期或删除该豁免；过期的条目不生效，被豁免的路径重新参与扫描",
    },
    "E_DOCTOR_MISSING": {
        "group": "9.2 可移植性", "owner": "T06",
        "fix": "按 doctor 摘要补缺失项（解释器/包/布局/凭据）",
    },
    "E_ANCHOR_MISSING": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "恢复基线里的锚点，或按单调规则先改基线再重建",
    },
    "E_TERM_UNDEFINED": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "在 PRD 术语表定义该术语，或改掉这个词",
    },
    "E_TERM_NO_SOURCE": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "给术语定义补 source_refs 回指 reqdiscuss 锚点",
    },
    "E_AC_UNREACHABLE": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "把验收命令指向已存在的模块或测试文件；测试还没交付就先交付它",
    },
    "E_REQ_REF_UNKNOWN": {
        "group": "9.3 PRD 侧", "owner": "T08",
        "fix": "把名字改成闭集里已有的，或先在闭集常量里登记",
    },
    "E_SCOPE_DRIFT": {
        "group": "9.4 越界", "owner": "T02",
        "fix": "把改动限制在声明覆盖的路径与行区间；越界改动要先改声明",
    },
    "E_SCOPE_DECL_INVALID": {
        "group": "9.4 越界", "owner": "T02",
        "fix": "按声明的形状修正：路径用仓库相对 POSIX、目录条目以 / 结尾、目标不得在禁区",
    },
    "E_SUPERVISOR_ALREADY_RUNNING": {
        "group": "9.9 机器督导", "owner": "T01",
        "fix": "确认已有 supervisor run 持有 run/supervisor/supervisor.lock；不要删锁文件，等旧实例退出或先优雅停机再重试",
    },
    "E_SUPERVISOR_QUEUE_INVALID": {
        "group": "9.9 机器督导", "owner": "T01",
        "fix": "按 codist/supervisor-queue@1 修正 run/supervisor/queue.json；损坏文件先备份再用 queue add/list 重建，不要手改账本",
    },
    "E_DEPENDS_CYCLE": {
        "group": "9.9 机器督导", "owner": "T04",
        "fix": "先注册图纸，再按跨图 depends_on 的拓扑顺序入队；有环时先修正依赖并重新注册",
    },
    "E_SUPERVISOR_QUEUE_CYCLE": {
        "group": "9.9 机器督导", "owner": "T01",
        "fix": "检查 queue.json 的 depends_on 与 pending 链，删掉回指边或调整入队顺序，保证 DAG 无环后重新 queue add",
    },
    "E_SUPERVISOR_WAKE_INVALID": {
        "group": "9.9 机器督导", "owner": "T01",
        "fix": "按 wake_packet.json 契约补齐 trigger/reason/actions 与证据路径；异常分支先落合法唤醒包再继续",
    },
    "E_SUPERVISOR_BUDGET_ACTION": {
        "group": "9.9 机器督导", "owner": "T01",
        "fix": "人工 --action kill 立即回收进程树；--action extend 必须带正整数 --extra-seconds；只有无人响应时的自动回收才须同时满足失联宽限与 timeout_s",
    },
    "E_CONFIG": {
        "group": "9.10 配置入口", "owner": "T04",
        "fix": "按返回的 fix 修正 .codist/agents.json 中相关字段的结构、类型和取值，再重跑原命令；不要用默认值掩盖非法配置",
    },
    "E_TEST_ISOLATION": {
        "group": "9.11 测试隔离", "owner": "T02",
        "fix": "将测试对真实 ledger/ 或 drawings/ 的读写迁到隔离临时根，或改用允许的 Python 选项重跑 unittest；不要用 skip 绕过隔离门",
    },
}
