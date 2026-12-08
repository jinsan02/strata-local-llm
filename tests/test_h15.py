"""H15 (12-08): 플레이북 주입 — 길이 상한 · 평가 세트 누출 검사 · 주입 블록. 서버 · GPU 없음."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "bench"))
import run_x3 as X  # noqa: E402

GOOD = "- 고치기 전에 실패를 재현하는 테스트를 먼저 돌려 본다.\n- 고친 뒤 관련 테스트 파일 전체를 다시 돌린다."


def test_load_ok_and_sha(tmp_path):
    f = tmp_path / "pb.md"
    f.write_text(GOOD + "\n\n", encoding="utf-8")
    pb = X.load_playbook(f, terms=set())
    assert pb["text"] == GOOD and pb["chars"] == len(GOOD) and len(pb["sha256"]) == 64


def test_too_long_or_empty_refused(tmp_path):
    f = tmp_path / "pb.md"
    f.write_text("가" * (X.PLAYBOOK_MAX_CHARS + 1), encoding="utf-8")
    with pytest.raises(SystemExit, match="상한"):
        X.load_playbook(f, terms=set())
    f.write_text("  \n", encoding="utf-8")
    with pytest.raises(SystemExit, match="비었다"):
        X.load_playbook(f, terms=set())


def test_leak_word_boundary():
    terms = {"t1_canonicalize_name", "test_bump_minor"}
    assert X.playbook_leaks("t1_canonicalize_name 처럼", terms) == ["t1_canonicalize_name"]
    assert X.playbook_leaks("see test_bump_minor.", terms) == ["test_bump_minor"]
    assert X.playbook_leaks("test_bump_minor_extra · xt1_canonicalize_name", terms) == []


def test_eval_terms_cover_all_sets():
    terms = X.eval_leak_terms()
    assert {"y1_version_postdev_order", "t6_json_tag"} <= terms
    assert any(t.startswith("test_") for t in terms)
    assert not any(t.startswith("__") for t in terms)


def test_real_eval_name_refused(tmp_path):
    f = tmp_path / "pb.md"
    f.write_text(GOOD + "\n- y3_tests_canonicalize_version 과제는 ...", encoding="utf-8")
    with pytest.raises(SystemExit, match="누출"):
        X.load_playbook(f)
    f.write_text(GOOD, encoding="utf-8")
    assert X.load_playbook(f)["chars"] == len(GOOD)


def test_block_off_is_empty():
    assert X.playbook_block(None) == ""
    blk = X.playbook_block({"text": GOOD})
    assert blk.startswith("### 작업 지침") and blk.endswith(GOOD + "\n\n")
