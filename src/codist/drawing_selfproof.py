"""图纸严判层（``@3``）：交付物追溯与自证一致性。

两个需求、两组独立判定：

- REQ-62（AC-81）：交付物必须回指 REQ/AC（或登记 ``infrastructure``）；每条
  command 型 AC 的 ``verify.cmd`` 必须被认领它的任务的某个步骤实际执行。
  比对按归一化后的测试目标集合与命令入口，不按字面字符串；``traces`` 只证明
  引用存在，不证明能力被生产。
- REQ-69（AC-88）：声明必须与事实一致——``created_by`` 是该入口 authority 的
  属主或显式 ``resolution_by``；``task_accepted(X)`` 的 X 在 ``depends_on``
  闭包里且不是自己；``prd_registered(PRD, N)`` 的版本真实；每条步骤命令能解析
  到入口 invoke、已声明模块或运行器白名单；每条 wiring 的 from 入口被创建者
  下游步骤走到；``e2e.cmd`` 与 ``invoke`` 同一签名（或以测试命令 +
  ``e2e.covers`` 声明它证明的就是 invoke 指向的模块，见 :func:`e2e_covers_invoke`）。

只判输入（机器块 + PRD 块 + 显式版本表），不读工作树；``@2`` 及更早版本只读
兼容，不跑这一层（C-1：新规则不回溯旧图）。
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Mapping, Sequence

from .declarations import schema_version
from .drawing_schema import (
    ENTRY_REF_REASON, add, arch_of, is_dict, is_int, is_list, is_str, items, nonempty, tasks_of,
)
from . import entry_authority
from .plan_model import milestone_ancestors

_TASK_ACCEPTED = re.compile(r"task_accepted\(\s*([^)]+?)\s*\)")
_PRD_REGISTERED = re.compile(r"prd_registered\(\s*([^,]+?)\s*,\s*(\d+)\s*\)")
_OPTIONAL_SEGMENT = re.compile(r"\[[^\]]*\]")

#: 运行器白名单：``unittest`` 由解释器直接执行，目标由参数给出，不属于图纸模块。
RUNNER_WHITELIST = frozenset({"unittest"})
#: 只影响输出的 unittest 旗标；其余参数（尤其 ``discover -s/-t/-p``）参与签名。
#: ``-f/--failfast`` **不在这里**：它会让第一个失败之后的用例不执行，
#: discover 覆盖判定必须把它当成签名的一部分（codex round8c P2）。
UNITTEST_NOISE = frozenset({
    "-v", "--verbose", "-q", "--quiet", "-b", "--buffer", "-c", "--catch",
    "--locals",
})
#: 带一个取值的 unittest 选项：值进签名，不能当成测试目标。
UNITTEST_VALUE_OPTS = frozenset({
    "-k", "--durations", "-s", "--start-directory", "-t", "--top-level-directory",
    "-p", "--pattern",
})
#: ``discover`` 子命令的签名标记：unittest 后**第一个**位置参数才是子命令（Python 同此）。
#: 只有带这个标记的 key 才按“整仓发现”语义判覆盖，``-v discover`` 里的 discover 不是。
_DISCOVER_MARK = ("#discover", "")
#: discover 的三个带值选项 → 语义名；其余选项（尤其 ``-k``）会让实际跑到的用例变窄。
_DISCOVER_OPTS = {
    "-s": "start", "--start-directory": "start",
    "-t": "top", "--top-level-directory": "top",
    "-p": "pattern", "--pattern": "pattern",
}
_DEFAULT_PATTERN = "test*.py"
#: “给了带值选项但没给值”的哨兵。真实 unittest 会在 argparse 阶段退 2，
#: 这种命令**不能**按默认值当成覆盖整个范围（codex round9 P1-1）。
_MISSING_VALUE = "\x00<missing>"
#: argparse 也接受负数当取值（例如 ``--durations -1``）；不能把 ``-1`` 当成缺值。
_NEGATIVE_NUMBER = re.compile(r"-\d+(?:\.\d+)?")


def _is_option_value(token: str) -> bool:
    """该 token 能否作为带值选项的取值：非选项 token，或 argparse 接受的负数。"""
    return not token.startswith("-") or bool(_NEGATIVE_NUMBER.fullmatch(token))

_CommandKey = tuple[str, tuple[str, ...], tuple[tuple[str, str], ...]]


def _unittest_key(tokens: list[str]) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]]:
    """拆出测试目标与选项：目标顺序无关、可超集；选项与取值按原顺序精确比较。

    ``discover`` 是子命令不是测试目标：它自己带一个签名标记，选项照原顺序保留
    （``-s/-t/-p`` 的范围是签名的一部分）。
    """
    discover = bool(tokens) and tokens[0] == "discover"
    if discover:
        tokens = tokens[1:]
    targets: list[str] = []
    options: list[tuple[str, str]] = []
    position = 0
    while position < len(tokens):
        token = tokens[position]
        if token in UNITTEST_VALUE_OPTS:
            if position + 1 < len(tokens) and _is_option_value(tokens[position + 1]):
                options.append((token, tokens[position + 1]))
                position += 2
            else:
                # 选项缺值：真实 CLI 会退 2（argparse 拒绝），不能按默认范围判覆盖。
                options.append((token, _MISSING_VALUE))
                position += 1
            continue
        if token in UNITTEST_NOISE:
            position += 1
            continue
        if token.startswith("-"):
            options.append((token, ""))
            position += 1
            continue
        targets.append(token)
        position += 1
    if discover:
        options.insert(0, _DISCOVER_MARK)
    return (tuple(sorted(targets)), tuple(options))


def _discover_marked(key: _CommandKey) -> bool:
    """这条 unittest key 是不是 ``discover`` 子命令。"""
    return bool(key[2]) and key[2][0] == _DISCOVER_MARK


def _normalize_directory(value: str) -> str | None:
    """把 discover 的 ``-s/-t`` 归一化成仓库相对 POSIX 目录；绝对路径或 ``..`` 返回 ``None``。"""
    token = value.strip().replace("\\", "/")
    if token.startswith("/") or re.match(r"[A-Za-z]:", token):
        return None
    while token.startswith("./"):
        token = token[2:]
    if not token:
        return "."
    token = token.rstrip("/")
    if not token or token == ".":
        return "."
    parts = token.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    return "/".join(parts)


def _discover_scope(key: _CommandKey) -> tuple[str, str, str] | None:
    """discover 步骤的 ``(start, top, pattern)``；出现未知/收窄选项或多目标时返回 ``None``。"""
    if not _discover_marked(key) or key[1]:
        return None
    if any(value == _MISSING_VALUE for _option, value in key[2]):
        return None  # 带值选项缺值：真实 discover 会退 2，不认覆盖
    start = top = pattern = None
    for option, value in key[2][1:]:
        kind = _DISCOVER_OPTS.get(option)
        if kind is None:
            return None  # -k/-f/未知选项：实际跑到的用例可能不是全范围
        if kind == "start":
            start = value
        elif kind == "top":
            top = value
        else:
            pattern = value
    start_dir = _normalize_directory(start or ".")
    if start_dir is None:
        return None
    top_dir = _normalize_directory(top or start_dir)
    if top_dir is None or top_dir != ".":
        # ``-t`` 不是仓库根时，discover 会把测试按另一个顶层名导入（例如 ``test_x``
        # 而不是 ``tests.test_x``），与 AC 的模块身份对不上；不可证就不认。
        return None
    pattern_value = (pattern or _DEFAULT_PATTERN).strip()
    if not pattern_value:
        return None
    return start_dir, top_dir, pattern_value


def _under(path: str, directory: str) -> bool:
    """``path`` 是否在目录之下（目录 ``.`` 表示整个仓库）。"""
    if directory == ".":
        return True
    return path == directory or path.startswith(directory + "/")


@dataclass(frozen=True)
class TargetFile:
    """一个 unittest 目标解出的**来源文件**事实（由读取层提供，纯函数消费）。

    ``path`` 是仓库相对 POSIX 文件路径；``packages`` 是从仓库根到该文件之间**含
    ``__init__.py``、能被 unittest 发现递归进去**的目录集合。纯函数拿这两样判
    “这个目标会不会被那条 discover 收集”，不再按点号段数猜。
    """

    path: str
    packages: frozenset[str] = frozenset()
    #: 该模块定义了 ``load_tests``：它会改写/过滤 discover 收集到的用例集合，
    #: 纯函数层无法证明“指定的 AC 真被收集”，因此不认覆盖（codex round8 的提醒）。
    has_load_tests: bool = False


@dataclass(frozen=True)
class TargetResolver:
    """读取层提供的三件事实：目标 → 来源文件；路径 → 目录；路径 → 包。

    ``resolve`` 必须按**导入边界**解析（包优先于同名模块、非包目录不可穿过），
    解不出来返回 ``None``；``is_directory`` / ``is_package`` 只认仓库内真实存在的
    目录（``is_package`` = 目录里有 ``__init__.py``）。三件事实缺一不可——缺了就不认
    discover 覆盖（宁可不认，也不拿“看起来像”的路径当证据）。
    """

    resolve: Callable[[str], TargetFile | None]
    is_directory: Callable[[str], bool]
    is_package: Callable[[str], bool]


def _under(path: str, directory: str) -> bool:
    """``path`` 是否在目录之下（目录 ``.`` 表示整个仓库）。"""
    if directory == ".":
        return True
    return path == directory or path.startswith(directory + "/")


def _directory_inside(directory: str, parent: str) -> bool:
    """目录 ``directory`` 是否在目录 ``parent`` 之内（含相等）。"""
    if parent == ".":
        return True
    return directory == parent or directory.startswith(parent + "/")


def _start_importable(start: str, top: str, is_package: Callable[[str], bool]) -> bool:
    """``-s`` 在 ``-t`` 之下时，从 ``top`` 到 ``start``（含）每一层都必须是包。

    unittest 会先 import 起始目录；``discover -s tests/fixtures -t .`` 这种
    “起始目录不是包”的组合真实运行直接 `ImportError`（codex round8d P1）。
    ``start == top`` 时 discovery 只是扫描这个目录，不要求它是包。
    """
    current = start
    while current != top and current not in (".", ""):
        if not is_package(current):
            return False
        current = current.rsplit("/", 1)[0] if "/" in current else "."
    return True


def _discoverable(path: str, packages: frozenset[str], start: str) -> bool:
    """从 ``start`` 出发 discover 能不能走到这个文件：中间目录必须都是包。

    直接落在 ``start`` 目录里的测试文件不需要包标记（discovery 就在起始目录收集）；
    更深的每一层目录都要有 ``__init__.py``，否则 discovery 不会递归进去。
    """
    parent = path.rsplit("/", 1)[0] if "/" in path else "."
    chain: list[str] = []
    current = parent
    while current not in (".", "") and current != start:
        chain.append(current)
        current = current.rsplit("/", 1)[0] if "/" in current else "."
    return all(item in packages for item in chain)


def _discover_covers(
    step: _CommandKey,
    target: _CommandKey,
    resolver: TargetResolver | None,
) -> bool:
    """整仓 discover 是否真的跑到了这条 unittest 目标（P0 口径，见 DRAWING-CODES 8.16）。

    判据：目标必须**恰好一个**、不带会改变收集范围的选项；步骤必须是 discover 且只带
    ``-s/-t/-p``；``-s``/``-t`` 必须是**真实存在且互相包含的目录**；目标的来源文件
    （由读取层按导入边界解出——点号段数分不清“类/方法”和“子包”，所以不猜）必须
    **严格**落在 ``-s``（且 ``-t``）之内、中间目录都是包、basename 匹配 ``-p``。
    没有 resolver（表驱动调用）、解不出来、目录事实不成立时**一律不认覆盖**；
    反向同样不放宽：多目标、``-k``/``-f`` 等收窄或截断执行的选项、范围外目标，
    都不算执行。
    """
    if len(target[1]) != 1 or target[2] or resolver is None:
        return False
    scope = _discover_scope(step)
    if scope is None:
        return False
    start, top, pattern = scope
    if not resolver.is_directory(start) or not resolver.is_directory(top):
        return False
    if not _directory_inside(start, top):
        return False
    if not _start_importable(start, top, resolver.is_package):
        return False
    resolved = resolver.resolve(target[1][0])
    if resolved is None or resolved.has_load_tests:
        return False
    path = resolved.path
    if start == ".":
        if path.startswith("/") or ".." in path.split("/"):
            return False
    elif not path.startswith(start + "/"):
        return False
    if not _under(path, top):
        return False
    if not _discoverable(path, resolved.packages, start):
        return False
    return fnmatch.fnmatchcase(path.rsplit("/", 1)[-1], pattern)


def command_key(command: Any, *, declared: bool = False) -> _CommandKey:
    """把命令归一化成 ``(入口模块, 测试目标, 选项/参数)``。

    - 去掉 ``{python}`` 与 ``-m``；
    - **只有声明式命令**（图纸里的 `entrypoint.invoke` / `e2e.cmd`，``declared=True``）
      才去掉可选段 ``[...]``；步骤命令与 AC 的 `verify.cmd` 是真实命令行，
      括号可能是 glob 字符类（`-p '[!t]*.py'`），一律保留（codex round8d P1）；
    - ``unittest`` 只忽略 ``-v/-q`` 这类不改变目标的旗标；测试目标允许“步骤
      多跑几个”，但 ``-s/-t/-p/-k`` 等选项及其取值必须逐项相同；
    - 其他命令保留**有序**的全部参数，``codist.demo run --bad`` 不会被当成
      ``run``，交换两个参数的顺序也不会被当成同一个调用。
    """
    if not is_str(command):
        return ()
    text = _OPTIONAL_SEGMENT.sub(" ", command) if declared else command
    stripped = text.strip()
    if not stripped:
        return ()
    tokens = stripped.split()
    if tokens and tokens[0] == "{python}":
        tokens = tokens[1:]
    if tokens and tokens[0] == "-m":
        tokens = tokens[1:]
    if not tokens:
        return ()
    module = tokens[0]
    if module == "unittest":
        targets, options = _unittest_key(tokens[1:])
        return (module, targets, options)
    return (module, tuple(tokens[1:]), ())


#: ``e2e.covers`` 出口只做**字符串相等**，不做任何命令解析（督导 steer-4）：
#: e2e 必须有 ``target``（``tests.x[.Case[.method]]``），且 ``cmd`` 逐字节等于
#: ``{python} -m unittest <target>``。选项、引号、方括号、非 unittest 运行器都不认识，
#: 因不相等被拒；运行时是否真的跑用例留给收口核对（边界写进 DRAWING-CODES）。
_TARGET_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_."
)


def _valid_test_target(target: Any) -> bool:
    """``tests.x`` / ``tests.x.Case`` / ``tests.x.Case.method``：只允许字母数字下划线点。"""
    if not is_str(target) or not target.startswith("tests."):
        return False
    if target.endswith(".") or ".." in target:
        return False
    return all(char in _TARGET_CHARS for char in target)


def e2e_covers_invoke(e2e: Any, invoke_module: str | None) -> bool:
    """``e2e.covers`` 出口（M6 N2）：声明“这条 unittest 证明的是哪个模块”。

    四条同时成立才放行（否则调用方仍报 ``E_E2E_MISMATCH``）：

    1. ``e2e.covers`` 是非空字符串，且命中 ``invoke`` 指向的模块（等于它或以
       ``模块.`` 开头）；
    2. ``e2e.target`` 是 ``tests.x[.Case[.method]]`` 形态（只允许字母数字下划线点，
       不许空白/引号/方括号/``::``/``-`` 开头）；
    3. ``e2e.cmd.strip()`` 逐字节等于 ``{python} -m unittest <target>``；
    4. 运行器只支持 unittest；其它运行器想用 covers 出口就必须改写成 unittest
       入口，或走同签名 e2e。

    只判声明形状，不保证运行时真的执行了用例——放行时给
    ``W_E2E_COVERS_DECLARED`` 留给人看；配置/插件/全跳过/真实覆盖由收口核对。
    """
    if not is_dict(e2e):
        return False
    covers = e2e.get("covers")
    target = e2e.get("target")
    command = e2e.get("cmd")
    if not is_str(covers) or not covers.strip() or not invoke_module:
        return False
    if not _valid_test_target(target):
        return False
    if not is_str(command):
        return False
    if command.strip() != "{python} -m unittest " + target:
        return False
    declared = covers.strip()
    return declared == invoke_module or declared.startswith(invoke_module + ".")


def judge_e2e_edge(
    findings: list[dict[str, str]],
    *,
    position: int,
    entry_id: Any,
    e2e: dict[str, Any],
    invoke: _CommandKey,
    invoke_text: Any,
    label: str,
) -> None:
    """判一条入口的 ``e2e`` 是否与 ``invoke`` 同一条边（普通入口与引用入口共用）。

    同签名 → 放行（旧行为不变）。不同签名 → 满足 ``e2e.covers`` 出口时放行并给
    ``W_E2E_COVERS_DECLARED``（warning，不 block）；否则 ``E_E2E_MISMATCH``，
    message 写清两条出路。``label`` 只改文案（引用入口比的是链上最终 invoke）。
    """
    if not (e2e and is_str(e2e.get("cmd")) and invoke):
        return
    if command_key(e2e.get("cmd"), declared=True) == invoke:
        return
    covers = e2e.get("covers")
    if e2e_covers_invoke(e2e, invoke[0]):
        add(
            findings,
            "W_E2E_COVERS_DECLARED",
            f"/architecture/entrypoints/{position}/e2e/covers",
            f"入口 {entry_id} 的 e2e 是测试命令 {e2e.get('cmd')}，与{label} invoke "
            f"{invoke_text} 不同签名；按 e2e.covers={covers!r} 声明它证明的是 {invoke[0]} "
            "（warning，不 block）——确认这条测试真的覆盖该模块，能同签名时优先同签名",
        )
        return
    add(
        findings,
        "E_E2E_MISMATCH",
        f"/architecture/entrypoints/{position}/e2e/cmd",
        f"入口 {entry_id} 的 e2e 命令与{label} invoke 不是同一个签名："
        f"{e2e.get('cmd')} != {invoke_text}；要么改成与 invoke 同签名，"
        "要么用 e2e.covers 声明这条测试证明的是哪个模块"
        "（covers 必须等于 invoke 指向的模块或以“模块.”开头；covers 出口只认 "
        "e2e.target + 逐字节等于 {python} -m unittest <target> 的 cmd）",
    )


def _covers(
    step: _CommandKey,
    target: _CommandKey,
    resolver: TargetResolver | None = None,
) -> bool:
    """步骤是否执行了目标命令。

    ``unittest`` 允许一个步骤跑多个测试目标（目标集合是步骤集合的子集），
    但选项必须逐项相同；唯一例外是步骤本身是 ``discover``：它按**来源文件**覆盖
    范围内被点名目标的用例（:func:`_discover_covers`），反向不放宽。
    其他命令必须逐参数相同（含顺序与重复）。
    """
    if not step or not target or step[0] != target[0]:
        return False
    # 缺值选项的命令在真实 CLI 里退 2，永远不能当成“执行过”目标命令
    # （codex round9b P1：合法负数取值与缺值混叠时也不能放行）。
    if any(value == _MISSING_VALUE for _option, value in step[2]) or any(
        value == _MISSING_VALUE for _option, value in target[2]
    ):
        return False
    if step[0] != "unittest":
        return step[1] == target[1] and step[2] == target[2]
    if _discover_marked(target):
        # 目标是整仓 discover：只有同范围的 discover 步骤才算执行。
        return _discover_marked(step) and step[1] == target[1] and step[2] == target[2]
    if _discover_marked(step):
        return _discover_covers(step, target, resolver)
    return step[2] == target[2] and set(target[1]) <= set(step[1])


def _task_map(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in tasks_of(block):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _depends(task: dict[str, Any]) -> list[str]:
    result: list[str] = []
    raw = task.get("depends_on")
    if is_list(raw):
        result.extend(item for item in raw if is_str(item))
    return result


def _accepted_refs(task: dict[str, Any]) -> list[str]:
    result: list[str] = []
    raw = task.get("prerequisite")
    if is_list(raw):
        for item in raw:
            if not is_str(item):
                continue
            match = _TASK_ACCEPTED.fullmatch(item.strip())
            if match:
                result.append(match.group(1))
    return result


def _depends_closure(task_id: str, tasks: dict[str, dict[str, Any]]) -> set[str]:
    """仅沿 ``depends_on`` 的传递闭包；``task_accepted`` 不参与，否则自证成立。"""
    result: set[str] = set()
    pending = list(_depends(tasks.get(task_id, {})))
    while pending:
        current = pending.pop()
        if current in result:
            continue
        result.add(current)
        task = tasks.get(current)
        if task is not None:
            pending.extend(_depends(task))
    return result


def _cycle_edge(task_id: str, task: dict[str, Any]) -> list[str]:
    return _depends(task) + _accepted_refs(task)


def _has_cycle(tasks: dict[str, dict[str, Any]], *, with_prerequisites: bool = True) -> bool:
    """``depends_on`` 与 ``task_accepted`` 合起来判环（05a 的隐藏环）。"""
    state: dict[str, int] = {}

    def visit(task_id: str) -> bool:
        current = state.get(task_id, 0)
        if current == 1:
            return True
        if current == 2:
            return False
        state[task_id] = 1
        task = tasks.get(task_id, {})
        neighbours = _depends(task)
        if with_prerequisites:
            neighbours = neighbours + _accepted_refs(task)
        for neighbour in neighbours:
            if neighbour == task_id:
                continue  # 自证由 E_PREREQUISITE_UNKNOWN 报，不重复算环
            if neighbour in tasks and visit(neighbour):
                return True
        state[task_id] = 2
        return False

    return any(visit(task_id) for task_id in tasks)


def _step_keys(task: dict[str, Any]) -> list[_CommandKey]:
    result: list[_CommandKey] = []
    for step in items(task.get("steps")):
        run = step.get("run") if is_dict(step.get("run")) else {}
        key = command_key(run.get("cmd"))
        if key:
            result.append(key)
    return result


def _ac_index(prd_block: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not is_dict(prd_block):
        return result
    for item in items(prd_block.get("acceptance")):
        ac_id = item.get("ac_id")
        if is_str(ac_id) and ac_id not in result:
            result[ac_id] = item
    return result


def _ac_commands(ac: dict[str, Any]) -> list[tuple[str | None, str]]:
    """一条 AC 要逐个被步骤执行的命令：``(case_id, cmd)``；command 型的 ``case_id`` 是 ``None``。

    ``cases`` 型（REQ-115）返回**每条 case 各一条**，出图侧只做静态覆盖判定，
    不执行任何 case；``setup`` 的可解析性归 ``prd_consistency.unreachable_acs``。
    """
    verify = ac.get("verify") if is_dict(ac.get("verify")) else {}
    kind = verify.get("kind")
    if kind == "command":
        cmd = verify.get("cmd")
        return [(None, cmd)] if is_str(cmd) and cmd.strip() else []
    if kind != "cases":
        return []
    result: list[tuple[str | None, str]] = []
    for case in items(verify.get("cases")):
        if not is_dict(case):
            continue
        cmd, case_id = case.get("cmd"), case.get("id")
        if is_str(cmd) and cmd.strip():
            result.append((case_id if is_str(case_id) else None, cmd))
    return result


def _target_within(step_name: str, target_name: str) -> bool:
    """``unittest`` 目标 ``step_name`` 是否包含 ``target_name``（模块/类跑其下用例）。

    ``unittest tests.test_x.Case`` 会把 ``Case.test_c1`` 全部跑掉；反过来
    ``unittest tests.test_x.Case.test_c1`` 不会跑 ``test_c2``——只认“父包含子”。
    """
    return target_name == step_name or target_name.startswith(step_name + ".")


def _case_covers(
    step: _CommandKey,
    target: _CommandKey,
    resolver: TargetResolver | None = None,
) -> bool:
    """步骤是否执行了 case 的命令：先按既有精确口径，再认 unittest 的父目标包含。

    ``unittest`` 的模块/类目标会执行其下全部用例，所以 ``...CasesContract`` 覆盖
    ``...CasesContract.test_c1`` 是**真实执行**，不是字符串像；反方向（只跑子用例却
    声称覆盖父目标）不认。选项（``-k``/``-f``/``-s`` 等）仍必须逐项相同：
    带收窄选项的步骤只跑了子集，不能算覆盖。
    """
    if _covers(step, target, resolver):
        return True
    if step[0] != "unittest" or target[0] != "unittest":
        return False
    if _discover_marked(step) or _discover_marked(target) or step[2] != target[2]:
        return False
    if any(value == _MISSING_VALUE for _option, value in step[2]) or any(
        value == _MISSING_VALUE for _option, value in target[2]
    ):
        return False
    if len(target[1]) != 1:
        return False
    return any(_target_within(name, target[1][0]) for name in step[1])


def check_cases_static(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    resolve_target: TargetResolver | None = None,
) -> None:
    """REQ-116 的**出图静态面**：cases 验收的每条 case 必须被某条步骤执行入口覆盖。

    只判声明与静态关系，**绝不执行 case**（执行归 ``codist.closure``）；命令的可解析性
    归 ``prd_consistency.unreachable_acs``。覆盖按整张图的步骤并集判：一条 case 只要有
    某条步骤真的会跑到它就够（``closure`` 收到的就是这条命令）；缺哪条就点名哪个
    ``case_id``，并把认领它的任务写进 path，避免“多数覆盖”被当成整条已执行。
    """
    ac_index = _ac_index(prd_block)
    all_steps = [key for task in tasks_of(block) for key in _step_keys(task)]
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        for offset, ac_id in enumerate(_traced(task, "ac_refs")):
            ac = ac_index.get(ac_id)
            if ac is None:
                continue  # E_TRACE_UNKNOWN 已报，避免重复
            verify = ac.get("verify") if is_dict(ac.get("verify")) else {}
            if verify.get("kind") != "cases":
                continue  # command 型由“本任务步骤”判定，不在这里重复报
            for case_id, cmd in _ac_commands(ac):
                target = command_key(cmd)
                if any(_case_covers(key, target, resolve_target) for key in all_steps):
                    continue
                where = f"case {case_id} 的验收命令 {cmd}" if case_id else f"验收命令 {cmd}"
                add(
                    findings,
                    "E_AC_NOT_EXECUTED",
                    f"/tasks/{position}/traces/ac_refs/{offset}",
                    f"任务 {task_id} 认领了 {ac_id}，但没有任何步骤执行它的{where}",
                )


def _traced(task: dict[str, Any], key: str) -> list[str]:
    traces = task.get("traces") if is_dict(task.get("traces")) else {}
    value = traces.get(key)
    return [item for item in value if is_str(item)] if is_list(value) else []


def _deliverable_refs(deliverable: dict[str, Any]) -> list[str]:
    value = deliverable.get("req_refs")
    return [item for item in value if is_str(item) and item.strip()] if is_list(value) else []


def _infrastructure(deliverable: dict[str, Any]) -> bool:
    infrastructure = deliverable.get("infrastructure")
    return (is_dict(infrastructure)
            and nonempty(infrastructure.get("owner"))
            and nonempty(infrastructure.get("reason")))


def _requirement_ids(prd_block: Any) -> set[str]:
    if not is_dict(prd_block):
        return set()
    return {
        item.get("req_id")
        for item in items(prd_block.get("requirements"))
        if is_str(item.get("req_id"))
    }


def check_deliverable_trace(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    resolve_target: TargetResolver | None = None,
) -> None:
    """REQ-62：交付物回指与 command 型 AC 的步骤覆盖。

    ``resolve_target`` 由读取层提供（``drawing.test_target_resolver``）：来源文件与
    目录事实，供 discover 覆盖判定；不传时 discover 覆盖一律不认（表驱动调用不许拿
    “可能的路径”当证据）。
    """
    ac_index = _ac_index(prd_block)
    requirements = _requirement_ids(prd_block)
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        deliverables = items(task.get("deliverables"))
        traced: set[str] = set()
        for offset, deliverable in enumerate(deliverables):
            refs = _deliverable_refs(deliverable)
            if refs:
                traced.update(refs)
                for ref_offset, req in enumerate(refs):
                    if requirements and req not in requirements:
                        add(
                            findings,
                            "E_TRACE_UNKNOWN",
                            f"/tasks/{position}/deliverables/{offset}/req_refs/{ref_offset}",
                            f"交付物回指的 {req} 在 PRD 里不存在",
                        )
            elif _infrastructure(deliverable):
                continue
            else:
                add(
                    findings,
                    "E_DELIVERABLE_NO_REQ",
                    f"/tasks/{position}/deliverables/{offset}",
                    f"任务 {task_id} 的交付物既没有 req_refs，也没有 infrastructure{{owner,reason}}",
                )
        for offset, req in enumerate(_traced(task, "req_refs")):
            if req not in traced:
                add(
                    findings,
                    "E_DELIVERABLE_NO_REQ",
                    f"/tasks/{position}/traces/req_refs/{offset}",
                    f"任务 {task_id} 认领了 {req}，但没有任何交付物回指它",
                )
        keys = _step_keys(task)
        for offset, ac_id in enumerate(_traced(task, "ac_refs")):
            ac = ac_index.get(ac_id)
            if ac is None:
                continue  # E_TRACE_UNKNOWN 已报，避免重复
            for case_id, cmd in _ac_commands(ac):
                if case_id is not None:
                    # cases 型：整条 AC 的逐 case 覆盖归 ``check_cases_static``（整图步骤
                    # 并集判），这里只判 command 型的“本任务步骤执行了它”。
                    continue
                target = command_key(cmd)
                if any(_covers(key, target, resolve_target) for key in keys):
                    continue
                add(
                    findings,
                    "E_AC_NOT_EXECUTED",
                    f"/tasks/{position}/traces/ac_refs/{offset}",
                    f"任务 {task_id} 认领了 {ac_id}，但没有任何步骤执行它的验收命令 {cmd}",
                )
    # REQ-116 最后一句：认领 cases 验收时，每个 case 必须被某条步骤覆盖。
    check_cases_static(block, prd_block, findings, resolve_target=resolve_target)


def _authority_owners(tasks: dict[str, dict[str, Any]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for task_id, task in tasks.items():
        declarations = task.get("declarations") if is_dict(task.get("declarations")) else {}
        symbols = declarations.get("authority_of")
        if not is_list(symbols):
            continue
        for symbol in symbols:
            if is_str(symbol) and symbol not in result:
                result[symbol] = task_id
    return result


def _module_name_of(prefix: Any) -> str | None:
    """``path_prefix`` → 可被 ``python -m`` 点名的模块名；空/非法前缀返回 ``None``。

    ``src/codist/demo`` → ``codist.demo``，``src/codist/plan.py`` → ``codist.plan``。
    """
    if not is_str(prefix) or not prefix.strip():
        return None
    parts = [part for part in prefix.strip("/").split("/") if part]
    if parts and parts[0] == "src":
        parts = parts[1:]
    if parts and parts[-1].endswith(".py"):
        parts[-1] = parts[-1][: -len(".py")]
    parts = [part for part in parts if part]
    return ".".join(parts) if parts else None


def _module_names(block: dict[str, Any]) -> set[str]:
    """已声明模块 → 可被 ``python -m`` 点名的模块名。

    ``path_prefix`` 既可以是包目录（``src/codist/demo`` → ``codist.demo``），也可以
    是单文件（``src/codist/plan.py`` → ``codist.plan``）。早先的实现只处理目录，
    文件前缀会拼成 ``codist.plan.py``，于是“已声明模块”的命令永远解析不到——与
    §8.16 “已声明模块 path_prefix 下的模块”这条判据不符，是判定实现的缺陷，不是
    口径收紧/放宽（``tests/test_drawing_selfproof.py::ModuleResolutionTest`` 锁住）。
    """
    result: set[str] = set()
    for module in items(arch_of(block).get("modules")):
        name = _module_name_of(module.get("path_prefix"))
        if name is not None:
            result.add(name)
    return result


def _resolves(
    key: _CommandKey,
    entrypoints: set[_CommandKey],
    modules: set[str],
) -> bool:
    if not key:
        return True  # 空命令由 E_STEP_NO_RUN 报
    if key[0] in RUNNER_WHITELIST:
        return True
    if key in entrypoints:
        return True
    return any(key[0] == name or key[0].startswith(name + ".") for name in modules)


#: REQ-113 的入口生产者码。入口是图纸产物的一种（``drawing_artifact`` 里每个入口
#: 隐式生产 ``{kind:"entrypoint"}``），所以“入口没人生产”沿用既有的
#: ``E_ARTIFACT_UNPRODUCED``——码表闭集里没有第二个更贴切的码，也不在本图写权内新增。
PRODUCER_CODE = "E_ARTIFACT_UNPRODUCED"


def _declarations_of(task: dict[str, Any]) -> dict[str, Any]:
    declarations = task.get("declarations")
    return declarations if is_dict(declarations) else {}


def _symbol_module(symbol: Any) -> str | None:
    """authority 符号 ``模块id#符号`` 的左半；没有 ``#`` 或为空返回 ``None``。"""
    if not is_str(symbol) or "#" not in symbol:
        return None
    module = symbol.split("#", 1)[0].strip()
    return module or None


def _declaration_paths(task: dict[str, Any], name: str) -> list[str]:
    """``declarations.<name>`` 里的路径条目（``{path,...}`` 或裸字符串）。"""
    result: list[str] = []
    raw = _declarations_of(task).get(name)
    for item in raw if is_list(raw) else []:
        value = item.get("path") if is_dict(item) else item
        if is_str(value) and value.strip():
            text = value.strip().replace("\\", "/").strip("/")
            if text:
                result.append(text)
    return result


def _declared_module_index(block: dict[str, Any]) -> dict[str, str]:
    """``architecture.modules[].id`` → ``path_prefix`` 映射出的点号模块名。"""
    index: dict[str, str] = {}
    for module in items(arch_of(block).get("modules")):
        module_id = module.get("id")
        name = _module_name_of(module.get("path_prefix"))
        if is_str(module_id) and name is not None:
            index.setdefault(module_id, name)
    return index


def _wiring_symbols(entry_id: str, wiring: Iterable[dict[str, Any]]) -> list[str]:
    """本入口 ``wiring`` 的落点符号（``from: entrypoint:<id>`` 的 ``to``）。"""
    return [
        edge.get("to") for edge in wiring
        if is_dict(edge) and edge.get("from") == f"entrypoint:{entry_id}"
    ]


def _produced_modules(block: dict[str, Any]) -> set[str]:
    """被某个任务的 ``declarations.created`` / ``authority_of`` 覆盖的模块名。

    两种声明各按自己的形状取值：``authority_of`` 是 ``模块id#符号``，经
    ``path_prefix`` 映射成点号模块名；``created`` 是路径，只有 ``src/`` 下的条目
    才映射成模块（``tests/fixtures/...`` 这类目录不是模块，不参与判定）。
    由「有任务覆盖」给出，不看入口自身——这正是 B2 要堵的自证口。
    """
    index = _declared_module_index(block)
    covered: set[str] = set()
    for task in tasks_of(block):
        declarations = _declarations_of(task)
        symbols = declarations.get("authority_of")
        for symbol in symbols if is_list(symbols) else []:
            module = _symbol_module(symbol)
            if module is not None:
                covered.add(index.get(module, module))
        for path in _declaration_paths(task, "created"):
            if path != "src" and not path.startswith("src/"):
                continue
            name = _module_name_of(path)
            if name is not None:
                covered.add(name)
    return covered


def _entry_module_candidates(
    entry: dict[str, Any],
    entry_id: str,
    wiring: Iterable[dict[str, Any]],
    index: dict[str, str],
) -> list[str]:
    """入口可归属的模块候选：``-m`` 点名的模块优先，其后是 wiring 落点的已声明模块。

    CLI 常常是薄壳（``codist.ledger`` 包着 ``ledger_core`` 的实现）：invoke 的模块
    未必就是生产能力的模块，所以 wiring 落点的模块 id 也作为承载模块候选——但它
    同样必须出现在 ``architecture.modules`` 里，未声明一样拒。
    """
    result: list[str] = []
    module = _cli_module_of(entry)
    if module is not None:
        result.append(module)
    for symbol in _wiring_symbols(entry_id, wiring):
        module_id = _symbol_module(symbol)
        if module_id is not None and module_id in index:
            name = index[module_id]
            if name not in result:
                result.append(name)
    return result


def check_entry_producers(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    as_if_version: int | None = None,
) -> None:
    """REQ-113：入口必须有生产者（``@6`` 起；新规则不回溯旧图）。

    两个方向都判，缺任一半即拒：
    1. **本图声明**：入口的模块在 ``architecture.modules`` 里（``path_prefix`` 映射到
       它或其子模块）；
    2. **任务覆盖**：某个任务的 ``declarations.created`` / ``authority_of`` 真的覆盖
       了该模块。

    引用形式（``ref``）不判：它没有自己的 ``invoke``，生产者从被引用图的已注册入口
    读；要求消费图重新认领模块会把合法的纯消费引用判红（RV-16 的边界）。
    """
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is None or version < 6:
        return
    architecture = arch_of(block)
    wiring = items(architecture.get("wiring"))
    index = _declared_module_index(block)
    declared_names = set(index.values())
    produced = _produced_modules(block)
    for position, entry in enumerate(items(architecture.get("entrypoints"))):
        if not is_dict(entry) or _is_reference(entry):
            continue
        entry_id = entry.get("id") if is_str(entry.get("id")) else f"#{position}"
        candidates = _entry_module_candidates(entry, entry_id, wiring, index)
        if not candidates:
            continue  # 不是 ``{python} -m <module>`` 形态，不归这条判据
        declared = next(
            (name for name in candidates if _module_declared(name, declared_names)), None
        )
        path = f"/architecture/entrypoints/{position}/invoke"
        if declared is None:
            add(
                findings,
                PRODUCER_CODE,
                path,
                f"入口 {entry_id} 的 invoke 模块 {candidates[0]} 没有被本图 "
                "architecture.modules 声明（也没有已声明的承载模块）：入口必须有生产者，"
                "把该模块（或它所在的承载模块）声明进本图",
            )
            continue
        if not _module_declared(declared, produced):
            add(
                findings,
                PRODUCER_CODE,
                path,
                f"入口 {entry_id} 的模块 {declared} 在本图声明了，但没有任何任务的 "
                "declarations.created / authority_of 覆盖它：本图声明不等于有人交付",
            )


def _walked(
    creator: str,
    invoke: _CommandKey,
    tasks: dict[str, dict[str, Any]],
) -> bool:
    """创建者本人或其下游任务，是否有步骤执行该入口的 invoke。"""
    for task_id, task in tasks.items():
        if task_id != creator and creator not in _depends_closure(task_id, tasks):
            continue
        if any(_covers(key, invoke) for key in _step_keys(task)):
            return True
    return False


def _is_reference(entry: Any) -> bool:
    """入口是否是 ``@4`` 的引用形式（``ref`` 是对象）。"""
    return is_dict(entry) and is_dict(entry.get("ref"))


def _ref_target(entry: dict[str, Any]) -> tuple[str, int, str] | None:
    """引用形式指向的 ``(drawing_id, revision, entrypoint)``；形状不全返回 ``None``。"""
    ref = entry.get("ref") if is_dict(entry) else None
    if not is_dict(ref):
        return None
    drawing_id, revision, entrypoint = (
        ref.get("drawing_id"), ref.get("revision"), ref.get("entrypoint"),
    )
    if not is_str(drawing_id) or not is_int(revision) or not is_str(entrypoint):
        return None
    return drawing_id, revision, entrypoint


def _referenced_tasks(data: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in items(data.get("tasks")):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _registry_index(
    entries: Iterable[dict] | None,
) -> dict[str, dict[Any, Any]] | None:
    """registry 的两级索引：图 → 已登记 revision，``(图, revision) → drawing_hash``。

    ``entries is None`` 表示“跳过已注册核对”（表驱动测试用），返回 ``None``。
    """
    if entries is None:
        return None
    revisions: dict[str, set[int]] = {}
    hashes: dict[tuple[str, int], Any] = {}
    for entry in entries:
        if not is_dict(entry):
            continue
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not is_str(drawing_id) or not is_int(revision):
            continue
        revisions.setdefault(drawing_id, set()).add(revision)
        hashes[(drawing_id, revision)] = entry.get("drawing_hash")
    return {"revisions": revisions, "hashes": hashes}


def _resolution_tasks(value: Any) -> list[str] | None:
    """引用形式的 ``resolution_by``：非空、去重、全是本图 task_id 的字符串数组。

    形状（缺 / 空 / 不是数组 / 含非字符串或空串）由 ``E_ENTRY_REF_CONFLICT`` 报，
    所以这里只做“是不是合规数组”的判断；存在性/去重/覆盖由 RESOLUTION 判。
    """
    if not is_list(value) or not value:
        return None
    if any(not nonempty(item) for item in value):
        return None
    return [item.strip() for item in value]


def _wiring_owners(
    entry_id: str,
    owners: Mapping[str, str],
    wiring: Iterable[dict[str, Any]],
) -> set[str]:
    """本入口的 ``wiring.to`` 端点里能解析到属主的任务集合。"""
    targets = [
        edge.get("to") for edge in wiring
        if edge.get("from") == f"entrypoint:{entry_id}"
    ]
    return {owners[target] for target in targets if is_str(target) and target in owners}


def _target_owner_sequence(
    entry_id: str,
    owners: Mapping[str, str],
    wiring: Iterable[dict[str, Any]],
) -> list[str]:
    """本入口的 wiring 声明序里，``to`` 属主的首次触达序列（去重保序）。"""
    sequence: list[str] = []
    for edge in wiring:
        if edge.get("from") != f"entrypoint:{entry_id}":
            continue
        target = edge.get("to")
        owner = owners.get(target) if is_str(target) else None
        if owner is None or owner in sequence:
            continue
        sequence.append(owner)
    return sequence


def _resolution_issue(
    entry: dict[str, Any],
    tasks: Mapping[str, dict[str, Any]],
    owners: Mapping[str, str],
    wiring: Iterable[dict[str, Any]],
    *,
    version: int | None = None,
) -> tuple[str, str] | None:
    """``resolution_by`` 的合规判定；合规返回 ``None``，否则给 ``(码, 说明)``。

    纯粹只看本图数据（tasks / authority 属主 / wiring），不读盘：
    - 形状（缺 / 空 / 非数组 / 非字符串）归 ``E_ENTRY_REF_CONFLICT``；
    - 重复、未知 task_id、wiring.to 属主没覆盖、凑数任务归
      ``E_ENTRY_REF_RESOLUTION``；
    - ``@5`` 还要求**顺序**：数组必须与 ``wiring`` 声明序里的首次触达属主逐项
      相等，否则 ``E_RESOLUTION_ORDER``（codex round9 P1-3；``@4`` 语义不变）。
    """
    resolution = _resolution_tasks(entry.get("resolution_by"))
    if resolution is None:
        return (
            "E_ENTRY_REF_CONFLICT",
            "引用入口必须写非空的 resolution_by 字符串数组（本图认领解析的任务）",
        )
    entry_id = entry.get("id") if is_str(entry.get("id")) else ""
    resolved = set(resolution)
    if len(resolved) != len(resolution):
        return ("E_ENTRY_REF_RESOLUTION", f"入口 {entry_id} 的 resolution_by 有重复项；每个任务只写一次")
    missing = sorted(resolved - set(tasks))
    if missing:
        return (
            "E_ENTRY_REF_RESOLUTION",
            f"入口 {entry_id} 的 resolution_by 里有本图不存在的 task_id："
            f"{' / '.join(missing)}；改成真实任务",
        )
    target_owners = _wiring_owners(entry_id, owners, wiring)
    uncovered = sorted(target_owners - resolved)
    if uncovered:
        return (
            "E_ENTRY_REF_RESOLUTION",
            f"入口 {entry_id} 的 wiring.to 属主 {' / '.join(uncovered)} 不在 "
            "resolution_by 里；把该属主任务加进去",
        )
    padding = sorted(resolved - target_owners)
    if padding:
        return (
            "E_ENTRY_REF_RESOLUTION",
            f"入口 {entry_id} 的 resolution_by 里 {' / '.join(padding)} 没有认领本入口"
            "任何一条 wiring.to；删掉凑数的任务",
        )
    if version is not None and version >= 5:
        expected = _target_owner_sequence(entry_id, owners, wiring)
        if resolution != expected:
            return (
                "E_RESOLUTION_ORDER",
                f"入口 {entry_id} 的 resolution_by 顺序与 wiring 声明序不一致："
                f"声明 {' → '.join(resolution)}，期望 {' → '.join(expected) or '（空）'}",
            )
    return None


def _resolution_ok(
    entry: dict[str, Any],
    tasks: Mapping[str, dict[str, Any]],
    owners: Mapping[str, str],
    wiring: Iterable[dict[str, Any]],
    *,
    version: int | None = None,
) -> bool:
    """``resolution_by`` 合法且恰好覆盖本入口 wiring.to 属主（不多不少；``@5`` 含顺序）。"""
    return _resolution_issue(entry, tasks, owners, wiring, version=version) is None


@dataclass(frozen=True, slots=True)
class ReferenceResolution:
    """一条引用链的解析结果：成功给最终创建形式入口 + 所在 view + 链。

    ``error`` 为空表示解析成功；失败时是应报的目标码名（``chain`` 保留已经走过的
    跳，``at`` 是失败发生在哪张图的哪一版）。
    """

    entry: dict[str, Any] | None = None
    view: dict[str, Any] | None = None
    chain: tuple[tuple[str, int, str], ...] = ()
    error: str = ""
    at: tuple[str, int] | None = None
    detail: str = ""

    @property
    def ok(self) -> bool:
        return not self.error and self.entry is not None


#: 引用链最多解析几跳；超过按环/不可解析处理（防失控）。
MAX_REFERENCE_CHAIN = 16


def _resolve_reference_report(
    entry: Any,
    referenced: Mapping[str, dict] | None,
    origin_drawing_id: Any,
    registry: dict[str, dict[Any, Any]] | None = None,
) -> ReferenceResolution:
    """把一条引用链解析到**最终创建形式**入口（带失败分类的报告）。

    每一跳都做 ``(drawing_id, revision, drawing_hash)`` 登记核验（直接目标也核）：
    REGISTRY 没有该图 → ``E_ENTRY_REF_UNKNOWN_DRAWING``；该 revision 未登记、view
    的 ``drawing_hash`` 与登记值不符、或 view 缺失 → ``E_ENTRY_REF_UNKNOWN_REVISION``。
    被引用入口若也是 ``ref`` 就继续走；跳回本图、同一
    ``(drawing_id, revision, entrypoint)`` 重复、链长超过 ``MAX_REFERENCE_CHAIN``
    都算环。``registry is None`` 表示表驱动测试没有登记表，跳过登记核验。
    """
    chain: list[tuple[str, int, str]] = []
    seen: set[tuple[str, int, str]] = set()
    current: dict[str, Any] | None = entry if is_dict(entry) else None
    view: dict[str, Any] | None = None
    while True:
        if current is None:
            return ReferenceResolution(chain=tuple(chain), error="E_ENTRY_REF_UNKNOWN_ENTRY")
        if not _is_reference(current):
            return ReferenceResolution(entry=current, view=view, chain=tuple(chain))
        target = _ref_target(current)
        if target is None:
            return ReferenceResolution(
                chain=tuple(chain),
                error="E_ENTRY_REF_UNKNOWN_ENTRY",
                detail="引用链上有一个入口的 ref 形状不完整",
            )
        drawing_id, revision, entrypoint_id = target
        if drawing_id == origin_drawing_id:
            return ReferenceResolution(
                chain=tuple(chain), error="E_ENTRY_REF_CYCLE", at=(drawing_id, revision),
                detail="引用链回到本图",
            )
        hop = (drawing_id, revision, entrypoint_id)
        if hop in seen or len(chain) >= MAX_REFERENCE_CHAIN:
            return ReferenceResolution(
                chain=tuple(chain), error="E_ENTRY_REF_CYCLE", at=(drawing_id, revision),
                detail="引用链重复同一跳或长度超过上限",
            )
        seen.add(hop)
        chain.append(hop)
        if registry is not None:
            revisions = registry["revisions"]
            if drawing_id not in revisions:
                return ReferenceResolution(
                    chain=tuple(chain), error="E_ENTRY_REF_UNKNOWN_DRAWING",
                    at=(drawing_id, revision),
                )
            if revision not in revisions[drawing_id]:
                return ReferenceResolution(
                    chain=tuple(chain), error="E_ENTRY_REF_UNKNOWN_REVISION",
                    at=(drawing_id, revision),
                )
        view = (referenced or {}).get(f"{drawing_id}@{revision}")
        if not is_dict(view):
            return ReferenceResolution(
                chain=tuple(chain), error="E_ENTRY_REF_UNKNOWN_REVISION", at=(drawing_id, revision),
            )
        if registry is not None:
            registered = registry["hashes"].get((drawing_id, revision))
            if registered is not None and view.get("drawing_hash") != registered:
                return ReferenceResolution(
                    chain=tuple(chain), error="E_ENTRY_REF_UNKNOWN_REVISION",
                    at=(drawing_id, revision),
                )
        nxt = next(
            (
                candidate for candidate in items(view.get("entrypoints"))
                if candidate.get("id") == entrypoint_id
            ),
            None,
        )
        if not is_dict(nxt):
            return ReferenceResolution(
                entry=None, view=view, chain=tuple(chain),
                error="E_ENTRY_REF_UNKNOWN_ENTRY", at=(drawing_id, revision),
            )
        current = nxt


def _resolve_reference(
    entry: Any,
    referenced: Mapping[str, dict] | None,
    origin_drawing_id: Any,
    registry: dict[str, dict[Any, Any]] | None = None,
) -> tuple[dict[str, Any], dict | None, tuple[tuple[str, int, str], ...]] | None:
    """把一条引用链解析到最终创建形式：``(final_entry, final_view, chain)``。

    解析失败（view/入口缺失、未登记、hash 不符、环、超长）返回 ``None``；需要知道
    失败码的调用方用 :func:`_resolve_reference_report`（同一次遍历，不重复走链）。
    """
    resolution = _resolve_reference_report(
        entry, referenced, origin_drawing_id, registry
    )
    if not resolution.ok:
        return None
    return resolution.entry, resolution.view, resolution.chain


def _view_error(resolution: ReferenceResolution) -> tuple[str, str]:
    """把解析失败翻成一条目标码 + 说明。"""
    at = resolution.at
    hop = f"{at[0]} rev{at[1]}" if at is not None else "引用链"
    if resolution.error == "E_ENTRY_REF_CYCLE":
        return (
            "E_ENTRY_REF_CYCLE",
            f"引用链在 {hop} 处成环：{resolution.detail}；缩短引用链，别让图之间互相引用",
        )
    if resolution.error == "E_ENTRY_REF_UNKNOWN_ENTRY":
        detail = f"（{resolution.detail}）" if resolution.detail else ""
        return (
            "E_ENTRY_REF_UNKNOWN_ENTRY",
            f"引用链上 {hop} 没有该入口或入口引用形状不全{detail}；"
            "把 ref.entrypoint（或链上原引用）改成真实存在的入口 id",
        )
    if resolution.error == "E_ENTRY_REF_UNKNOWN_DRAWING":
        return (
            "E_ENTRY_REF_UNKNOWN_DRAWING",
            f"REGISTRY 里没有 {at[0] if at else '被引用图'}；先把被引用图注册进 "
            "drawings/REGISTRY.json",
        )
    return (
        "E_ENTRY_REF_UNKNOWN_REVISION",
        f"读不到 {hop} 的可信内容（未登记 / 产物 hash 与账本或 REGISTRY 不符 / 正文未注册）；"
        "把 ref.revision（或链上原引用）改成该图已登记且产物可读的 revision",
    )


def _milestone_order_problem(
    block: dict[str, Any],
    direct: Any,
    final_view: Any,
    ancestors: Mapping[str, set[str]] | None,
) -> str | None:
    """用前置闭包逐对证明 ``ref.reason`` 所引用的入口属于更早或同里程碑。"""
    if ancestors is None:
        return "已确认里程碑划分的 after 关系无效（有未声明的前置或依赖环），无法证明入口属于更早/同里程碑"
    if not ancestors:
        return "读不到可核对的已确认里程碑划分（docs/plan.milestones.json），无法证明被引用入口属于更早/同里程碑"
    own = block.get("milestone")
    if not is_str(own) or own not in ancestors:
        return f"本图的 milestone {own!r} 不在已确认划分里，无法判断被引用入口是否更早"
    for label, view in (("被引用图", direct), ("引用链最终入口", final_view)):
        target = view.get("milestone") if is_dict(view) else None
        if not is_str(target):
            return f"{label}的可信产物没有带 milestone，无法证明它属于更早/同里程碑"
        if target not in ancestors:
            return f"{label}的 milestone {target} 不在已确认划分里"
        if own in ancestors[target]:
            return f"{label}属于更晚的里程碑 {target}（本图是 {own}）；只能引用更早或同里程碑的入口"
        if target != own and target not in ancestors[own]:
            return f"{label}的里程碑 {target} 与本图的 {own} 并行，无法证明它属于更早/同里程碑"
    return None


def check_references(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    referenced: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    milestone_after: Mapping[str, Sequence[str]] | None = None,
    as_if_version: int | None = None,
) -> None:
    """``@4`` 引用形式：被引用入口必须真实、一致，且依赖/归属成立。

    引用会沿链解析到**最终创建形式**（``_resolve_reference``）：每一跳都要求
    view/入口存在，回到本图、重复同一跳或超过链长上限都算环。每个入口只报**一条**
    目标码：按 SELF → UNKNOWN_DRAWING/REVISION（view 缺失时按 REGISTRY 分类）→
    UNKNOWN_ENTRY → CREATOR_UNKNOWN → NO_DEPENDENCY → CYCLE → CONFLICT →
    RESOLUTION 的顺序判，前一步失败就 ``continue`` 到下一个入口，不级联。
    ``E_E2E_MISMATCH`` 由 :func:`check_selfproof` 的签名比较统一报，这里不重复。
    ``as_if_version`` 只改版本门（``audit`` 体检老图用），不改块。
    """
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is None or version < 4:
        return
    drawing_id = block.get("drawing_id")
    tasks = _task_map(block)
    owners = _authority_owners(tasks)
    wiring = items(arch_of(block).get("wiring"))
    handover = items(block.get("handover"))
    registry = _registry_index(registry_entries)
    ancestors = milestone_ancestors(milestone_after) if milestone_after else {}
    for position, entry in enumerate(items(arch_of(block).get("entrypoints"))):
        if not _is_reference(entry):
            continue
        path = f"/architecture/entrypoints/{position}"
        target = _ref_target(entry)
        if target is None:
            continue  # 缺键 / 类型错由结构层报 E_FIELD_MISSING / E_TYPE_MISMATCH
        ref_drawing, revision, ref_entry_id = target
        entry_id = entry.get("id") if is_str(entry.get("id")) else f"#{position}"

        if ref_drawing == drawing_id:
            add(
                findings,
                "E_ENTRY_REF_SELF",
                f"{path}/ref/drawing_id",
                f"入口 {entry_id} 引用的是本图自己（{drawing_id}）；引用只能指向别的已注册图纸",
            )
            continue
        if registry is not None:
            revisions = registry["revisions"]
            if ref_drawing not in revisions:
                add(
                    findings,
                    "E_ENTRY_REF_UNKNOWN_DRAWING",
                    f"{path}/ref/drawing_id",
                    f"REGISTRY 里没有 {ref_drawing}；先把被引用图注册进 drawings/REGISTRY.json",
                )
                continue
            if revision not in revisions[ref_drawing]:
                add(
                    findings,
                    "E_ENTRY_REF_UNKNOWN_REVISION",
                    f"{path}/ref/revision",
                    f"{ref_drawing} rev{revision} 未登记；把 ref.revision 改成该图已登记且产物可读的 revision",
                )
                continue
        direct = (referenced or {}).get(f"{ref_drawing}@{revision}")
        registered_hash = (
            registry["hashes"].get((ref_drawing, revision)) if registry is not None else None
        )
        if (
            registry is not None
            and is_dict(direct)
            and registered_hash is not None
            and direct.get("drawing_hash") != registered_hash
        ):
            add(
                findings,
                "E_ENTRY_REF_UNKNOWN_REVISION",
                f"{path}/ref/revision",
                f"{ref_drawing} rev{revision} 的可读产物 drawing_hash 与登记值不符；"
                "重跑被引用图的 check 生成产物，或引用一个未被改写的 revision",
            )
            continue
        # 链式引用解析到最终创建形式：每一跳都做登记核验（图/版本/hash）与 view/入口存在性，
        # 回到本图或重复、超长即为环。
        resolution = _resolve_reference_report(entry, referenced, drawing_id, registry)
        if resolution.error and resolution.error != "E_ENTRY_REF_CYCLE":
            code, message = _view_error(resolution)
            add(findings, code, f"{path}/ref", message)
            continue
        final_entry, final_view = resolution.entry, resolution.view
        if final_entry is not None and is_dict(final_view):
            final_tasks = _referenced_tasks(final_view)
            final_label = (
                f"{final_view.get('drawing_id')} rev{final_view.get('revision')}"
                f"/{final_entry.get('id')}"
            )
            creator = final_entry.get("created_by")
            if not is_str(creator) or creator not in final_tasks:
                add(
                    findings,
                    "E_ENTRY_REF_CREATOR_UNKNOWN",
                    f"{path}/ref/entrypoint",
                    f"引用链最终入口 {final_label} 的 created_by {creator!r} 不是该图的任务；"
                    "先修被引用图的入口创建者",
                )
                continue
            legacy_resolution = final_entry.get("resolution_by")
            if (
                is_str(legacy_resolution)
                and legacy_resolution.strip()
                and legacy_resolution not in final_tasks
            ):
                add(
                    findings,
                    "E_ENTRY_REF_CREATOR_UNKNOWN",
                    f"{path}/ref/entrypoint",
                    f"引用链最终入口 {final_label} 的 resolution_by "
                    f"{legacy_resolution!r} 不是该图的任务；先在原图改正",
                )
                continue
            final_version = schema_version(final_view.get("schema"))
            declared_version = schema_version(block.get("schema"))
            if (
                final_version is None
                and declared_version is not None
                and declared_version >= 5
            ):
                # @5 的引用承诺“逐跳可核”；最终入口的契约版本/声明序 wiring 不可证时
                # 不能静默当成 legacy 放行（codex round10 P1-2）。只对**本图声明 @5**
                # 生效：`audit` 把 @4 老图按 @5 体检时，旧引用仍按 @4 口径。
                add(
                    findings,
                    "E_ENTRY_REF_RESOLUTION",
                    f"{path}/ref",
                    f"引用链最终入口 {final_label} 的契约版本不可证（可信 view 缺原图 "
                    "schema/声明序 wiring）；@5 引用不能按未知版本放行",
                )
                continue
            if final_version is not None and final_version >= 5:
                # 引用跳也要核整条链：最终入口若是 @5，它的 resolution_by 必须与
                # 那张图自己的可达链逐项相等（中间跳的链由各自注册时的校验保证）。
                issues = entry_authority.check_ordered(
                    final_entry.get("id") if is_str(final_entry.get("id")) else "",
                    creator,
                    legacy_resolution,
                    items(arch_of(final_view).get("wiring")),
                    _authority_owners(final_tasks),
                    final_tasks,
                    f"{path}/ref",
                )
                if issues:
                    add(
                        findings,
                        "E_ENTRY_REF_RESOLUTION",
                        f"{path}/ref",
                        f"引用链最终入口 {final_label} 的有序解析链不合规："
                        f"{issues[0]['message']}",
                    )
                    continue
        linked = any(
            item.get("to_drawing") == drawing_id
            for item in items(direct.get("handover") if is_dict(direct) else None)
        ) or any(item.get("to_drawing") == ref_drawing for item in handover)
        ref_value = entry.get("ref") if is_dict(entry.get("ref")) else {}
        reason = ref_value.get(ENTRY_REF_REASON)
        relaxed = version >= 5 and is_str(reason) and bool(reason.strip())
        if version >= 5 and ENTRY_REF_REASON in ref_value and not relaxed:
            add(
                findings,
                "E_ENTRY_REF_CONFLICT",
                f"{path}/ref/{ENTRY_REF_REASON}",
                f"入口 {entry_id} 的 ref.reason 必须是非空字符串：写清为什么引用更早/同里程碑的"
                "入口，或为什么本图只消费一个没有本地承载符号的外部 CLI",
            )
            continue
        if not linked and not relaxed:
            if version >= 5:
                message = (
                    f"本图与 {ref_drawing} 之间没有依赖边。@5 允许引用更早/同里程碑已注册图里的"
                    "入口，但必须在 ref.reason 写清引用理由（本图只消费该入口的既有命令）"
                )
            else:
                message = (
                    f"本图与 {ref_drawing} 之间没有依赖边；在本图 handover[] 写一条 "
                    f"to_drawing={ref_drawing}（或让被引用图 handover[] 指向本图）"
                )
            add(findings, "E_ENTRY_REF_NO_DEPENDENCY", f"{path}/ref", message)
            continue
        if not linked:
            # 没有依赖边、但有 ref.reason：只允许“更早或同里程碑”。顺序不可证就拒（codex round11 P1）。
            problem = _milestone_order_problem(block, direct, final_view, ancestors)
            if problem is not None:
                add(findings, "E_ENTRY_REF_NO_DEPENDENCY", f"{path}/ref", problem)
                continue
        if resolution.error == "E_ENTRY_REF_CYCLE":
            code, message = _view_error(resolution)
            add(findings, code, f"{path}/ref", message)
            continue
        if "created_by" in entry or "invoke" in entry:
            add(
                findings,
                "E_ENTRY_REF_CONFLICT",
                f"{path}/ref",
                f"入口 {entry_id} 同时写了 ref 与 created_by/invoke；引用形式的创建者与 "
                "invoke 从被引用图读取，删掉这两个字段",
            )
            continue
        if not is_dict(final_entry):
            continue  # 解析失败已上报，不级联
        if entry.get("kind") != final_entry.get("kind"):
            add(
                findings,
                "E_ENTRY_REF_CONFLICT",
                f"{path}/kind",
                f"入口 {entry_id} 的 kind={entry.get('kind')!r} 与被引用入口的 "
                f"kind={final_entry.get('kind')!r} 不一致；引用不能改入口类别",
            )
            continue
        has_wiring = any(
            is_dict(edge) and edge.get("from") == f"entrypoint:{entry_id}" for edge in wiring
        )
        if (
            version >= 5
            and not has_wiring
            and relaxed
            and entry.get("resolution_by") in (None, [])
        ):
            # 纯消费：本图没有承载该 CLI 的符号，wiring 无从接；ref.reason 已写清消费理由，
            # 因而不要求 resolution_by（解析归属只在有本地承载符号时才有意义）。
            # 注意：**填了** resolution_by 就仍按原口径判（类型/未知任务/重复/凑数），
            # “允许省略”不等于“填了免检”（codex round11 P2）。
            continue
        issue = _resolution_issue(entry, tasks, owners, wiring, version=version)
        if issue is not None:
            add(findings, issue[0], f"{path}/resolution_by", issue[1])
            continue


def _cli_module_of(entry: Any) -> str | None:
    """入口 ``invoke`` **显式声明**的 CLI 模块名（``{python} -m codist.x --flag`` → ``codist.x``）。

    只认 ``{python} -m <module>`` 这一种形式：``invoke`` 必须以 ``{python}`` 开头、第二
    token 是 ``-m``、第三 token 是非空模块名且不在 ``RUNNER_WHITELIST``。裸可执行命令
    （``rm -rf x``）的首 token 不是本仓 CLI 模块，不能进家族索引——否则两张互不相关
    的图会因为同名系统命令被误报（codex A6a-fix P1）。``[...]`` 可选段按声明式命令的
    口径先剥掉，与 ``command_key`` 一致。
    """
    if not is_dict(entry):
        return None
    invoke = entry.get("invoke")
    if not is_str(invoke):
        return None
    tokens = _OPTIONAL_SEGMENT.sub(" ", invoke).split()
    if len(tokens) < 3 or tokens[0] != "{python}" or tokens[1] != "-m":
        return None
    module = tokens[2]
    if not module or module in RUNNER_WHITELIST:
        return None
    return module


def _relabel_family_index(
    entries: Iterable[Mapping[str, Any]] | None,
) -> dict[str, list[tuple[_CommandKey, Mapping[str, Any]]]]:
    """已注册入口的 CLI 家族索引：**模块根** → ``(命令签名, 入口)``。

    家族判据是 ``{python} -m <module>`` 的 ``<module>`` **相同**（A6a，operator
    2026-11-04 选“扩”）：``codist.plan --check`` 与 ``codist.plan --stdout`` 同族，
    ``codist.plan`` 与 ``codist.plan_model`` 不同族。参数/子命令的差别不进家族键——
    正因如此，索引里同时保留签名，用来区分“逐字同签名”（老判据）与“同 CLI 不同
    子命令/参数”（本轮扩出来的判据），并让 finding 说清是哪一种。
    """
    index: dict[str, list[tuple[_CommandKey, Mapping[str, Any]]]] = {}
    for item in entries or ():
        if not is_dict(item) or not is_str(item.get("drawing_id")):
            continue
        # 家族键只从显式 ``{python} -m <module>`` 来：不拿 command_key 的首 token 猜，
        # 否则裸命令会进索引（codex A6a-fix P1）。
        module = _cli_module_of(item)
        if module is None:
            continue
        key = command_key(item.get("invoke"), declared=True)
        index.setdefault(module, []).append((key, item))
    return index


def _module_declared(module: str, declared: Iterable[str]) -> bool:
    """入口模块是否被本图声明（``path_prefix`` 映射出的模块，或它下面的子模块）。

    与 ``_resolves`` 对“已声明模块”的口径一致：声明 ``codist.demo`` 同时覆盖
    ``codist.demo.cli``。声明是否**真实**是写权问题，由 ``ownership`` 另判；这里只
    回答“本图有没有把该 CLI 模块写进 architecture.modules”。
    """
    return any(module == name or module.startswith(name + ".") for name in declared)


def _handed_modules(block: dict[str, Any], drawing_id: Any) -> set[str]:
    """本图 ``handover`` 已接收（``to_drawing=本图``）的模块 → 完整点号模块名。

    ``handover.module`` 是 ``architecture.modules[].id``，不是点号名；这里用与
    ``_module_names`` 相同的 ``path_prefix`` 映射换成完整模块名再比，避免
    ``codist.demo`` 的移交误豁免 ``other.demo``（codex A6a-fix P1：basename 相同
    不等于同一个模块）。映射不出来（模块未声明 / 没有合法 ``path_prefix``）的
    移交不豁免本码——失败方向是拒。
    """
    names: dict[str, str] = {}
    for module in items(arch_of(block).get("modules")):
        module_id = module.get("id")
        name = _module_name_of(module.get("path_prefix"))
        if is_str(module_id) and name is not None and module_id not in names:
            names[module_id] = name
    result: set[str] = set()
    for item in items(block.get("handover")):
        if not is_dict(item) or item.get("to_drawing") != drawing_id:
            continue
        module_id = item.get("module")
        if is_str(module_id) and module_id in names:
            result.add(names[module_id])
    return result


def _twin_order(pair: tuple[_CommandKey, Mapping[str, Any]]) -> tuple[str, int, str, str]:
    """孪生入口的确定性排序：图 → revision → 入口 id → invoke（R22：不靠登记顺序）。"""
    _key, item = pair
    revision = item.get("revision")
    return (
        str(item.get("drawing_id")),
        revision if is_int(revision) else -1,
        str(item.get("entrypoint")),
        str(item.get("invoke")),
    )


def check_entrypoint_relabels(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    registered_entrypoints: Iterable[Mapping[str, Any]] | None = None,
    as_if_version: int | None = None,
) -> None:
    """``@5``：消费既有命令不等于创建入口（``E_ENTRY_RELABELED``）。

    codex round10 P1-1 的判据：``created_by`` 表示**创建者**。A6a 把它从“逐字同签名”
    扩到“**同 CLI 家族**”（operator 2026-11-04 选“扩”）。四条同时成立才报：

    1. 入口是**创建形式**（不是 ``ref``）——引用形式的创建者从原图读，不该报；
    2. **另一张已注册图**里有**同家族**入口：``{python} -m <module>`` 的模块根相同
       （逐字同签名是家族的特例；同一 CLI 的不同子命令/旗标也算）；
    3. 本图**既没有声明/接收该 CLI 模块**（``architecture.modules[].path_prefix``
       映射到该模块或其子模块，或本图 ``handover{module,to_drawing=本图}`` 的模块
       经同一条 ``path_prefix`` 映射到**同一个完整模块名**），**也没有本图
       wiring**——两者任一成立都是本图的承载入口，不是“重贴标签”；
    4. 本条入口**不是**本图 ``created_by`` 的真实创建：沿用现有口径，由第 3 条证明
       （无声明、未接收、无承载；``created_by`` 本身是否真实任务由
       ``E_ENTRY_CREATOR_UNKNOWN`` 单独报，这里不重复判）。

    同一张图内的不同子命令**不算**家族命中：``load_registered_entrypoints`` 与这里的
    ``drawing_id`` 过滤都排除本图；跨图但模块不同的入口同样不算。

    ``registered_entrypoints`` 由读取层给（``drawing.load_registered_entrypoints``）；
    ``None`` 表示没有可核验的登记表（表驱动测试），规则**不猜**、不报。
    ``as_if_version`` 只改版本门（``audit`` 体检老图用），不改块。
    """
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is None or version < 5 or not registered_entrypoints:
        return
    drawing_id = block.get("drawing_id")
    architecture = arch_of(block)
    # 声明口径：path_prefix 既可以是目录也可以是单文件，映射规则与 E_STEP_CMD_UNRESOLVED
    # 共用 _module_names，避免两处对“已声明模块”给出不同答案。
    declared_modules = _module_names(block)
    handed_modules = _handed_modules(block, drawing_id)
    wiring = items(architecture.get("wiring"))
    index = _relabel_family_index(registered_entrypoints)
    for position, entry in enumerate(items(architecture.get("entrypoints"))):
        if not is_dict(entry):
            continue
        if _ref_target(entry) is not None:
            continue  # 1) 只判创建形式；形状不全的 ref 不能豁免本码（A6a-fix P2）
        module = _cli_module_of(entry)
        if module is None:
            continue
        if _module_declared(module, declared_modules):
            continue  # 3) 本图声明了该 CLI 模块
        base = module.rsplit(".", 1)[-1]
        if _module_declared(module, handed_modules):
            continue  # 3) 模块已移交给本图（完整模块名匹配，不按 basename）
        entry_id = entry.get("id") if is_str(entry.get("id")) else f"#{position}"
        if any(
            is_dict(edge) and edge.get("from") == f"entrypoint:{entry_id}" for edge in wiring
        ):
            continue  # 3) 有本图 wiring 的入口是承载入口，另有 E_ENTRY_* 判据
        twins = [
            pair for pair in index.get(module, ())
            if pair[1].get("drawing_id") != drawing_id
        ]
        if not twins:
            continue  # 2) 没有同家族入口
        twins.sort(key=_twin_order)
        key = command_key(entry.get("invoke"), declared=True)
        exact = [pair for pair in twins if pair[0] == key]
        twin_key, twin = (exact or twins)[0]
        variant = "逐字同签名" if twin_key == key else "同 CLI 家族、子命令/参数不同"
        add(
            findings,
            "E_ENTRY_RELABELED",
            f"/architecture/entrypoints/{position}",
            f"入口 {entry_id} 与已注册图 {twin.get('drawing_id')} rev"
            f"{twin.get('revision')}/{twin.get('entrypoint')} 同 CLI 家族 {module}"
            f"（{variant}；对方 invoke：{twin.get('invoke')}），而本图未声明/未接收模块 "
            f"{base}、这条入口也没有本图 wiring（本条不是 {entry.get('created_by')!r} "
            "的真实创建）：消费既有命令不等于创建入口。改成 "
            "ref{drawing_id,revision,entrypoint}（创建者从原图读），或把模块声明进本图 "
            "architecture.modules / 补一条本图 wiring，或把步骤改成能解析到本图入口的命令",
        )


def check_selfproof(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    prd_versions: Iterable[int] | None = None,
    referenced: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    as_if_version: int | None = None,
) -> None:
    """REQ-69：六条声明与事实一致性判定，逐条独立报。

    ``@4`` 的引用形式没有本图创建者：创建者/authority 那一套跳过，``e2e`` 改为与
    **引用链最终入口的 invoke** 比签名，``entry_keys`` 把最终 invoke 也算进来。
    ``@5`` 的创建形式按有序多跳链判（``entry_authority.check_ordered``）。
    引用本身是否成立由 :func:`check_references` 判，这里只看能解析到的引用；传了
    ``registry_entries`` 时链上登记核验也在解析里做，解析不了就整段跳过（不级联）。
    """
    tasks = _task_map(block)
    architecture = arch_of(block)
    wiring = items(architecture.get("wiring"))
    entrypoints = items(architecture.get("entrypoints"))
    owners = _authority_owners(tasks)
    drawing_id = block.get("drawing_id")
    registry = _registry_index(registry_entries)
    versions = set(prd_versions or ())
    schema_version_number = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )

    if _has_cycle(tasks) and not _has_cycle(tasks, with_prerequisites=False):
        add(
            findings,
            "E_DEPENDS_CYCLE",
            "/tasks",
            "depends_on 与 task_accepted 合起来成环（隐藏环会让闭包自证）；"
            "单独的 depends_on 环由图检查报",
        )

    prd = block.get("prd") if is_dict(block.get("prd")) else {}
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        closure = _depends_closure(task_id, tasks)
        prerequisites = task.get("prerequisite")
        if not is_list(prerequisites):
            continue
        for offset, item in enumerate(prerequisites):
            if not is_str(item):
                continue
            text = item.strip()
            accepted = _TASK_ACCEPTED.fullmatch(text)
            if accepted:
                target = accepted.group(1)
                if target == task_id or target not in closure:
                    add(
                        findings,
                        "E_PREREQUISITE_UNKNOWN",
                        f"/tasks/{position}/prerequisite/{offset}",
                        f"{task_id} 的 {text} 不在 depends_on 闭包里或指向自己；"
                        "prerequisite 不能自证先后",
                    )
                continue
            registered = _PRD_REGISTERED.fullmatch(text)
            if registered:
                prd_id, version = registered.group(1), int(registered.group(2))
                if prd_id != prd.get("id") or (
                    version != prd.get("rev") and version not in versions
                ):
                    add(
                        findings,
                        "E_PREREQUISITE_UNKNOWN",
                        f"/tasks/{position}/prerequisite/{offset}",
                        f"{text} 的版本不真实：本图钉住的是 {prd.get('id')} rev{prd.get('rev')}，"
                        "registry 里也没有该版本",
                    )

    entry_keys = {
        command_key(entry.get("invoke"), declared=True)
        for entry in entrypoints
        if command_key(entry.get("invoke"), declared=True)
    }
    # 引用形式没有自己的 invoke：步骤要能解析到链上最终入口的命令（DRW-0005 rev5）。
    for entry in entrypoints:
        resolved = _resolve_reference(entry, referenced, drawing_id, registry)
        if resolved is None:
            continue
        final_entry, _final_view, _chain = resolved
        key = command_key(final_entry.get("invoke"), declared=True)
        if key:
            entry_keys.add(key)
    modules = _module_names(block)
    for position, entry in enumerate(entrypoints):
        entry_id = entry.get("id") if is_str(entry.get("id")) else f"#{position}"
        e2e = entry.get("e2e") if is_dict(entry.get("e2e")) else {}
        if _is_reference(entry):
            # 引用入口：创建者/invoke 从链上最终创建形式读，不在本图重新解释。
            resolved = _resolve_reference(entry, referenced, drawing_id, registry)
            if resolved is None:
                continue  # 引用不可解析，由 E_ENTRY_REF_* 报，不级联
            final_entry, _final_view, _chain = resolved
            invoke = command_key(final_entry.get("invoke"), declared=True)
            judge_e2e_edge(
                findings,
                position=position,
                entry_id=entry_id,
                e2e=e2e,
                invoke=invoke,
                invoke_text=final_entry.get("invoke"),
                label="引用链最终入口的",
            )
            continue
        creator = entry.get("created_by")
        resolution = entry.get("resolution_by")
        ordered = schema_version_number is not None and schema_version_number >= 5
        if ordered:
            # @5：多跳用有序数组、单跳可保留字符串；整条链由 check_ordered 判。
            resolution_id = None
            has_resolution = (is_list(resolution) and bool(resolution)) or (
                is_str(resolution) and bool(resolution.strip())
            )
            if (
                is_str(resolution)
                and resolution.strip()
                and resolution.strip() not in tasks
            ):
                add(
                    findings,
                    "E_ENTRY_CREATOR_NOT_AUTHORITY",
                    f"/architecture/entrypoints/{position}/resolution_by",
                    f"入口 {entry_id} 的 resolution_by 必须是本图 task_id，不能是说明文字：{resolution}",
                )
                continue
        else:
            resolution_id = resolution if is_str(resolution) and resolution in tasks else None
            has_resolution = resolution_id is not None
            if is_str(resolution) and resolution.strip() and resolution_id is None:
                add(
                    findings,
                    "E_ENTRY_CREATOR_NOT_AUTHORITY",
                    f"/architecture/entrypoints/{position}/resolution_by",
                    f"入口 {entry_id} 的 resolution_by 必须是本图 task_id，不能是说明文字：{resolution}",
                )
        if not is_str(creator) or creator not in tasks:
            add(
                findings,
                "E_ENTRY_CREATOR_UNKNOWN",
                f"/architecture/entrypoints/{position}/created_by",
                f"入口 {entry_id} 的 created_by 不是本图任务：{creator}",
            )
            continue
        targets = [
            edge.get("to") for edge in wiring
            if edge.get("from") == f"entrypoint:{entry_id}"
        ]
        target_owners = {
            owners[target] for target in targets if is_str(target) and target in owners
        }
        if target_owners and creator not in target_owners and not has_resolution:
            add(
                findings,
                "E_ENTRY_CREATOR_NOT_AUTHORITY",
                f"/architecture/entrypoints/{position}/created_by",
                f"入口 {entry_id} 由 {creator} 创建，但 wiring.to 的 authority 属主是 "
                f"{' / '.join(sorted(target_owners))}；补 resolution_by 或改 created_by",
            )
        elif ordered:
            for item in entry_authority.check_ordered(
                entry_id,
                creator,
                resolution,
                wiring,
                owners,
                tasks,
                f"/architecture/entrypoints/{position}",
            ):
                add(findings, item["code"], item["path"], item["message"])
        else:
            for item in entry_authority.check(
                entry_id,
                creator,
                entry_authority.chain(entry_id, wiring),
                owners,
                f"/architecture/entrypoints/{position}",
                resolution_by=resolution_id,
            ):
                add(findings, item["code"], item["path"], item["message"])
        invoke = command_key(entry.get("invoke"), declared=True)
        judge_e2e_edge(
            findings,
            position=position,
            entry_id=entry_id,
            e2e=e2e,
            invoke=invoke,
            invoke_text=entry.get("invoke"),
            label="",
        )

    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        for offset, step in enumerate(items(task.get("steps"))):
            run = step.get("run") if is_dict(step.get("run")) else {}
            key = command_key(run.get("cmd"))
            if key and not _resolves(key, entry_keys, modules):
                add(
                    findings,
                    "E_STEP_CMD_UNRESOLVED",
                    f"/tasks/{position}/steps/{offset}/run/cmd",
                    f"步骤命令 {run.get('cmd')} 既不是某入口的 invoke，也不在已声明模块下，"
                    "也不是运行器白名单里的命令",
                )

    by_entry = {
        entry.get("id"): entry for entry in entrypoints if is_str(entry.get("id"))
    }
    for position, edge in enumerate(wiring):
        source = edge.get("from")
        if not is_str(source) or not source.startswith("entrypoint:"):
            continue
        entry = by_entry.get(source.split(":", 1)[1])
        if entry is None:
            continue  # E_WIRING_DANGLING 已报
        if _is_reference(entry):
            resolved = _resolve_reference(entry, referenced, drawing_id, registry)
            if resolved is None:
                continue  # 引用不可解析，由 E_ENTRY_REF_* 报
            final_entry, _final_view, _chain = resolved
            invoke = command_key(final_entry.get("invoke"), declared=True)
            if not invoke:
                continue
            if not _resolution_ok(entry, tasks, owners, wiring, version=schema_version_number):
                continue  # resolution_by 不合规由 E_ENTRY_REF_CONFLICT/RESOLUTION 单点报
            roots = _resolution_tasks(entry.get("resolution_by")) or []
            if not roots:
                continue
            if any(
                root in tasks and _walked(root, invoke, tasks) for root in roots
            ):
                continue
            add(
                findings,
                "E_WIRING_UNWALKED",
                f"/architecture/wiring/{position}/from",
                f"wiring {edge.get('id')} 从引用入口 {source} 出发，但 resolution_by "
                f"（{' / '.join(roots)}）及其下游没有任何步骤执行最终入口的 invoke",
            )
            continue
        creator = entry.get("created_by")
        invoke = command_key(entry.get("invoke"), declared=True)
        if not is_str(creator) or creator not in tasks or not invoke:
            continue  # 未知创建者已由 E_ENTRY_CREATOR_UNKNOWN 报
        if _walked(creator, invoke, tasks):
            continue
        add(
            findings,
            "E_WIRING_UNWALKED",
            f"/architecture/wiring/{position}/from",
            f"wiring {edge.get('id')} 从入口 {source} 出发，但创建者 {creator} 及其下游"
            "没有任何步骤执行该入口的 invoke",
        )
    # REQ-113：入口的 CLI 模块既要有本图声明，又要有任务真的覆盖它（缺任一半即拒）。
    check_entry_producers(block, findings, as_if_version=as_if_version)
