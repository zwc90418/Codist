"""AC-104.4: the ARCH gate checks static imports and AST binding targets.

It compiles initializers without executing them and routes built-in module attributes
to the package. Calls, decorators, attribute/subscript writes and deletes, global
or nonlocal declarations, star imports, and module-level __getattr__ are opaque.
Deleting a bound module name marks the package opaque as a conservative tradeoff.
Conservative rejections are a fail-closed tradeoff; R3/R15 cover runtime effects.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from codist import arch_layers, debt_due
from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing_codes import OTHER_CODES
from tests.test_arch_models_declared import case
from tests.test_arch_register import write_arch
from tests.test_arch_v4_gates import cli, put


def exception(due):
    return {"from": "arch_schema", "to": "sibling", "owner": "supervisor", "due": due, "reason": "fixture"}


def fixture(root):
    block = case(root)
    block.update(revision=2, violations=[])
    next(row for row in block["modules"] if row["id"] == "sibling")["layer"] = "cli"
    return block, write_arch(root, block)


def import_cases(root):
    _, path = fixture(root)
    same_arch = path.read_bytes()
    put(root, "src/codist/sibling.py", "from codist.arch_schema import value\n")
    for name, source, rows in (
        ("legal", "value = 1\n", []),
        ("unlisted", "value = 1\nfrom . import sibling\n", []),
        ("overdue", "value = 1\nfrom . import sibling\n", [exception("M8@2000-01-01")]),
        ("unexpired", "value = 1\nfrom . import sibling\n", [exception("M8@2099-12-31")]),
        ("stale", "value = 1\n", [exception("M8@2000-01-01")]),
    ):
        put(root, "src/codist/arch_schema.py", source)
        put(root, arch_layers.LAYER_ALLOWLIST.as_posix(), json.dumps(rows))
        exit_code, raw = cli(path, root)
        assert path.read_bytes() == same_arch
        yield name, exit_code, json.loads(raw)


def package_import_check(root, files, layers, *, source_layer="domain"):
    """Declare nested fixture IDs as planned: the separate completeness gate is flat."""
    root.mkdir(exist_ok=True)
    block, _ = fixture(root)
    if "io" in layers.values():
        block["layers"].append(dict(id="io", role="delivery", definition="I/O 边界",
                                    depends_on=[] if source_layer == "io" else ["domain"], rejects=["领域规则"]))
    next(row for row in block["modules"] if row["id"] == "arch_schema")["layer"] = source_layer
    for module, layer in layers.items():
        existing = f"{module}.py" in files and module != "__init__"
        block["modules"].append(dict(id=module, component="core", layer=layer,
                                     status="existing" if existing else "planned"))
        if not existing:
            block["target_state"][0]["modules"].append(module)
    path = write_arch(root, block)
    for name, source in files.items():
        put(root, f"src/codist/{name}", source)
    exit_code, raw = cli(path, root)
    return exit_code, json.loads(raw)


def package_import_cases(root):
    cases = (
        ("relative-package", {"arch_schema.py": "from .pkg import store\n", "pkg/store.py": "value = 1\n"},
         {"pkg.store": "cli"}),
        ("absolute-package", {"arch_schema.py": "import codist.pkg.store\n", "pkg/store.py": "value = 1\n"},
         {"pkg.store": "cli"}),
        ("reexport", {"arch_schema.py": "from .pkg import ledger_store\n",
                      "pkg/__init__.py": "from .. import ledger_store\n", "ledger_store.py": "value = 1\n"},
         {"pkg": "domain", "ledger_store": "cli"}),
        ("distinct-names", {"a/same.py": "from .. import sibling\n", "b/same.py": "from .. import sibling\n"},
         {"a.same": "domain", "b.same": "cli"}),
        ("ambiguous", {"arch_schema.py": "from .pkg import store\n", "pkg/store.py": "value = 1\n",
                       "pkg/store/__init__.py": "value = 2\n"}, {}),
        ("undeclared", {"arch_schema.py": "from .pkg import incoming\n", "pkg/incoming.py": "value = 1\n",
                        "pkg/outgoing.py": "from .. import sibling\n", "__init__.py": "value = 1\n"}, {}),
    )
    for name, files, layers in cases:
        yield name, *package_import_check(root / name, files, layers)


def shadowed_import_cases(root):
    for name, initializer, child_layer in (
        ("package-attribute", "store = 42\n", None),
        ("shadowed-submodule", "store = 42\n", "domain"),
        ("dynamic-package-attribute", "def __getattr__(name):\n    return 42\n", "domain"),
        ("pure-submodule", "value = 1\n", "io"),
    ):
        files = {"arch_schema.py": "from .pkg import store\n", "pkg/__init__.py": initializer}
        layers = {"pkg": "io"}
        if child_layer is not None:
            files["pkg/store.py"] = "value = 1\n"
            layers["pkg.store"] = child_layer
        yield name, *package_import_check(root / name, files, layers)


def package_binding_cases(root):
    ambiguous = ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")
    package_edge = ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg")
    child_edge = ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store")
    loop = "for store in [42]: pass\n"
    for name, initializer, child_layer, expected in (
        ("for-target-with-child", loop, "domain", ambiguous),
        ("for-target-no-child", loop, None, package_edge),
        ("with-target", "from contextlib import nullcontext\nwith nullcontext(42) as store: pass\n", "domain", ambiguous),
        ("match-capture", "match 42:\n    case store: pass\n", "domain", ambiguous),
        ("walrus-target", "if (store := 42): pass\n", "domain", ambiguous),
        ("nested-global", "def set_it():\n    global store\n    store = 42\nset_it()\n", "domain", ambiguous),
        ("globals-write", 'globals()["store"] = 42\n', "domain", ambiguous),
        ("external-star", "from math import *\n", "domain", ambiguous),
        ("annotation-only", "store: int\n", "domain", child_edge),
        ("deleted-binding", "store = 42\ndel store\n", "domain", ambiguous),
    ):
        files = {"arch_schema.py": "from .pkg import store\n", "pkg/__init__.py": initializer}
        layers = {"pkg": "io"}
        if child_layer is not None:
            files["pkg/store.py"] = "value = 1\n"
            layers["pkg.store"] = child_layer
        source_layer = "io" if name in {"annotation-only", "deleted-binding"} else "domain"
        yield name, expected, *package_import_check(root / name, files, layers, source_layer=source_layer)


def package_initializer_cases(root):
    dynamic = "包初始化器有动态写入，无法判断包属性"
    package_edge = ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg")
    ambiguous = ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")
    alias = 'import sys\nput = setattr\nput(sys.modules[__name__], "store", 42)\n'
    real_shape = (Path(__file__).resolve().parents[1] / "src/codist/__init__.py").read_text(encoding="utf-8")
    for name, source, initializer, child, expected, detail in (
        ("setattr-alias-with-child", "store", alias, True, ambiguous, dynamic),
        ("setattr-alias-no-child", "store", alias, False, package_edge, "目标层 io"),
        ("predefined-no-child", "__name__", "", False, package_edge, "目标层 io"),
        ("predefined-with-child", "__name__", "", True, package_edge, "目标层 io"),
        ("predefined-opaque", "__path__", alias, True, package_edge, "目标层 io"),
        ("compile-error", "store", "yield 42\n", True, ambiguous, "初始化器不可编译"),
        ("decorator-write", "store", 'def patch(fn):\n    fn.__globals__["store"] = 42\n'
         '    return fn\n@patch\ndef decorated(): pass\n', True, ambiguous, dynamic),
        ("importlib-write", "store", "import importlib\nimportlib.import_module(__name__).store = 42\n",
         True, ambiguous, dynamic),
        ("setattr-direct", "store", 'import sys\nsetattr(sys.modules[__name__], "store", 42)\n',
         True, ambiguous, dynamic),
        ("attribute-delete", "store", "del module.store\n", True, ambiguous, dynamic),
        ("subscript-delete", "store", 'del namespace["store"]\n', True, ambiguous, dynamic),
        ("global-only", "store", "def f():\n    global other\n", True, ambiguous, dynamic),
        ("nonlocal-only", "store", "def f():\n    other = 0\n    def inner():\n        nonlocal other\n",
         True, ambiguous, dynamic),
        ("getattr-no-child", "store", "def __getattr__(name): return 42\n", False, package_edge, "目标层 io"),
        ("self-binding", "store", "from . import store\n", True, None, ""),
        ("self-binding-qualified", "store", "from ..pkg import store\n", True, None, ""),
        ("self-binding-opaque", "store", "from . import store\nupdate()\n", True, ambiguous, dynamic),
        ("self-binding-mixed", "store", "from . import store\nstore = 42\n", True, ambiguous, "同名"),
        ("self-binding-mixed-aliases", "store", "from . import store, other as store\n", True, ambiguous, "同名"),
        ("all-only", "store", '__all__ = ["store"]\n', True, None, ""),
        ("annotation-only-clean", "store", "store: int\n", True, None, ""),
        ("real-initializer-shape", "store", real_shape, True, None, ""),
    ):
        case_root = root / name
        files = {"arch_schema.py": f"from .pkg import {source}\n", "pkg/__init__.py": initializer}
        layers = {"pkg": "io"}
        if child:
            layers[f"pkg.{source}"] = "domain"
            files[f"pkg/{source}.py"] = "value = 1\n"
        exit_code, report = package_import_check(case_root, files, layers)
        yield name, expected, detail, exit_code, report, case_root


def package_r6_cases(root):
    package_edge = ("E_ARCH_LAYER_IMPORT", "pkg.reader → pkg")
    ambiguous = ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")
    for name, initializer, child, expected in (
        ("read-before-del-no-child", "store=42\nfrom . import reader\ndel store\n", False, package_edge),
        ("read-before-del-with-child", "store=42\nfrom . import reader\ndel store\n", True, ambiguous),
        ("read-before-del-same-line", "store=42; from . import reader; del store\n", True, ambiguous),
        ("read-before-binding-same-line", "from . import reader; store=42; del store\n", True, ambiguous),
        ("read-after-del", "store=42\ndel store\n", True, ambiguous),
    ):
        files = {"pkg/__init__.py": initializer, "pkg/reader.py": "from . import store\n"}
        layers = {"pkg": "io", "pkg.reader": "domain"}
        if child:
            files["pkg/store.py"] = ""
            layers["pkg.store"] = "domain"
        yield name, expected, *package_import_check(root / name, files, layers)

    for attribute in ("__annotations__", "__class__", "__name__"):
        for child in (False, True):
            name = f"{attribute}-{'with' if child else 'no'}-child"
            files = {"arch_schema.py": f"from .pkg import {attribute}\n", "pkg/__init__.py": ""}
            layers = {"pkg": "io"}
            if child:
                files[f"pkg/{attribute}.py"] = ""
                layers[f"pkg.{attribute}"] = "domain"
            yield name, ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg"), *package_import_check(root / name, files, layers)

    for name, initializer in (
        ("rebound-after-del", "store=42; del store; store=43\n"),
        ("decorator-write", 'def patch(fn):\n    fn.__globals__["store"] = 42\n    return fn\n@patch\ndef item(): pass\n'),
        ("decorator-function", "def patch(fn): return fn\n@patch\ndef item(): pass\n"),
        ("decorator-async", "def patch(fn): return fn\n@patch\nasync def item(): pass\n"),
        ("decorator-class", "def patch(cls): return cls\n@patch\nclass Item: pass\n"),
    ):
        files = {"arch_schema.py": "from .pkg import store\n", "pkg/__init__.py": initializer, "pkg/store.py": ""}
        yield name, ambiguous, *package_import_check(root / name, files, {"pkg": "io", "pkg.store": "domain"})


def package_r7_cases(root):
    indirect = {
        "pkg/__init__.py": "store=42\nfrom . import bridge\ndel store\n",
        "pkg/bridge.py": "from . import reader\n",
        "pkg/reader.py": "from . import store\n",
    }
    deferred = {
        "pkg/__init__.py": "store=42\nfrom . import reader\ndel store\n",
        "pkg/reader.py": "def get():\n    from . import store\n    return store\n",
        "pkg/store.py": "",
    }
    for name, files, layers, expected in (
        ("indirect-before-del-no-child", indirect, {"pkg": "io", "pkg.bridge": "domain", "pkg.reader": "domain"},
         ("E_ARCH_LAYER_IMPORT", "pkg.reader → pkg")),
        ("deferred-after-del-with-child", deferred, {"pkg": "domain", "pkg.reader": "domain", "pkg.store": "cli"},
         ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")),
        ("indirect-deferred-after-del-with-child", {**indirect, "pkg/reader.py": deferred["pkg/reader.py"],
                                                   "pkg/store.py": ""},
         {"pkg": "domain", "pkg.bridge": "domain", "pkg.reader": "domain", "pkg.store": "cli"},
         ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")),
        ("main-submodule", {"arch_schema.py": "from .pkg import __main__\n", "pkg/__init__.py": "",
                            "pkg/__main__.py": "value = 1\n"}, {"pkg": "domain", "pkg.__main__": "cli"},
         ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.__main__")),
        ("deleted-binding-opaque-for-other-member", {"arch_schema.py": "from .pkg import other\n",
                                                      "pkg/__init__.py": "store=42\ndel store\n", "pkg/other.py": ""},
         {"pkg": "domain", "pkg.other": "domain"}, ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.other")),
    ):
        yield name, expected, *package_import_check(root / name, files, layers)


def package_r8_cases(root):
    for attribute in ("__cached__", "__builtins__"):
        child = f"pkg.{attribute}"
        files = {"arch_schema.py": f"from .pkg import {attribute}\n", f"pkg/{attribute}.py": ""}
        name = f"namespace-{attribute}"
        yield name, ("E_ARCH_LAYER_IMPORT", f"arch_schema → {child}"), *package_import_check(
            root / name, files, {"pkg": "domain", child: "cli"})
        name = f"regular-{attribute}"
        yield name, ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg"), *package_import_check(
            root / name, {**files, "pkg/__init__.py": ""}, {"pkg": "io", child: "cli"})


def package_r9_cases(root):
    for attribute in ("__cached__", "__builtins__"):
        child = f"pkg.{attribute}"
        files = {"arch_schema.py": f"from .pkg import {attribute}\n", "pkg/__init__.py": f"del {attribute}\n"}
        name = f"deleted-{attribute}-with-child"
        yield name, ("E_ARCH_LAYER_IMPORT_INPUT", child), None, *package_import_check(
            root / name, {**files, f"pkg/{attribute}.py": ""}, {"pkg": "domain", child: "cli"})
        name = f"deleted-{attribute}-no-child"
        yield name, None, (("arch_schema", "pkg"),), *package_import_check(root / name, files, {"pkg": "domain"})

    files = {"arch_schema.py": "\n".join(["class C:", "    from .__tools import value", ""]),
             "_C__tools.py": "value = 42\n"}
    pair = ("arch_schema", "_C__tools")
    yield "class-private-cross-layer", ("E_ARCH_LAYER_IMPORT", " → ".join(pair)), (pair,), *package_import_check(
        root / "class-private-cross-layer", files, {"_C__tools": "cli"})
    yield "class-private-same-layer", None, (pair,), *package_import_check(
        root / "class-private-same-layer", files, {"_C__tools": "domain"})
    files = {"arch_schema.py": "class Outer:\n    class __Inner:\n        from .__tools import value as __alias\n",
             "_Inner__tools.py": "value = 42\n"}
    pair = ("arch_schema", "_Inner__tools")
    name = "nested-class-private-import"
    yield name, ("E_ARCH_LAYER_IMPORT", " → ".join(pair)), (pair,), *package_import_check(
        root / name, files, {"_Inner__tools": "cli"})

    files = {"arch_schema.py": "\n".join(["class C:", "    from .pkg import __tools as tools", ""]),
             "pkg/__init__.py": "_C__tools = 42\n", "pkg/__tools.py": ""}
    pair = ("arch_schema", "pkg.__tools")
    name = "class-private-fromlist"
    yield name, ("E_ARCH_LAYER_IMPORT", " → ".join(pair)), (("arch_schema", "pkg"), pair), *package_import_check(
        root / name, files, {"pkg": "domain", "pkg.__tools": "cli"})

    for name, initializer, expected in (
        ("namespace-root", {}, ("E_ARCH_LAYER_IMPORT", "arch_schema → __init__")),
        ("regular-root", {"__init__.py": ""}, None),
    ):
        edges = (("arch_schema", "__init__"),) if expected else ()
        yield name, expected, edges, *package_import_check(
            root / name, {"arch_schema.py": "import codist\n", **initializer}, {"__init__": "cli"})


class ImportGateTest(unittest.TestCase):
    def test_r9_package_imports_through_cli(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, expected, edges, exit_code, report in package_r9_cases(root):
                with self.subTest(name=name):
                    self.assertEqual(exit_code, 2 if expected else 0)
                    self.assertEqual([(row["code"], row["path"]) for row in report["findings"]],
                                     [expected] if expected else [])
                    if edges is not None:
                        self.assertEqual(tuple(arch_layers.scan_imports(root / name)), edges)
                    if name == "class-private-cross-layer":
                        self.assertIn("src/codist/arch_schema.py:2", report["findings"][0]["message"])

    def test_r8_package_imports_through_cli(self):
        with TemporaryDirectory() as tmp:
            for name, expected, exit_code, report in package_r8_cases(Path(tmp)):
                with self.subTest(name=name):
                    self.assertEqual(exit_code, 2)
                    self.assertEqual([(row["code"], row["path"]) for row in report["findings"]], [expected])

    def test_r7_package_imports_through_cli(self):
        with TemporaryDirectory() as tmp:
            for name, expected, exit_code, report in package_r7_cases(Path(tmp)):
                with self.subTest(name=name):
                    self.assertEqual(exit_code, 2)
                    self.assertEqual([(row["code"], row["path"]) for row in report["findings"]], [expected])

    def test_r6_package_imports_through_cli(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, expected, exit_code, report in package_r6_cases(root):
                with self.subTest(name=name):
                    self.assertEqual(exit_code, 2)
                    self.assertEqual([(row["code"], row["path"]) for row in report["findings"]], [expected])

    def test_new_overdue_grandfathered_and_removed_through_cli(self):
        expected = {
            "legal": (0, [], []),
            "unlisted": (2, ["E_ARCH_LAYER_IMPORT"], []),
            "overdue": (2, ["E_ARCH_LAYER_IMPORT_OVERDUE"], []),
            "unexpired": (0, [], []),
            "stale": (0, [], ["W_ARCH_LAYER_IMPORT_STALE"]),
        }
        with TemporaryDirectory() as tmp:
            for name, exit_code, report in import_cases(Path(tmp)):
                with self.subTest(name=name):
                    errors, warnings = report["findings"], report["warnings"]
                    self.assertEqual((exit_code, [row["code"] for row in errors],
                                      [row["code"] for row in warnings]), expected[name])
                    for row in errors + warnings:
                        self.assertEqual(row["path"], "arch_schema → sibling")
                    if errors:
                        self.assertIn("src/codist/arch_schema.py:2", errors[0]["message"])

    def test_static_import_forms_and_recursive_scan(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = "src/codist/nested/producer.py"
            put(root, source, "\n".join([
                "import codist.sibling as s, codist.missing",
                "from codist.sibling import value",
                "from .sibling import value",
                "from ..sibling import value",
                "from . import sibling as s, unresolved",
                "from codist import sibling as s",
                "from external import sibling",
                "import sibling",
                "import codist",
            ]))
            put(root, "src/codist/__init__.py", "")
            put(root, "src/codist/sibling.py", "value = 1\n")
            put(root, "src/codist/nested/sibling.py", "value = 2\n")
            self.assertEqual(arch_layers.scan_imports(root), {
                ("nested.producer", "nested.sibling"): [(source, 3), (source, 5)],
                ("nested.producer", "sibling"): [(source, line) for line in (1, 2, 4, 6)],
            })

    def test_nested_imports_use_real_targets_and_require_declared_endpoints(self):
        expected = {
            "relative-package": [("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store", "arch_schema.py:1")],
            "absolute-package": [("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store", "arch_schema.py:1")],
            "reexport": [("E_ARCH_LAYER_IMPORT", "pkg → ledger_store", "pkg/__init__.py:1")],
            "distinct-names": [("E_ARCH_LAYER_IMPORT", "a.same → sibling", "a/same.py:1")],
            "ambiguous": [("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store", "导入目标有歧义")],
            "undeclared": [("E_ARCH_LAYER_IMPORT_INPUT", "arch_schema → pkg.incoming", "arch_schema.py:1"),
                           ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.outgoing → sibling", "pkg/outgoing.py:1")],
        }
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, exit_code, report in package_import_cases(root):
                with self.subTest(name=name):
                    errors = report["findings"]
                    self.assertEqual(exit_code, 2)
                    self.assertEqual([(row["code"], row["path"]) for row in errors],
                                     [(code, path) for code, path, _ in expected[name]])
                    for row, (_, _, detail) in zip(errors, expected[name]):
                        self.assertIn(detail, row["message"])
                        if name == "undeclared":
                            self.assertIn("模块未在 ARCH 归层", row["message"])
            self.assertEqual(set(arch_layers.scan_imports(root / "distinct-names")),
                             {("a.same", "sibling"), ("b.same", "sibling")})

    def test_package_attribute_resolution_through_cli(self):
        expected = {
            "package-attribute": ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg", "目标层 io"),
            "shadowed-submodule": ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store", "包属性与子模块同名，无法静态判定"),
            "dynamic-package-attribute": ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store", "包用 __getattr__ 动态导出"),
            "pure-submodule": ("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store", "目标层 io"),
        }
        with TemporaryDirectory() as tmp:
            for name, exit_code, report in shadowed_import_cases(Path(tmp)):
                with self.subTest(name=name):
                    code, path, detail = expected[name]
                    self.assertEqual(exit_code, 2)
                    error, = report["findings"]
                    self.assertEqual((error["code"], error["path"]), (code, path))
                    self.assertIn(detail, error["message"])

    def test_module_scope_binding_forms_block_absolute_from_import(self):
        for initializer in (
            "store: int = 42\n",
            "(other, *store) = (1, 2)\n",
            "def store(): pass\n",
            "async def store(): pass\n",
            "class store: pass\n",
            "import pathlib as store\n",
            "import store.nested\n",
            "from pathlib import Path as store\n",
            "from external import store\n",
            "if condition:\n    store = 42\n",
        ):
            with self.subTest(initializer=initializer), TemporaryDirectory() as tmp:
                exit_code, report = package_import_check(Path(tmp), {
                    "arch_schema.py": "from codist.pkg import store as renamed\n",
                    "pkg/__init__.py": initializer, "pkg/store.py": "value = 1\n",
                }, {"pkg": "io", "pkg.store": "domain"})
                self.assertEqual(exit_code, 2)
                error, = report["findings"]
                self.assertEqual((error["code"], error["path"]), ("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store"))
                self.assertIn("包属性与子模块同名", error["message"])

    def test_package_binding_presence_through_cli(self):
        with TemporaryDirectory() as tmp:
            for name, expected, exit_code, report in package_binding_cases(Path(tmp)):
                with self.subTest(name=name):
                    self.assertEqual(exit_code, 2)
                    error, = report["findings"]
                    self.assertEqual((error["code"], error["path"]), expected)
                    if expected[0] == "E_ARCH_LAYER_IMPORT_INPUT":
                        opaque = name in {"with-target", "nested-global", "globals-write", "external-star",
                                          "deleted-binding"}
                        self.assertEqual(error["message"], "包初始化器有动态写入，无法判断包属性" if opaque
                                         else "包属性与子模块同名，无法静态判定")

    def test_initializer_proof_through_cli(self):
        with TemporaryDirectory() as tmp:
            for name, expected, detail, exit_code, report, root in package_initializer_cases(Path(tmp)):
                with self.subTest(name=name):
                    errors = report["findings"]
                    if expected is None:
                        self.assertEqual((exit_code, errors), (0, []))
                        self.assertIn(("arch_schema", "pkg.store"), arch_layers.scan_imports(root))
                    else:
                        self.assertEqual(exit_code, 2)
                        self.assertEqual([(row["code"], row["path"]) for row in errors], [expected])
                        self.assertIn(detail, errors[0]["message"])

    def test_conservative_binding_forms_keep_package_ambiguous(self):
        for initializer in (
            "store += 42\n",
            "async def bind():\n    global store\n    async for store in values: pass\n",
            "async def bind():\n    global store\n    async with context as store: pass\n",
            "try: raise ValueError\nexcept ValueError as store: pass\n",
            'match values:\n    case {"other": other, **store}: pass\n',
            "match values:\n    case [other, *store]: pass\n",
            "store = 42\nif condition: del store\n",
            "store = 42\ndel store\nstore = 43\n",
            "store = 42\ndel store\ndef later():\n    global store\n    store = 43\nlater()\n",
            'vars()["other"] = 42\n',
            'locals()["other"] = 42\n',
            'exec("other = 42")\n',
            'eval("42")\n',
            'setattr(module, "other", 42)\n',
        ):
            with self.subTest(initializer=initializer), TemporaryDirectory() as tmp:
                exit_code, report = package_import_check(Path(tmp), {
                    "arch_schema.py": "from codist.pkg import store\n",
                    "pkg/__init__.py": initializer, "pkg/store.py": "value = 1\n",
                }, {"pkg": "io", "pkg.store": "domain"})
                self.assertEqual(exit_code, 2)
                self.assertEqual([(row["code"], row["path"]) for row in report["findings"]],
                                 [("E_ARCH_LAYER_IMPORT_INPUT", "pkg.store")])

    def test_inner_scope_and_missing_names_do_not_resolve_to_package(self):
        with TemporaryDirectory() as tmp:
            exit_code, report = package_import_check(Path(tmp), {
                "arch_schema.py": "from .pkg import store, missing\n",
                "pkg/__init__.py": "def helper():\n    store = 1\n    def __getattr__(name): pass\n",
                "pkg/store.py": "value = 1\n",
            }, {"pkg": "io", "pkg.store": "cli"})
            self.assertEqual(exit_code, 2)
            self.assertEqual([(row["code"], row["path"]) for row in report["findings"]],
                             [("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store")])

    def test_explicit_submodule_import_ignores_shadowing(self):
        with TemporaryDirectory() as tmp:
            exit_code, report = package_import_check(Path(tmp), {
                "arch_schema.py": "import codist.pkg.store as target\n",
                "pkg/__init__.py": 'globals()["store"] = 42\n',
                "pkg/store.py": "value = 1\n",
            }, {"pkg": "io", "pkg.store": "cli"})
            self.assertEqual(exit_code, 2)
            self.assertEqual([(row["code"], row["path"]) for row in report["findings"]],
                             [("E_ARCH_LAYER_IMPORT", "arch_schema → pkg.store")])

    def test_invalid_package_initializer_reports_requested_member(self):
        with TemporaryDirectory() as tmp:
            exit_code, report = package_import_check(Path(tmp), {
                "arch_schema.py": "from .a_pkg import store\n", "a_pkg/__init__.py": "store =\n",
            }, {"a_pkg": "io"})
            self.assertEqual(exit_code, 2)
            error, = (row for row in report["findings"] if row["code"].startswith("E_ARCH_LAYER_"))
            self.assertEqual((error["code"], error["path"]), ("E_ARCH_LAYER_IMPORT_INPUT", "a_pkg.store"))
            self.assertIn("无法解析包初始化文件：SyntaxError", error["message"])

    def test_parent_relative_import_resolves_to_package_initializer(self):
        with TemporaryDirectory() as tmp:
            exit_code, report = package_import_check(Path(tmp), {
                "nested/producer.py": "from ..pkg import store\n",
                "pkg/store/__init__.py": "value = 1\n",
            }, {"nested.producer": "domain", "pkg.store": "cli"})
            self.assertEqual(exit_code, 2)
            self.assertEqual([(row["code"], row["path"]) for row in report["findings"]],
                             [("E_ARCH_LAYER_IMPORT", "nested.producer → pkg.store")])

    def test_root_initializer_is_checked_when_it_participates_in_an_edge(self):
        with TemporaryDirectory() as tmp:
            exit_code, report = package_import_check(Path(tmp), {"__init__.py": "from . import sibling\n"}, {})
            self.assertEqual(exit_code, 2)
            error, = report["findings"]
            self.assertEqual((error["code"], error["path"]), ("E_ARCH_LAYER_IMPORT_INPUT", "__init__ → sibling"))
            self.assertIn("src/codist/__init__.py:1：模块未在 ARCH 归层：__init__", error["message"])

    def test_wildcard_and_top_level_collision_block_through_cli(self):
        for source, files, path, detail in (
            ("from . import *\n", {}, "src/codist/arch_schema.py:1", "星号导入无法静态确定目标"),
            ("from . import sibling\n", {"sibling/__init__.py": ""}, "sibling", "导入目标有歧义"),
            ("value = 1\n", {"a/same.py": "", "a.same/__init__.py": ""}, "a.same", "导入目标有歧义"),
        ):
            with self.subTest(source=source, files=files), TemporaryDirectory() as tmp:
                exit_code, report = package_import_check(Path(tmp), {"arch_schema.py": source, **files}, {})
                self.assertEqual(exit_code, 2)
                error, = report["findings"]
                self.assertEqual((error["code"], error["path"]), ("E_ARCH_LAYER_IMPORT_INPUT", path))
                self.assertIn(detail, error["message"])

    def test_same_layer_ignores_empty_depends_on(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block, _ = fixture(root)
            next(row for row in block["modules"] if row["id"] == "sibling")["layer"] = "domain"
            path = write_arch(root, block)
            put(root, "src/codist/arch_schema.py", "from . import sibling\n")
            self.assertEqual(cli(path, root)[0], 0)

    def test_m3_is_inclusive_through_rev20_then_overdue(self):
        legacy = frozenset({("layers", "arch_schema->sibling", "M3")})
        with TemporaryDirectory() as tmp, mock.patch.object(debt_due, "FROZEN_LEGACY_DUES", legacy):
            root = Path(tmp)
            block, _ = fixture(root)
            put(root, arch_layers.LAYER_ALLOWLIST.as_posix(), json.dumps([exception("M3")]))
            for revision, expected in ((20, (0, [])), (21, (2, ["E_ARCH_LAYER_IMPORT_OVERDUE"]))):
                with self.subTest(revision=revision):
                    block["revision"] = revision
                    path = write_arch(root, block)
                    put(root, "src/codist/arch_schema.py", "from .sibling import value\n")
                    exit_code, raw = cli(path, root)
                    self.assertEqual((exit_code, [row["code"] for row in json.loads(raw)["findings"]]), expected)

    def test_bad_allowlist_or_source_cannot_pass(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, path = fixture(root)
            for rows in ("{", "{}", json.dumps([exception(True)]), json.dumps([exception("M4")]),
                         json.dumps([exception("M8@2099-12-31"), exception("M9@2099-12-31")])):
                with self.subTest(rows=rows):
                    put(root, arch_layers.LAYER_ALLOWLIST.as_posix(), rows)
                    exit_code, raw = cli(path, root)
                    self.assertEqual(exit_code, 2)
                    self.assertIn("E_ARCH_LAYER_IMPORT_INPUT", [row["code"] for row in json.loads(raw)["findings"]])
            put(root, arch_layers.LAYER_ALLOWLIST.as_posix(), "[]")
            put(root, "src/codist/sibling.py", "from . import\n")
            exit_code, raw = cli(path, root)
            self.assertEqual(exit_code, 2)
            errors = {row["code"]: row["path"] for row in json.loads(raw)["findings"]}
            self.assertEqual(errors["E_ARCH_LAYER_IMPORT_INPUT"], "src/codist/sibling.py:1")

    def test_new_codes_are_registered(self):
        new_codes = {"E_ARCH_LAYER_IMPORT", "E_ARCH_LAYER_IMPORT_OVERDUE", "E_ARCH_LAYER_IMPORT_INPUT",
                     "W_ARCH_LAYER_IMPORT_STALE"}
        self.assertLessEqual(new_codes, OTHER_CODES.keys())
        self.assertLessEqual(new_codes, KNOWN_REJECT_CODES)


if __name__ == "__main__":
    unittest.main()
