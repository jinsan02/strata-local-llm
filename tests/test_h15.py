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


# ── 12-10 TF-GRPO 경험 목록 (train_h15.Lib) ──
import train_h15 as T  # noqa: E402


def _lib(tmp_path):
    lib = T.Lib(tmp_path / "state.json")
    lib.train_terms = {"h15_t03_from_dict"}
    return lib


def test_lib_add_modify_delete(tmp_path):
    lib = _lib(tmp_path)
    done, rej = lib.apply([{"op": "add", "text": "실패 로그의 첫 오류 줄을 읽은 뒤에 그 줄이 가리키는 함수부터 고친다."}], "x")
    assert done == ["add E01"] and rej == []
    done, _ = lib.apply([{"op": "modify", "id": "E01", "text": "기대값이 다르면 테스트가 아니라 구현의 분기 조건을 고친다."},
                         {"op": "add", "text": "편집한 뒤에는 바뀐 함수만 다시 읽어 들여쓰기와 반환값을 본다."}], "y")
    assert done == ["modify E01", "add E02"] and lib.items[0]["text"].startswith("기대값")
    done, _ = lib.apply([{"op": "delete", "id": "E01"}, {"op": "add", "text": "과제가 요구한 파일을 모두 고쳤는지 끝내기 전에 목록으로 센다."}], "z")
    assert done == ["delete E01", "add E03"] and [i["id"] for i in lib.items] == ["E02", "E03"]
    assert lib.render().count("\n") == 1


def test_lib_rejects(tmp_path):
    lib = _lib(tmp_path)
    _, rej = lib.apply([{"op": "add", "text": "새 파일은 전용 생성 도구로 만든다."},          # ACE P001 꼴
                        {"op": "add", "text": "create_file 로 테스트 파일을 만든다."},
                        {"op": "add", "text": "h15_t03_from_dict 처럼 하면 된다."}], "x")
    assert [r.split(":")[0] for r in rej] == ["이름 없는 도구", "식별자 create_file", "학습 과제 이름"]
    done, rej = lib.apply([{"op": "add", "text": "새 테스트 파일은 edit_file 에 old_string 을 빈 문자열로 줘서 만든다."}], "x")
    assert done == ["add E01"] and rej == []
    _, rej = lib.apply([{"op": "add", "text": "새 테스트 파일은 edit_file 에 old_string 을 빈 문자열로 줘서 만든다!"}], "x")
    assert rej[0].startswith("중복 E01")
    _, rej = lib.apply([{"op": "add", "text": "가" * (T.TFG_ITEM_MAX + 1)}, {"op": "rename"}], "x")
    assert rej[0].startswith("길이") and rej[1].startswith("모름")


def test_lib_cap_and_ops_limit(tmp_path):
    lib = _lib(tmp_path)
    for k in range(T.TFG_MAX_ITEMS):
        lib.items.append({"id": f"E{k + 1:02d}", "text": f"규칙 {k} " + "가나다라마바사"[k % 7] * (k + 3), "helpful": 0, "harmful": 0})
    _, rej = lib.apply([{"op": "add", "text": "끝내기 전에 요구 항목을 하나씩 대조한다."}], "x")
    assert rej[0].startswith("개수 상한")
    done, _ = lib.apply([{"op": "delete", "id": "E01"}, {"op": "add", "text": "끝내기 전에 요구 항목을 하나씩 대조한다."},
                         {"op": "delete", "id": "E02"}, {"op": "delete", "id": "E03"}], "x")
    assert done == ["delete E01", "delete E02", "add E13"]       # 앞의 3개만 적용, 삭제 먼저


def test_is_mixed_and_tasks():
    assert T.is_mixed([{"pass": True}, {"pass": False}]) and not T.is_mixed([{"pass": True}] * 4)
    assert len(T.TFG_TASKS) == 8 and len(set(T.TFG_TASKS)) == 8
    split = T.split()
    assert set(T.TFG_TASKS) <= set(split["feedback"])
    assert T.TFG_G * len(T.TFG_TASKS) == 32


def test_tfgrpo_flow_and_resume(tmp_path, monkeypatch):
    calls = {"roll": 0, "llm": 0}

    def fake_rollout(task, rep, prefix, playbook):
        calls["roll"] += 1
        ok = rep % 2 == 1 if task == T.TFG_TASKS[0] else True        # 첫 과제만 섞임
        return {"task": task, "rep": rep, "pass": ok, "error_type": "pass" if ok else "test_fail", "wall_s": 1, "tools": [], "grade": {}}

    def fake_llm(system, user, max_tokens=0):
        calls["llm"] += 1
        assert "list_files" in system and "### 시도들" in user
        return '{"difference": "실패한 시도는 편집 없이 끝냈다", "ops": [{"op": "add", "text": "읽기를 세 번 했으면 그다음 턴에는 편집을 시작한다."}]}'

    monkeypatch.setattr(T, "rollout", fake_rollout)
    monkeypatch.setattr(T, "llm", fake_llm)
    monkeypatch.setattr(T.X, "load_playbook", lambda p, terms=None: {"chars": 0})
    a = type("A", (), {"out": str(tmp_path / "tfg"), "prefix": "h15tfg", "resume": False})()
    T.tfgrpo(a)
    assert calls == {"roll": 32, "llm": 1}
    assert (tmp_path / "tfg" / "playbook.md").read_text(encoding="utf-8").startswith("- 읽기를 세 번")
    a.resume = True
    T.tfgrpo(a)                                    # 다 끝난 상태에서 이어 가면 아무것도 다시 하지 않는다
    assert calls == {"roll": 32, "llm": 1}
    a.resume = False
    with pytest.raises(SystemExit, match="resume"):
        T.tfgrpo(a)
