"""경량 코드 색인(scripts/worker/symbol_index.py)과 워커 연결부 단위 테스트 (12-02, docs/ontology-index-20261202.md).

서버 · 모델 · GPU 없이 git 만으로 돈다. 위임 뒤 범위 검사는 가짜 작업 트리(기준 커밋 + 직접 고친 파일)로 본다.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "worker"))
import symbol_index as si  # noqa: E402

_spec = importlib.util.spec_from_file_location("strata_worker", ROOT / "scripts" / "worker" / "strata_worker.py")
w = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(w)

CALC = ("import os\n\n\ndef add(a, b):\n    return a + b\n\n\ndef sub(a, b):\n    return a + b\n\n\n"
        "class Box:\n    def size(self):\n        return add(1, 2)\n")
UTIL = "def strip_text(s):\n    return s.strip()\n"
TEST = "from calc import sub\n\n\ndef test_sub():\n    assert sub(3, 1) == 2\n"


@pytest.fixture()
def repo(tmp_path):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (tmp_path / "calc.py").write_text(CALC, encoding="utf-8")
    (tmp_path / "util.py").write_text(UTIL, encoding="utf-8")
    (tmp_path / "big.py").write_text("x = 1\n" * 400 + "def tiny():\n    return 1\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_calc.py").write_text(TEST, encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "init")
    return tmp_path


# ── 색인 ──
def test_index_nodes_and_edges(repo):
    idx = si.build(repo, "HEAD")
    ids = {n["id"]: n for n in idx["nodes"]}
    assert ids["calc.py::sub"]["start"] == 8 and ids["calc.py::sub"]["end"] == 9
    assert ids["calc.py::Box.size"]["kind"] == "method"
    assert ids["tests/test_calc.py::test_sub"]["kind"] == "test"
    kinds = {(e["from"], e["to"], e["kind"]) for e in idx["edges"]}
    assert ("calc.py", "os", "imports") in kinds
    assert ("calc.py::Box", "calc.py::Box.size", "contains") in kinds
    assert ("calc.py::Box.size", "calc.py::add", "calls") in kinds
    assert ("tests/test_calc.py::test_sub", "calc.py::sub", "test_calls") in kinds
    assert all(e["how"] == "resolved" for e in idx["edges"] if e["kind"] in ("calls", "test_calls"))


def test_syntax_error_file_is_kept_as_module(repo):
    nodes, edges = si.index_source("bad.py", "def x(:\n")
    assert nodes[0]["kind"] == "module" and "SyntaxError" in nodes[0]["error"] and edges == []


def test_queries(repo):
    out = si.query(repo, "HEAD", "outline", "calc.py")
    assert out[0].startswith("# calc.py") and "imports: os" in out[0]
    assert "8-9  def sub(a, b)" in out
    assert "    13-14  def size(self)" in out
    assert si.query(repo, "HEAD", "find", "sub") == ["calc.py::sub  8-9  def sub(a, b)"] == si.query(repo, "HEAD", "find", "calc.py::sub")
    assert si.query(repo, "HEAD", "callers", "add") == ["calc.py::Box.size  13-14  def size(self)"]
    assert si.query(repo, "HEAD", "tests", "sub") == ["tests/test_calc.py::test_sub"]
    assert si.query(repo, "HEAD", "tests", "add") == ["(없음)"]
    assert si.query(repo, "HEAD", "outline", "nope.py") == ["(없는 파일: nope.py)"]


# ── 티켓 첫 줄 ──
@pytest.mark.parametrize("line, files, syms, new", [
    ("대상: scripts/bench/run_bench.py · git_info()", ["scripts/bench/run_bench.py"],
     [("scripts/bench/run_bench.py", "git_info")], []),
    ("대상: scripts/bench/run_bench.py · git_info()[, 새 파일: scripts/worker/route_summary.py]",
     ["scripts/bench/run_bench.py"], [("scripts/bench/run_bench.py", "git_info")], ["scripts/worker/route_summary.py"]),
    ("대상: calc.py · add(), sub(), util.py · norm()", ["calc.py", "util.py"],
     [("calc.py", "add"), ("calc.py", "sub"), ("util.py", "norm")], []),
    ("대상: calc.py · Box.size()", ["calc.py"], [("calc.py", "Box.size")], []),
    ("대상: calc.py", ["calc.py"], [], []),
    ("대상: 새 파일: pkg/new_mod.py", [], [], ["pkg/new_mod.py"]),
])
def test_parse_targets(line, files, syms, new):
    t = si.parse_targets(line + "\n여기 적지 않은 파일 · 도우미 함수는 새로 만들지 않는다.\n할 일")
    assert t == {"files": files, "symbols": syms, "new_files": new}


def test_parse_targets_needs_first_line():
    assert si.parse_targets("할 일 설명\n대상: calc.py · sub()") is None
    assert si.parse_targets("") is None


# ── 위임 전 확인 (precheck) ──
CFG = {"ctx": 65536}
LONG = "\n여기 적지 않은 파일 · 도우미 함수는 새로 만들지 않는다.\nsub(a, b) 가 a - b 를 돌려주게 고친다."


def test_precheck_symbol_span_lets_big_file_through(repo):
    # big.py 전체는 약 800 토큰 → ctx 600 의 50% 를 넘지만 대상 함수 tiny() 는 몇 토큰이다
    old = w.precheck("big.py 를 고친다. 아주 짧지 않은 설명을 붙인다.", str(repo), None, ["big.py"], "x", {"ctx": 600})
    assert any("50%" in b for b in old["blocks"])
    new = w.precheck("대상: big.py · tiny()" + LONG, str(repo), None, ["big.py"], "x", {"ctx": 600})
    assert new["blocks"] == []
    assert any("대상 함수 범위" in x for x in new["warnings"])


def test_precheck_missing_symbol_warns_not_blocks(repo):
    r = w.precheck("대상: calc.py · mul()" + LONG, str(repo), None, ["calc.py"], "x", CFG)
    assert r["blocks"] == [] and any("mul" in x and "없다" in x for x in r["warnings"])


def test_precheck_new_file_slot_is_not_missing(repo):
    t = "대상: calc.py · sub(), 새 파일: helpers.py" + LONG
    assert w.precheck(t, str(repo), None, ["calc.py", "helpers.py"], "x", CFG)["blocks"] == []
    assert w.precheck(t, str(repo), None, ["calc.py", "other.py"], "x", CFG)["blocks"] == ["기준 커밋(HEAD)에 없는 파일: other.py"]


def test_precheck_r1_new_impl_file_with_tests_only_is_not_test_writing(repo):
    t = "대상: 새 파일: helpers.py" + LONG
    r = w.precheck(t, str(repo), None, ["tests/test_calc.py"], "x", CFG)
    assert not any("테스트 작성" in x for x in r["warnings"])


def test_precheck_suggests_tests_when_no_test_cmd(repo):
    r = w.precheck("대상: calc.py · sub()" + LONG, str(repo), None, ["calc.py"], None, CFG)
    assert any("tests/test_calc.py::test_sub" in x for x in r["warnings"])


# ── 위임 뒤 범위 검사 ──
def _changed(repo):
    subprocess.run(["git", "add", "-A", "-N"], cwd=repo, check=True, capture_output=True)
    out = subprocess.run(["git", "diff", "--name-status"], cwd=repo, check=True, capture_output=True, text=True).stdout
    return [(ln.split("\t")[0][:1], ln.split("\t")[-1]) for ln in out.splitlines()]


def test_scope_check_flags_out_of_scope_new_defs_and_duplicates(repo):
    (repo / "calc.py").write_text(CALC.replace("return a + b\n\n\nclass", "return a - b\n\n\ndef strip_text(s):\n    return s\n\n\nclass"),
                                  encoding="utf-8")
    (repo / "util.py").write_text(UTIL + "\n\ndef extra():\n    return 0\n", encoding="utf-8")
    (repo / "helpers.py").write_text("def h():\n    return 1\n", encoding="utf-8")
    targets = si.parse_targets("대상: calc.py · sub()" + LONG)
    r = w.scope_of(repo, "HEAD", targets)
    ws = "\n".join(r["warnings"])
    assert "첫 줄에 없는 파일을 고쳤다: util.py" in ws
    assert "첫 줄에 없는 파일을 만들었다: helpers.py" in ws
    assert "첫 줄에 없는 새 정의: calc.py::strip_text" in ws
    assert "같은 이름이 이미 있다(중복 도우미?): calc.py::strip_text ↔ util.py::strip_text" in ws
    assert sorted(r["out_of_scope"]) == ["helpers.py", "util.py"]


def test_scope_check_clean_edit_has_no_warnings(repo):
    (repo / "calc.py").write_text(CALC.replace("def sub(a, b):\n    return a + b", "def sub(a, b):\n    return a - b"),
                                  encoding="utf-8")
    r = si.scope_check(repo, "HEAD", repo, _changed(repo), si.parse_targets("대상: calc.py · sub()" + LONG))
    assert (r["warnings"], r["new_symbols"], r["out_of_scope"], r["touched"], r["outside"]) == ([], [], [], ["calc.py::sub"], [])


def test_scope_check_without_targets_only_checks_duplicates(repo):
    (repo / "helpers.py").write_text("def strip_text(s):\n    return s\n", encoding="utf-8")
    r = si.scope_check(repo, "HEAD", repo, _changed(repo), None)
    assert r["warnings"] == ["같은 이름이 이미 있다(중복 도우미?): helpers.py::strip_text ↔ util.py::strip_text"]


# ── 대상 미리 넣기 (설정으로 끔, 30회 짝 비교 전) ──
def test_preload_block_numbers_target_lines(repo):
    t = si.parse_targets("대상: calc.py · sub(), Box.size()" + LONG)
    b = w.preload_block(str(repo), "HEAD", t, 6000)
    assert "calc.py 8-9줄 (sub)" in b and "    9|     return a + b" in b and "calc.py 13-14줄 (Box.size)" in b
    assert w.preload_block(str(repo), "HEAD", t, 1) == ""
    assert w.preload_block(str(repo), "HEAD", None, 6000) == ""
    assert w.DEFAULTS["preload_targets"] == "off"


def test_generic_short_names_are_not_duplicate_warnings(repo):
    # 12-02 재현의 오탐(route_summary.py::load ↔ plots.py::load): 짧은 일반 이름은 같아도 경고하지 않는다
    (repo / "a.py").write_text("def load(p):\n    return p\n", encoding="utf-8")
    (repo / "b.py").write_text("def load(p):\n    return p\n", encoding="utf-8")
    assert si.scope_check(repo, "HEAD", repo, _changed(repo), None)["warnings"] == []
    assert si.specific("error_type_of") and si.specific("normalize") and not si.specific("load")


# ── 12-03 함수 ID · 호출 해석 · 변경 줄 대조 · 입력 정규화 (docs/ontology-index-20261202.md 7절) ──
SHAPES = ("import os\n\n\nclass A:\n    def work(self):\n        return 1\n\n\nclass B:\n    def work(self):\n        return 2\n\n\n"
          "def helper():\n    return A().work()\n")
T_SHAPES = ("from shapes import A, B\n\n\ndef test_a():\n    assert A().work() == 1\n\n\ndef test_a_var():\n    a = A()\n"
            "    assert a.work() == 1\n\n\ndef test_b_static():\n    assert B.work(B()) == 2\n\n\ndef test_unknown(x):\n"
            "    assert x.work() == 2\n")


@pytest.fixture()
def shapes(repo):
    (repo / "shapes.py").write_text(SHAPES, encoding="utf-8")
    (repo / "tests" / "test_shapes.py").write_text(T_SHAPES, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "shapes"], cwd=repo, check=True, capture_output=True)
    return repo


def test_resolve_ids(shapes):
    idx = si.build(shapes, "HEAD")
    assert si.resolve(idx, "A.work")["id"] == "shapes.py::A.work"
    assert si.resolve(idx, "shapes.py::A.work()")["id"] == "shapes.py::A.work"
    assert si.resolve(idx, "tests/test_shapes.py::test_a")["status"] == "resolved"
    w2 = si.resolve(idx, "work")
    assert w2["status"] == "ambiguous" and w2["candidates"] == ["shapes.py::A.work", "shapes.py::B.work"]
    assert si.resolve(idx, "nope")["status"] == "missing"
    assert si.resolve_in_file(idx, "shapes.py", "work")["status"] == "ambiguous"
    assert si.resolve_in_file(idx, "shapes.py", "helper")["id"] == "shapes.py::helper"


def test_tests_of_A_work_not_listed_for_B_work(shapes):
    """A.work() 를 부르는 테스트가 B.work() 확정 목록에 뜨지 않는다. 수신 객체를 모르는 x.work() 는 둘 다 후보로만."""
    a = si.query(shapes, "HEAD", "tests", "shapes.py::A.work")
    b = si.query(shapes, "HEAD", "tests", "B.work")
    assert a == ["tests/test_shapes.py::test_a", "tests/test_shapes.py::test_a_var", "후보 tests/test_shapes.py::test_unknown"]
    assert b == ["tests/test_shapes.py::test_b_static", "후보 tests/test_shapes.py::test_unknown"]
    assert si.query(shapes, "HEAD", "tests", "A.work") == a          # 짧은 이름 · 기준 ID 가 같은 결과
    assert si.query(shapes, "HEAD", "tests", "work")[0].startswith("(판정 보류)")
    assert si.query(shapes, "HEAD", "callers", "A.work") == [
        "shapes.py::helper  14-15  def helper()", "tests/test_shapes.py::test_a  4-5  def test_a()",
        "tests/test_shapes.py::test_a_var  8-10  def test_a_var()", "후보 tests/test_shapes.py::test_unknown  17-18  def test_unknown(x)"]
    assert not any("helper" in x for x in si.query(shapes, "HEAD", "callers", "B.work"))
    assert si.query(shapes, "HEAD", "resolve", "work") == ["ambiguous work", "후보 shapes.py::A.work", "후보 shapes.py::B.work"]


def test_external_attr_calls_are_not_candidates(repo):
    (repo / "j.py").write_text("import json\n\n\ndef load_cfg(p):\n    return json.load(p)\n\n\ndef load(p):\n    return p\n",
                               encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "j"], cwd=repo, check=True, capture_output=True)
    assert si.query(repo, "HEAD", "callers", "j.py::load") == ["(없음)"]   # json.load 는 저장소 밖


def test_scope_flags_other_existing_function_in_same_file(shapes):
    """A.work() 만 위임했는데 B.work() 만 바꾸면 경고(대상 미변경도)."""
    (shapes / "shapes.py").write_text(SHAPES.replace("return 2", "return 3"), encoding="utf-8")
    r = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py · A.work()" + LONG))
    assert r["touched"] == ["shapes.py::B.work"]
    assert "첫 줄에 없는 기존 함수를 고쳤다: shapes.py::B.work" in r["warnings"]
    assert "첫 줄의 대상이 바뀌지 않았다: shapes.py::A.work" in r["warnings"]
    ok = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py · B.work()" + LONG))
    assert ok["warnings"] == []


def test_scope_ambiguous_target_is_held_and_outside_changes_marked(shapes):
    (shapes / "shapes.py").write_text("import sys\n" + SHAPES.replace("return 2", "return 3") + "\nX = 1\n", encoding="utf-8")
    r = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py · work()" + LONG))
    ws = "\n".join(r["warnings"])
    assert "판정 보류: shapes.py::B.work" in ws and r["unresolved_targets"] == ["shapes.py::work (후보 2개)"]
    assert "함수 밖 변경: shapes.py import 1줄" in ws and "함수 밖 변경: shapes.py 모듈 전역 18줄" in ws


def test_scope_deleted_lines_use_old_ast_and_parse_errors(shapes):
    (shapes / "shapes.py").write_text(SHAPES.replace("class B:\n    def work(self):\n        return 2\n\n\n", ""), encoding="utf-8")
    r = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py · A.work()" + LONG))
    assert "첫 줄에 없는 기존 함수를 지웠다: shapes.py::B.work" in r["warnings"]
    (shapes / "shapes.py").write_text(SHAPES + "def broken(:\n", encoding="utf-8")
    r = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py · A.work()" + LONG))
    assert r["parse_errors"] == ["shapes.py (변경 후)"] and any("파싱 실패" in x for x in r["warnings"])


def test_scope_whole_file_target_has_no_function_warnings(shapes):
    (shapes / "shapes.py").write_text(SHAPES.replace("return 2", "return 3"), encoding="utf-8")
    r = si.scope_check(shapes, "HEAD", shapes, _changed(shapes), si.parse_targets("대상: shapes.py" + LONG))
    assert r["warnings"] == [] and r["touched"] == ["shapes.py::B.work"]


def test_parse_ticket_relation_and_issues():
    tk = si.parse_ticket("대상: calc.py · add(), util.py · strip_text()" + LONG, ["calc.py", "notes.py"])
    assert tk["first_line"] == "ok" and tk["check_files"] == ["calc.py", "notes.py", "util.py"]
    assert tk["read_only"] == ["notes.py"] and "util.py" in tk["relation"][0]
    tk2 = si.parse_ticket("대상: · f(), calc.py · 1bad()" + LONG, [])
    assert tk2["first_line"] == "partial" and any("파일 없이" in x for x in tk2["issues"]) \
        and any("1bad" in x for x in tk2["issues"]) and tk2["targets"]["files"] == ["calc.py"]
    tk3 = si.parse_ticket("대상: a.py" + LONG, ["b.py"])
    assert any("겹치지 않는다" in x for x in tk3["relation"])
    assert si.parse_ticket("그냥 할 일", ["calc.py"])["first_line"] == "none"


def test_precheck_without_files_checks_first_line_target(repo):
    """files 없이 존재하지 않는 기존 대상을 지정하면 진단한다. 새 파일 칸은 예외."""
    r = w.precheck("대상: nope.py · f()" + LONG, str(repo), None, [], "x", CFG)
    assert r["blocks"] == ["기준 커밋(HEAD)에 없는 대상 파일(첫 줄): nope.py. 새로 만들 파일이면 '새 파일:' 칸에 적는다"]
    assert w.precheck("대상: 새 파일: nope.py" + LONG, str(repo), None, [], "x", CFG)["blocks"] == []
    big = w.precheck("대상: big.py" + LONG, str(repo), None, [], "x", {"ctx": 600})     # files 가 비어도 크기를 잰다
    assert any("50%" in b for b in big["blocks"])
    assert w.precheck("대상: big.py · tiny()" + LONG, str(repo), None, [], "x", {"ctx": 600})["blocks"] == []


def test_precheck_ambiguous_symbol_and_unchecked(shapes):
    r = w.precheck("대상: shapes.py · work()" + LONG, str(shapes), None, ["shapes.py"], "x", CFG)
    assert any("여럿이다" in x and "A.work" in x for x in r["warnings"]) and r["blocks"] == []
    none = w.precheck("shapes.py 의 work 를 고친다. 설명을 충분히 붙인다.", str(shapes), None, ["shapes.py"], "x", CFG)
    assert none["unchecked"] and "첫 줄" in none["unchecked"][0]
    remote = w.precheck("대상: shapes.py · A.work()" + LONG, "https://example.invalid/r.git", None, [], "x", CFG)
    assert remote["blocks"] == [] and any("원격" in x for x in remote["unchecked"])


def test_precheck_test_hint_uses_resolved_ids(shapes):
    r = w.precheck("대상: shapes.py · B.work()" + LONG, str(shapes), None, ["shapes.py"], None, CFG)
    hint = [x for x in r["warnings"] if "test_cmd" in x][0]
    assert "tests/test_shapes.py::test_b_static" in hint and "test_a_var" not in hint and "후보" in hint


def test_cli_find_and_tests_by_id(shapes):
    cli = ROOT / "scripts" / "worker" / "symbol_index.py"

    def run(*a):
        return subprocess.run([sys.executable, "-I", str(cli), "--repo", str(shapes), "--ref", "HEAD", *a],
                              capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    assert run("tests", "shapes.py::A.work") == run("tests", "A.work") == \
        ["tests/test_shapes.py::test_a", "tests/test_shapes.py::test_a_var", "후보 tests/test_shapes.py::test_unknown"]
    assert "tests/test_shapes.py::test_a" not in run("tests", "shapes.py::B.work")
