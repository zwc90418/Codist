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


def finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条校验结果。字段顺序固定，便于人读与测试比对。"""
    code_spec = spec(code)
    return {
        "code": code,
        "severity": code_spec.severity,
        "path": path,
        "message": message,
    }
