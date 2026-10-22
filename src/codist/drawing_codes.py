"""图纸校验码闭集（恰好 48 个）与 finding 构造。

码表见 ``reqdiscuss/codist/DRAWING.draft.md`` §8；闭集的意义与 ``codes.py`` 相同：
校验器不许临时发明分类，新增码必须先改契约文档（R4、R6）。

每个码都必须带可执行的 ``fix``——点名加哪个字段、删哪条边、改成什么形状。
``tests/test_drawing_codes_have_fix.py`` 强制 45 个码都有 fix 且都在契约文档里。
"""

from __future__ import annotations

from .codes import Code

DRAWING_CODES: dict[str, Code] = {
    # §8.1 结构（9）
    "E_BLOCK_MISSING": Code("在正文后加恰好一个 ```codist-drawing 围栏，围栏内放 JSON 对象"),
    "E_BLOCK_DUPLICATE": Code("删掉多余围栏，只保留一个 codist-drawing 块"),
    "E_BLOCK_NOT_JSON": Code("按 JSON 语法修正：去掉注释与尾逗号，检查引号与括号配对"),
    "E_DOC_BOM": Code("以 UTF-8 无 BOM 重新保存文件"),
    "E_SCHEMA_UNKNOWN": Code('把 schema 改成 "codist/drawing@1"'),
    "E_FIELD_MISSING": Code("按 path 指向的位置补上该必填字段"),
    "E_FIELD_UNKNOWN": Code("删掉未定义字段，或改成正确字段名（常见：deps → depends_on）"),
    "E_TYPE_MISMATCH": Code("按 message 把该字段改成声明的类型（字符串 / 整数 / 数组 / 对象）"),
    "E_FIELD_OUT_OF_RANGE": Code("按 message 改正长度、条数或取值范围；删除多余项或补足最小条数"),
    "E_SCOPE_EMPTY": Code(
        "补 scope{req_refs:[...],ac_refs:[...]}，两侧都非空、不重复，列出本图负责的条目"
    ),
    # §8.2 标识（4）
    "E_ID_FORMAT": Code("改成 DRW-0001 / T01 / EP-01 / W-01 / ADR-001 / M1 形状"),
    "E_ID_DUPLICATE": Code("给重复的 id 重新编号，并同步 depends_on、wiring、created_by 等引用"),
    "E_REVISION_NOT_MONOTONIC": Code("把 revision 改成 drawings/REGISTRY.json 里最大 revision + 1"),
    "E_REVISION_REWRITTEN": Code("同 revision 的机器块已存在且哈希不同：恢复旧内容，或升 revision 后重签"),
    # §8.3 图（6）
    "E_DEPENDS_UNKNOWN": Code("把 depends_on 改成已存在的 task_id，或补上被依赖的那个任务"),
    "E_DEPENDS_CYCLE": Code("删一条依赖边打破环，并在 order_reason 写明为什么是这个顺序"),
    "E_ENTRY_UNREACHABLE": Code("让它依赖某个已连接任务，或删掉它；entry 必须是唯一无依赖任务"),
    "E_INTEGRATION_MULTIPLE": Code("只保留一个 kind:\"integration\"，其余改成 kind:\"build\""),
    "E_INTEGRATION_NOT_LAST": Code(
        "在集成任务的 depends_on 补齐所有其他 task_id，并在 steps 加入每个入口的 e2e 命令"
    ),
    "E_PRD_HASH_MISMATCH": Code(
        "重跑 codist prd register / check，把 registry、账本与产物里的 prd_hash 复制进 prd.hash"
    ),
    # §8.4 追溯（5）
    "E_TRACE_EMPTY": Code('补 traces{prd:{id,rev,hash},req_refs:[...],ac_refs:[...]}，至少 1 个 req + 1 个 ac'),
    "E_TRACE_UNKNOWN": Code("把引用改成 PRD 里存在的 REQ-xx / AC-xx，或先在 PRD 里补该条"),
    "E_TRACE_OUT_OF_SCOPE": Code("把该条加进 scope 对应数组，或留给负责它的里程碑图纸"),
    "E_TRACE_REQ_UNCOVERED": Code("加一个任务，或把该 REQ 挂到已有任务的 traces.req_refs 上"),
    "E_TRACE_AC_UNCOVERED": Code("加一个任务，或把该 AC 挂到已有任务的 traces.ac_refs 上"),
    # §8.5 架构（8）
    "E_ARCH_DECL_MISSING": Code("在 declarations 补上 message 点名的键，并按 §5 的表写全形状"),
    "E_ARCH_DECL_NA_NO_REASON": Code('补 reason：为什么该声明不适用；不接受 {"status":"na"} 空理由'),
    "E_ARCH_REF_UNKNOWN": Code("先在 layers / modules 里声明该 id，或把引用改成已存在的 id"),
    "E_LAYER_VIOLATION": Code("改调用方向，或改 layers 的 may_depend_on 并写 ADR 说明"),
    "E_CEILING_INVALID": Code(
        '填正整数：{"file_lines":400,"type_members":15,"method_lines":60}'
    ),
    "E_ORPHAN_AUTHORITY": Code("加一条 wiring 把调用方接到该 authority，或删掉这项能力"),
    "E_AUTHORITY_DUPLICATE": Code("只留一个任务声明该 authority，另一个改成消费方并删掉重复项"),
    "E_AUTHORITY_EMPTY": Code('补 declarations.authority_of:["模块id#符号"]，写清本任务交付的能力'),
    # §8.6 接线（4）
    "E_WIRING_DANGLING": Code("改成已声明的 entrypoint:EP-xx 或 模块id#符号"),
    "E_WIRING_NO_E2E": Code('补 e2e{cmd,expect_exit}：真跑入口命令，不是单测'),
    "E_WIRING_NO_NEGATIVE": Code('补 negative{cmd,expect_exit}：畸形输入必须被拒绝'),
    "E_ENTRYPOINT_NO_E2E": Code("补 e2e{cmd,expect_exit}，cmd 与 invoke 一致"),
    # §8.7 步骤（6）
    "E_STEP_NON_CONTIGUOUS": Code("把 steps[].n 从 1 重排到 N，不留空号、不重复"),
    "E_STEP_NO_RUN": Code("补 run{id,cmd,expect_exit}；cmd 用 {python} -m ..."),
    "E_DONE_WHEN_NO_FAIL": Code('在 done_when.fail 写至少一条“看着绿但不算过”的反例断言'),
    "E_CMD_NOT_PORTABLE": Code("改成 {python} -m ... + 仓库相对 POSIX 路径，去掉盘符、绝对路径与 ~"),
    "E_RED_EXPECT_ZERO": Code(
        "把该步 run.expect_exit 改成 1（red 的收据是失败），或去掉 intent:red 改成绿灯步骤"
    ),
    "E_RED_NO_EXPECT": Code(
        '补 expect:"失败且原因匹配：<具体原因>"，说明红在哪、为什么不是测试自身写错'
    ),
    # §8.8 其他（2）
    "E_EVIDENCE_UNKNOWN": Code("把 done_when.evidence 改成某个 step 的 run.id，或补上对应 run"),
    "E_FORBIDDEN_INVALID": Code('改成仓库相对 POSIX glob，如 ".git/**"，不要绝对路径或 ..'),
    # §8.9 确认与一致性（3）
    "E_CONFIRMATION_MISSING": Code(
        '补 confirmation{"by":"operator","at":"<UTC>","drawing_hash":"<当前重算值>"}'
    ),
    "E_CONFIRMATION_STALE": Code("机器块改过了：把 confirmation.drawing_hash 更新为重算值并重新确认"),
    "E_CONFIRMATION_BY_INVALID": Code(
        '改成 by:"operator"，或给 supervisor 补覆盖本图的 capability_ref'
    ),
}


def spec(code: str) -> Code:
    """取图纸码定义；闭集之外直接报错，不允许静默放过。"""
    try:
        return DRAWING_CODES[code]
    except KeyError as exc:  # pragma: no cover - 只在写错码名时触发
        raise KeyError(f"未登记的图纸校验码：{code}") from exc


def drawing_finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条图纸校验结果；字段顺序与 ``codes.finding`` 一致。"""
    code_spec = spec(code)
    return {
        "code": code,
        "severity": code_spec.severity,
        "path": path,
        "message": message,
    }
