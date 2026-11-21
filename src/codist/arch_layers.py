"""校验 ARCH 分层声明（REQ-94），扫描 codist 越层静态导入及限期例外。"""

from __future__ import annotations

import ast
import json
import types
from collections import deque
from collections.abc import Collection, Iterator
from datetime import date
from importlib.util import resolve_name
from pathlib import Path
from typing import Any

from . import debt_due
from .arch_model import LAYERS
from .arch_schema import DECLARED_SCHEMAS, LAYER_KEYS, LAYER_REQUIRED_ROLES, LAYER_ROLES, finding


def declared_layers(block: dict[str, Any]) -> set[str]:
    return {item["id"] for item in block.get("layers") or []
            if isinstance(item, dict) and isinstance(item.get("id"), str)}


def is_declared_schema(block: dict[str, Any]) -> bool:
    return block.get("schema") in DECLARED_SCHEMAS


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    declared = declared_layers(block)
    if is_declared_schema(block):
        findings = _check_declarations(block, declared)
    else:
        findings = []
        unknown = declared - LAYERS
        if unknown:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", "/layers", f"未知层：{sorted(unknown)}"))
    findings.extend(_check_modules(block, declared))
    findings.extend(_check_violations(block))
    return findings


def _check_declarations(block: dict[str, Any], declared: set[str]) -> list[dict[str, str]]:
    """``@3`` 的层声明：形状、角色覆盖、依赖规则与反例。"""
    findings: list[dict[str, str]] = []
    rows = block.get("layers")
    if not isinstance(rows, list) or not rows:
        return [finding("E_ARCH_LAYER_DEFINITION", "/layers",
                        "layers 必须是非空数组：每层给定义与依赖规则")]
    seen: dict[str, int] = {}
    roles: set[str] = set()
    for index, layer in enumerate(rows):
        path = f"/layers/{index}"
        if not isinstance(layer, dict):
            findings.append(finding("E_ARCH_LAYER_DEFINITION", path, "层必须是对象"))
            continue
        extra = sorted(set(layer) - LAYER_KEYS)
        if extra:
            findings.append(finding("E_ARCH_LAYER_DEFINITION", path,
                                    f"@3 的层只允许 {sorted(LAYER_KEYS)}，多了 {extra}"))
        layer_id = layer.get("id")
        if not isinstance(layer_id, str) or not layer_id.strip():
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/id", "层缺 id"))
        elif layer_id in seen:
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/id",
                                    f"层 {layer_id} 重复（第 {seen[layer_id]} 项已声明）"))
        else:
            seen[layer_id] = index
        role = layer.get("role")
        if not isinstance(role, str) or role not in LAYER_ROLES:
            findings.append(finding("E_ARCH_LAYER_ROLE", f"{path}/role",
                                    f"role 必须是 {sorted(LAYER_ROLES)} 之一；实际 {role!r}"))
        else:
            roles.add(role)
        definition = layer.get("definition")
        if not isinstance(definition, str) or not definition.strip():
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/definition",
                                    "每层都要写 definition：这一层放什么、不放什么"))
        depends = layer.get("depends_on")
        if not isinstance(depends, list):
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/depends_on",
                                    "depends_on 必须是数组（可以为空）"))
        else:
            findings.extend(finding("E_ARCH_LAYER_DEFINITION", f"{path}/depends_on",
                                    f"depends_on 只能引用已声明的层；{target!r} 不在 {sorted(declared)} 里")
                            for target in depends if not isinstance(target, str) or target not in declared)
        rejects = layer.get("rejects")
        if not isinstance(rejects, list) or not rejects or any(
            not isinstance(item, str) or not item.strip() for item in rejects
        ):
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/rejects",
                                    "每层都要有至少一条 rejects 反例：什么样的模块会被这一层拒绝"))
    findings.extend(finding("E_ARCH_LAYER_ROLE", "/layers", f"层集合缺 role={role} 的层：至少要覆盖领域层与交付层")
                    for role in LAYER_REQUIRED_ROLES if role not in roles)
    return findings


def _check_modules(block: dict[str, Any], declared: set[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, module in enumerate(block.get("modules") or []):
        if not isinstance(module, dict):
            continue
        name = module.get("id")
        if not isinstance(name, str):
            continue
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", f"/modules/{index}/id", f"{name} 重复"))
        seen.add(name)
        if not isinstance(module.get("layer"), str) or module["layer"] not in declared:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", f"/modules/{index}/layer",
                                    f"{name} 的层 {module.get('layer')!r} 没有声明"))
    return findings


def _check_violations(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for index, violation in enumerate(block.get("violations") or []):
        if not isinstance(violation, dict):
            findings.append(finding("E_ARCH_VIOLATION", f"/violations/{index}", "违反项必须是对象"))
            continue
        findings.extend(finding("E_ARCH_VIOLATION", f"/violations/{index}/{key}", f"违反项缺 {key}")
                        for key in ("module", "owner", "due") if not violation.get(key))
    return findings


ImportPair = tuple[str, str]
ImportLocations = dict[ImportPair, list[tuple[str, int]]]
PackageBindings = dict[str, set[ast.AST]]
LAYER_ALLOWLIST = Path("arch/layers-allowlist.json")
PACKAGE_NAME = "codist"
_NESTED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_NAMESPACE_ATTRIBUTES = frozenset(dir(types.ModuleType)) | {
    "__name__", "__doc__", "__package__", "__loader__", "__spec__",
    "__path__", "__file__",
}
_SELF_ATTRIBUTES = _NAMESPACE_ATTRIBUTES | {"__cached__", "__builtins__", "__annotations__"}
OPAQUE = "\x00opaque"  # Dynamic writes make bindings opaque for every name.
DELETED = "\x00deleted"  # Named deletes make bindings opaque and retain the deleted name nodes.


class ImportScanError(ValueError):
    def __init__(self, path: str, message: str) -> None:
        super().__init__(message)
        self.path = path

def _module_id(name: str) -> str:
    return "__init__" if name == PACKAGE_NAME else name.removeprefix(f"{PACKAGE_NAME}.")

def _local_target(name: str, modules: dict[str, Path], packages: dict[str, Path]) -> str | None:
    if name == PACKAGE_NAME:
        return name if name in packages and name not in modules else None
    parent, _, leaf = name.rpartition(".")
    if leaf == "__init__" and parent in modules and modules[parent].name == "__init__.py":
        return parent
    return name if name in modules or name in packages else None

def _scope_nodes(node: ast.AST) -> Iterator[ast.AST]:
    yield node
    for field, value in ast.iter_fields(node):
        if (field == "body" and isinstance(node, (*_NESTED_SCOPES, ast.Lambda))
                or field == "target" and (isinstance(node, ast.comprehension)
                                          or isinstance(node, ast.AnnAssign) and node.value is None
                                          and isinstance(node.target, ast.Name))):
            continue
        for child in value if isinstance(value, list) else (value,):
            if isinstance(child, ast.AST):
                yield from _scope_nodes(child)

def _binding_names(node: ast.AST) -> Iterator[str]:
    match node:
        case ast.Name(id=name, ctx=ast.Store()) | ast.MatchMapping(rest=str(name)):
            yield name
        case (ast.MatchAs(name=str(name)) | ast.MatchStar(name=str(name)) | ast.ExceptHandler(name=str(name))
              | ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name)):
            yield name
        case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
            yield from (alias.asname or alias.name.partition(".")[0] for alias in aliases if alias.name != "*")

def _possible_package_bindings(tree: ast.Module) -> PackageBindings:
    """Collect possible bindings, named deletes and dynamic writes."""
    bound: PackageBindings = {}
    for node in _scope_nodes(tree):
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Del)
                and (node.id in _SELF_ATTRIBUTES or node.id in bound)):
            bound.setdefault(DELETED, set()).add(node)
        for name in _binding_names(node):
            bound.setdefault(name, set()).add(node)
    if any(isinstance(node, (ast.Call, ast.Global, ast.Nonlocal))
           or isinstance(node, _NESTED_SCOPES) and node.decorator_list
           or isinstance(node, (ast.Attribute, ast.Subscript)) and isinstance(node.ctx, (ast.Store, ast.Del))
           or isinstance(node, ast.alias) and node.name == "*"
           for node in ast.walk(tree)):
        bound[OPAQUE] = set()
    return bound

def _binds_child(node: ast.AST, package: str, name: str) -> bool:
    return (isinstance(node, ast.ImportFrom) and node.level <= package.count(".") + 1
            and resolve_name("." * node.level + (node.module or ""), package) == package
            and all(alias.name == name for alias in node.names if (alias.asname or alias.name) == name))

def _mangle(name: str, class_name: str) -> str:
    if class_name and name.startswith("__") and not name.endswith("__") and "." not in name:
        return f"_{class_name}{name}"
    return name

def _import_targets(
    node: ast.Import | ast.ImportFrom, package: str, modules: dict[str, Path], packages: dict[str, Path],
    bindings: dict[str, PackageBindings | Exception], location: str, class_name: str,
) -> Iterator[str]:
    """Ignore self-assignment and lift delete-induced opacity only for undeleted in-package siblings."""
    if isinstance(node, ast.Import):
        for alias in node.names:
            if target := _local_target(_mangle(alias.name, class_name), modules, packages):
                yield target
        return
    try:
        base = resolve_name("." * node.level + _mangle(node.module or "", class_name), package)
    except ImportError as exc:
        raise ImportScanError(location, "相对导入超出 codist 包层级") from exc
    if base != PACKAGE_NAME and not base.startswith(f"{PACKAGE_NAME}."):
        return
    is_package = base in packages
    attributes = _SELF_ATTRIBUTES if base in modules else _NAMESPACE_ATTRIBUTES
    bound = bindings.get(base, {})
    member_names = dict.fromkeys(name for alias in node.names for name in (alias.name, _mangle(alias.name, class_name)))
    for name in member_names:
        if name == "*":
            raise ImportScanError(location, "星号导入无法静态确定目标")
        member = f"{base}.{name}"
        if isinstance(bound, Exception):
            detail = f"；初始化器不可编译：{bound.msg}" if isinstance(bound, SyntaxError) else ""
            raise ImportScanError(_module_id(member), f"无法解析包初始化文件：{type(bound).__name__}{detail}") from bound
        deleted = {item.id for item in bound.get(DELETED, ()) if isinstance(item, ast.Name)}
        if is_package and name in attributes and name not in deleted:
            yield base
            continue
        target = _local_target(member if is_package else base, modules, packages)
        delete_opaque = bool(deleted) and (target is None or base != package or name in deleted)
        opaque = "__getattr__" in bound or OPAQUE in bound or delete_opaque
        if opaque or any(binding is not node and (target != member or not _binds_child(binding, base, name))
                         for binding in bound.get(name, ())):
            if target is not None:
                detail = ("包用 __getattr__ 动态导出" if "__getattr__" in bound else
                          "包初始化器有动态写入，无法判断包属性" if opaque else "包属性与子模块同名，无法静态判定")
                raise ImportScanError(_module_id(member), detail)
            target = base
        if target is not None:
            yield target

def _raise_walk_error(error: OSError) -> None:
    raise error

def _ambiguous(root: Path, name: str, first: Path, second: Path) -> ImportScanError:
    paths = sorted(path.relative_to(root).as_posix() for path in (first, second))
    return ImportScanError(_module_id(name), f"导入目标有歧义：{' 与 '.join(paths)}")

def _source_index(source: Path, root: Path) -> tuple[dict[str, Path], dict[str, Path]]:
    modules: dict[str, Path] = {}
    packages: dict[str, Path] = {}
    for directory, subdirs, names in source.walk(on_error=_raise_walk_error):
        subdirs[:] = sorted(name for name in subdirs if not (directory / name).is_junction())
        package = ".".join((PACKAGE_NAME, *directory.relative_to(source).parts))
        if package in packages:
            raise _ambiguous(root, package, packages[package], directory)
        packages[package] = directory
        for filename in sorted(names):
            if not filename.endswith(".py"):
                continue
            path = directory / filename
            name = package if filename == "__init__.py" else f"{package}.{path.stem}"
            if name in modules:
                raise _ambiguous(root, name, modules[name], path)
            modules[name] = path
    for name in sorted(modules.keys() & packages.keys()):
        path = modules[name]
        if path != packages[name] / "__init__.py":
            raise _ambiguous(root, name, path, packages[name])
        if initializer_alias := packages.get(f"{name}.__init__"):
            raise _ambiguous(root, f"{name}.__init__", path, initializer_alias)
    return modules, packages

def scan_imports(root: Path) -> ImportLocations:
    """Collect static imports between real module IDs, with all source locations."""
    modules, packages = _source_index(root / "src/codist", root)
    bindings: dict[str, PackageBindings | Exception] = {}
    imports = []
    for name, path in sorted(modules.items()):
        initializer = path.name == "__init__.py"
        package = name if initializer else name.rpartition(".")[0]
        location = path.relative_to(root).as_posix()
        try:
            source = path.read_bytes()
            if initializer:
                compile(source, location, "exec", dont_inherit=True)
            tree = ast.parse(source, filename=location)
        except (OSError, SyntaxError, ValueError) as exc:
            if not initializer:
                raise
            bindings[name] = exc
            continue
        if initializer:
            bindings[name] = _possible_package_bindings(tree)
        pending: deque[tuple[ast.AST, str]] = deque([(tree, "")])
        while pending:
            node, class_name = pending.popleft()
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                imports.append((name, package, location, node, class_name))
            if isinstance(node, ast.ClassDef):
                class_name = node.name.lstrip("_")
            pending.extend((child, class_name) for child in ast.iter_child_nodes(node))

    edges: ImportLocations = {}
    for name, package, location, node, class_name in imports:
        for target in _import_targets(node, package, modules, packages, bindings, f"{location}:{node.lineno}", class_name):
            edges.setdefault((_module_id(name), _module_id(target)), []).append((location, node.lineno))
    for bound in bindings.values():
        if isinstance(bound, Exception):
            raise bound
    return {pair: sorted(set(edges[pair])) for pair in sorted(edges)}

def forbidden_imports(block: dict[str, Any], edges: ImportLocations) -> Iterator[tuple[ImportPair, str, list[str]]]:
    """Apply the declared layer policy without consulting candidate violations or baseline."""
    modules = {row["id"]: row["layer"] for row in block["modules"] if isinstance(row, dict)
               and isinstance(row.get("id"), str) and isinstance(row.get("layer"), str)}
    layers = {row["id"]: row["depends_on"] for row in block["layers"] if isinstance(row, dict)
              and isinstance(row.get("id"), str) and isinstance(row.get("depends_on"), list)
              and all(isinstance(target, str) for target in row["depends_on"])}
    for pair in sorted(edges):
        source, target = pair
        source_layer, target_layer = modules.get(source), modules.get(target)
        if source_layer in layers and target_layer in layers and source_layer != target_layer:
            allowed = layers[source_layer]
            if target_layer not in allowed:
                yield pair, target_layer, sorted(allowed)

def _load_import_allowlist(root: Path, *, legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None) -> tuple[dict[ImportPair, debt_due.DebtDue], list[dict[str, str]]]:
    path = LAYER_ALLOWLIST.as_posix()
    try:
        rows = json.loads((root / LAYER_ALLOWLIST).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, []
    except (OSError, ValueError) as exc:
        return {}, [finding("E_ARCH_LAYER_IMPORT_INPUT", path, f"无法读取越层允许清单：{type(exc).__name__}")]
    if not isinstance(rows, list):
        return {}, [finding("E_ARCH_LAYER_IMPORT_INPUT", path, "越层允许清单必须是数组")]
    allowed: dict[ImportPair, debt_due.DebtDue] = {}
    findings = []
    for index, row in enumerate(rows):
        location = f"{path}/{index}"
        if (not isinstance(row, dict) or set(row) != {"from", "to", "owner", "due", "reason"}
                or any(not isinstance(row[key], str) or not row[key].strip() for key in ("from", "to", "owner", "reason"))):
            findings.append(finding("E_ARCH_LAYER_IMPORT_INPUT", location, "越层例外需要 from/to、owner、双锚 due、reason"))
            continue
        due, err = debt_due.parse_due(row["due"], path=location, identity=debt_due.entry_identity("layers", row), legacy_identities=legacy_identities)
        if err is not None:
            code = "E_DEBT_DUE_BINDS_REV" if err["code"] == "E_DEBT_DUE_BINDS_REV" else "E_ARCH_LAYER_IMPORT_INPUT"
            findings.append(finding(code, location, err["message"]))
            continue
        pair = (row["from"], row["to"])
        if pair in allowed:
            findings.append(finding("E_ARCH_LAYER_IMPORT_INPUT", location, "同一越层边不得重复登记"))
            continue
        allowed[pair] = due  # type: ignore[assignment]
    return allowed, findings

def check_imports(block: dict[str, Any], root: str | Path, *, closed_milestones: Collection[str] = (),
                  today: date | None = None, legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None) -> list[dict[str, str]]:
    """Reject new or overdue source-level layer violations."""
    root = Path(root)
    allowed, findings = _load_import_allowlist(root, legacy_identities=legacy_identities)
    try:
        edges = scan_imports(root)
    except ImportScanError as exc:
        return [*findings, finding("E_ARCH_LAYER_IMPORT_INPUT", exc.path, str(exc))]
    except (OSError, SyntaxError, ValueError) as exc:
        location = exc.filename if isinstance(exc, SyntaxError) else "src/codist"
        if isinstance(exc, SyntaxError) and exc.lineno:
            location = f"{location}:{exc.lineno}"
        return [*findings, finding("E_ARCH_LAYER_IMPORT_INPUT", location or "src/codist", f"无法扫描导入：{type(exc).__name__}")]
    known = {row["id"] for row in block["modules"] if isinstance(row, dict) and isinstance(row.get("id"), str)}
    for pair, locations in edges.items():
        if missing := sorted(set(pair) - known):
            source_lines = ", ".join(f"{path}:{line}" for path, line in locations)
            findings.append(finding("E_ARCH_LAYER_IMPORT_INPUT", " → ".join(pair), f"{source_lines}：模块未在 ARCH 归层：{', '.join(missing)}"))
    for pair, target_layer, permitted in forbidden_imports(block, edges):
        due = allowed.get(pair)
        if due is not None and not debt_due.is_overdue(due, closed_milestones, today, current_rev=block["revision"]):
            continue
        code = "E_ARCH_LAYER_IMPORT" if due is None else "E_ARCH_LAYER_IMPORT_OVERDUE"
        reason = "未列入越层允许清单" if due is None else debt_due.overdue_label(due, closed_milestones, today)
        locations = ", ".join(f"{path}:{line}" for path, line in edges[pair])
        findings.append(finding(code, " → ".join(pair), f"{locations}：目标层 {target_layer} 不在允许层 {permitted} 中；{reason}"))
    for pair in sorted(allowed.keys() - edges.keys()):
        findings.append(dict(code="W_ARCH_LAYER_IMPORT_STALE", severity="warn", path=" → ".join(pair),
                             message=f"源码中已无此导入，可从 {LAYER_ALLOWLIST.as_posix()} 删除"))
    return findings
