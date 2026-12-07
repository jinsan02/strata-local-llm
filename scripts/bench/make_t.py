"""T 세트(테스트 작성 6과제, H13 측정용) 만들기 — docs/h13-plan-20261207.md 4절.
과제마다: 기존 테스트에서 대상 함수를 다루는 테스트를 지우는 setup 패치(베끼기 방지), 동작만 바꾸는 돌연변이 패치,
prompt.md · task.json · 참조 테스트(private/ref_test.py)를 configs/eval/t-set/<과제>/ 에 쓴다.
돌연변이의 old 문자열은 파일 안에서 정확히 한 번만 나와야 한다(아니면 멈춘다).

    python scripts/bench/make_t.py            # 전부 다시 만든다
"""
from __future__ import annotations

import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "configs" / "eval" / "t-set"
SPEC_DIR = ROOT / "configs" / "eval" / "t-set-src"   # 참조 테스트 원본(과제 이름.py)
WORK = ROOT / "work" / "t-make"
REPOS = {"packaging": ("C:/strata-lab/work/packaging-src", "6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc"),
         "flask": ("C:/strata-lab/work/swe/pallets__flask-5014-src", "7ee9ceb71e868944a46e1ff00b506772a53a4f1d")}
NL = "\n"

PROMPT = """`{target}` 의 지금 동작을 고정하는 테스트를 새 파일 `{test_file}` 에 써라.

- pytest 테스트 함수로 쓰고, **지금 코드에서 모두 통과**해야 한다. 나중에 누가 이 코드를 잘못 고치면 실패해서 알려 주는 것이 목적이다.
- 대상의 문서와 구현(부르는 코드까지)을 읽고 다음을 다뤄라: {cover}.
- 소스 파일과 기존 테스트 파일은 고치지 마라. 새 테스트 파일 하나만 만든다.
"""

U = "src/packaging/utils.py"
V = "src/packaging/version.py"
C = "src/flask/config.py"
G = "src/flask/json/tag.py"

TASKS = [
    {"task": "t1_canonicalize_name", "repo": "packaging", "src": U,
     "target": "packaging.utils.canonicalize_name` 와 `packaging.utils.is_normalized_name",
     "cover": "대소문자 · `_` · `.` · 연속 구분자 정규화, `validate` 옵션과 잘못된 이름, 정규화된 이름 판정(대문자 · 앞뒤 하이픈 · 연속 하이픈 포함)",
     "remove": {"tests/test_utils.py": ["canonicalize_name", "is_normalized_name"]},
     "regress": ["tests/test_utils.py"],
     "mutants": [
         ("m01_no_lower", 'value = name.lower().replace("_", "-").replace(".", "-")', 'value = name.replace("_", "-").replace(".", "-")'),
         ("m02_keep_underscore", 'value = name.lower().replace("_", "-").replace(".", "-")', 'value = name.lower().replace(".", "-")'),
         ("m03_keep_dot", 'value = name.lower().replace("_", "-").replace(".", "-")', 'value = name.lower().replace("_", "-")'),
         ("m04_no_condense", '    while "--" in value:', '    while False and "--" in value:'),
         ("m05_validate_ignored", "    if validate and not _validate_regex.fullmatch(name):", "    if False and not _validate_regex.fullmatch(name):"),
         ("m06_validate_default_on", "def canonicalize_name(name: str, *, validate: bool = False)", "def canonicalize_name(name: str, *, validate: bool = True)"),
         ("m07_normalized_prefix_match", "    return _normalized_regex.fullmatch(name) is not None", "    return _normalized_regex.match(name) is not None"),
         ("m08_normalized_ignorecase", '_normalized_regex = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.ASCII)', '_normalized_regex = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*", re.ASCII | re.IGNORECASE)'),
         ("m09_validate_trailing_sep", 'r"[a-z0-9]|[a-z0-9][a-z0-9._-]*[a-z0-9]", re.IGNORECASE | re.ASCII', 'r"[a-z0-9]|[a-z0-9][a-z0-9._-]*", re.IGNORECASE | re.ASCII'),
     ]},
    {"task": "t2_parse_sdist_filename", "repo": "packaging", "src": U,
     "target": "packaging.utils.parse_sdist_filename",
     "cover": "`.tar.gz` · `.zip` 확장자와 그 밖의 확장자, 이름에 하이픈이 든 경우, 이름 정규화, 버전 파싱(로컬 버전 포함), 하이픈 없음 · 빈 이름 · 잘못된 버전일 때의 예외 종류",
     "remove": {"tests/test_utils.py": ["parse_sdist_filename", "InvalidSdistFilename"]},
     "regress": ["tests/test_utils.py"],
     "mutants": [
         ("m01_no_zip", '    elif filename.endswith(".zip"):', "    elif False:"),
         ("m02_tar_stem", '        file_stem = filename[: -len(".tar.gz")]', '        file_stem = filename[: -len(".gz")]'),
         ("m03_first_dash", '    name_part, sep, version_part = file_stem.rpartition("-")\n    if not sep:\n        raise InvalidSdistFilename(f"Invalid sdist',
          '    name_part, sep, version_part = file_stem.partition("-")\n    if not sep:\n        raise InvalidSdistFilename(f"Invalid sdist'),
         ("m04_empty_name_ok", '    if not name_part:\n        raise InvalidSdistFilename(\n            f"Invalid sdist filename (empty project name)',
          '    if False:\n        raise InvalidSdistFilename(\n            f"Invalid sdist filename (empty project name)'),
         ("m05_no_canonical", '    name = canonicalize_name(name_part)\n\n    try:\n        version = Version(version_part)\n    except InvalidVersion as e:\n        raise InvalidSdistFilename(',
          '    name = name_part\n\n    try:\n        version = Version(version_part)\n    except InvalidVersion as e:\n        raise InvalidSdistFilename('),
         ("m06_raw_invalid_version", '        raise InvalidSdistFilename(\n            f"Invalid sdist filename (invalid version): {filename!r}"\n        ) from e',
          '        raise'),
         ("m07_drop_local", '        version = Version(version_part)\n    except InvalidVersion as e:\n        raise InvalidSdistFilename(',
          '        version = Version(version_part.split("+")[0])\n    except InvalidVersion as e:\n        raise InvalidSdistFilename('),
         ("m08_tgz_only", '    if filename.endswith(".tar.gz"):\n        file_stem', '    if filename.endswith(".tgz"):\n        file_stem'),
     ]},
    {"task": "t3_version_properties", "repo": "packaging", "src": V,
     "target": "packaging.version.Version` 의 속성 `public` · `base_version` · `local` · `is_prerelease` · `is_postrelease` · `is_devrelease` · `major` · `minor` · `micro",
     "cover": "각 속성의 값과 참/거짓(에포크 · 프리릴리스 · 포스트 · dev · 로컬이 붙은 버전, 0 번호(`post0` · `dev0`), 릴리스 길이가 1 · 2 · 3 이상인 버전)",
     "remove": {"tests/test_version.py": ["test_version_public", "test_version_base_version", "test_version_is_prerelease",
                                          "test_version_is_postrelease", "test_version_is_devrelease", "test_major_version",
                                          "test_minor_version", "test_micro_version", "test_version_local"]},
     "remove_by": "name",
     "regress": ["tests/test_version.py"],
     "mutants": [
         ("m01_public_keeps_local", '        return str(self).split("+", 1)[0]', "        return str(self)"),
         ("m02_base_no_epoch", '        return f"{self._epoch}!{release_segment}" if self._epoch else release_segment', "        return release_segment"),
         ("m03_pre_ignores_dev", "        return self._dev is not None or self._pre is not None", "        return self._pre is not None"),
         ("m04_pre_ignores_pre", "        return self._dev is not None or self._pre is not None", "        return self._dev is not None"),
         ("m05_post0_not_post", "        return self.post is not None", "        return bool(self.post)"),
         ("m06_dev0_not_dev", "        return self.dev is not None", "        return bool(self.dev)"),
         ("m07_micro_off_by_one", "        return self.release[2] if len(self.release) >= 3 else 0", "        return self.release[2] if len(self.release) > 3 else 0"),
         ("m08_major_last", "        return self.release[0] if len(self.release) >= 1 else 0", "        return self.release[-1] if len(self.release) >= 1 else 0"),
         ("m09_local_dash", '            return ".".join(str(x) for x in self._local)', '            return "-".join(str(x) for x in self._local)'),
     ]},
    {"task": "t4_config_namespace", "repo": "flask", "src": C,
     "target": "flask.config.Config.get_namespace` 와 `flask.config.Config.from_mapping",
     "cover": "접두사로 고르기(다른 위치에 접두사가 든 키는 제외), `lowercase` · `trim_namespace` 옵션과 기본값, `from_mapping` 의 대문자 키만 받기 · 키워드 인자 · 반환값",
     "remove": {"tests/test_config.py": ["get_namespace", "from_mapping"]},
     "regress": ["tests/test_config.py"],
     "mutants": [
         ("m01_contains_not_prefix", "            if not k.startswith(namespace):", "            if namespace not in k:"),
         ("m02_trim_inverted", "            if trim_namespace:\n                key = k[len(namespace) :]", "            if not trim_namespace:\n                key = k[len(namespace) :]"),
         ("m03_trim_off_by_one", "                key = k[len(namespace) :]", "                key = k[len(namespace) - 1 :]"),
         ("m04_upper", "                key = key.lower()", "                key = key.upper()"),
         ("m05_default_no_lower", "        self, namespace: str, lowercase: bool = True, trim_namespace: bool = True", "        self, namespace: str, lowercase: bool = False, trim_namespace: bool = True"),
         ("m06_default_no_trim", "        self, namespace: str, lowercase: bool = True, trim_namespace: bool = True", "        self, namespace: str, lowercase: bool = True, trim_namespace: bool = False"),
         ("m07_mapping_lower_keys", "            if key.isupper():\n                self[key] = value\n        return True", "            if key.isupper() or key.islower():\n                self[key] = value\n        return True"),
         ("m08_mapping_no_kwargs", "        mappings.update(kwargs)", "        mappings.update({})"),
     ]},
    {"task": "t5_config_prefixed_env", "repo": "flask", "src": C,
     "target": "flask.config.Config.from_prefixed_env",
     "cover": "접두사와 `_` 구분, 다른 접두사, 값 해석(JSON 숫자 · 불 · 목록 · 객체, 해석 실패 시 문자열), 사용자 `loads` 함수와 그 함수가 예외를 낼 때, `__` 로 중첩 키 만들기(중간 dict 생성 · 기존 dict 유지), 키 처리 순서(`sorted`). 환경 변수는 `monkeypatch` 로 바꿔라",
     "remove": {"tests/test_config.py": ["from_prefixed_env"]},
     "regress": ["tests/test_config.py"],
     "mutants": [
         ("m01_prefix_no_underscore", '        prefix = f"{prefix}_"', '        prefix = f"{prefix}"'),
         ("m02_no_loads", "                value = loads(value)", "                value = str(value)"),
         ("m03_reverse_order", "        for key in sorted(os.environ):", "        for key in sorted(os.environ, reverse=True):"),
         ("m04_split_single", '            *parts, tail = key.split("__")', '            *parts, tail = key.split("_")'),
         ("m05_reset_intermediate", "                if part not in current:", "                if True:"),
         ("m06_keep_underscore", "            key = key[len_prefix:]", "            key = key[len_prefix - 1 :]"),
         ("m07_default_prefix", '        self, prefix: str = "FLASK", *, loads', '        self, prefix: str = "APP", *, loads'),
         ("m08_narrow_except", "            except Exception:\n                # Keep the value as a string if loading failed.", "            except ValueError:\n                # Keep the value as a string if loading failed."),
     ]},
    {"task": "t6_json_tag", "repo": "flask", "src": G,
     "target": "flask.json.tag.TaggedJSONSerializer",
     "cover": "`dumps` 의 정확한 문자열(구분자 · 태그 키)과 `loads` 왕복: dict(태그 키와 겹치는 1개짜리 dict 포함) · tuple · list · bytes · `Markup` · `UUID` · `datetime`, 결과의 형(type), `register` 의 `force` · `index`",
     "remove": {"tests/test_json_tag.py": "*"},
     "regress": ["tests/test_session_interface.py", "tests/test_reqctx.py"],   # test_json.py 는 이 환경에서 원래 1개 실패(DeprecationWarning)
     "mutants": [
         ("m01_tuple_as_list", "        return tuple(value)", "        return list(value)"),
         ("m02_bytes_latin1", '        return b64encode(value).decode("ascii")', '        return value.decode("latin-1")'),
         ("m03_dict_keep_suffix", "        return {key[:-2]: value[key]}", "        return {key: value[key]}"),
         ("m04_tagdict_any_key", "            and len(value) == 1\n            and next(iter(value)) in self.serializer.tags\n", "            and len(value) == 1\n"),
         ("m05_datetime_iso", "        return http_date(value)", "        return value.isoformat()"),
         ("m06_markup_plain", "        return Markup(value)", "        return str(value)"),
         ("m07_dumps_spaces", '        return dumps(self.tag(value), separators=(",", ":"))', "        return dumps(self.tag(value))"),
         ("m08_force_ignored", "            if not force and key in self.tags:", "            if key in self.tags:"),
         ("m09_index_ignored", "            self.order.insert(index, tag)", "            self.order.append(tag)"),
         ("m10_uuid_str", "        return value.hex", "        return str(value)"),
     ]},
]


def rmtree(p):
    """git 객체 파일은 읽기 전용이라 shutil.rmtree 가 막힌다(Windows)."""
    subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(p)], capture_output=True)


def git(root, *a, check=True):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, encoding="utf-8", check=check).stdout


def clone(name, repo):
    d = WORK / name
    if d.exists():
        rmtree(d)
    src, commit = REPOS[repo]
    subprocess.run(["git", "clone", "-q", "--no-checkout", src, str(d)], check=True)
    git(d, "config", "core.autocrlf", "false")
    git(d, "checkout", "-q", commit)
    return d


def remove_tests(text: str, keys, by_name: bool) -> tuple[str, list[str]]:
    """keys 를 이름(by_name) 또는 본문에 언급하는 test 함수(클래스 안 포함)를 데코레이터째 지운다. 빈 클래스는 클래스째."""
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    drop: list[tuple[int, int, str]] = []

    def hit(fn) -> bool:
        if not fn.name.startswith("test"):
            return False
        if by_name:
            return fn.name in keys
        seg = "".join(lines[fn.lineno - 1:fn.end_lineno])
        return any(k in seg for k in keys)

    def span(n):
        start = min([d.lineno for d in getattr(n, "decorator_list", [])] + [n.lineno])
        return start, n.end_lineno

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and hit(node):
            drop.append((*span(node), node.name))
        elif isinstance(node, ast.ClassDef):
            meths = [m for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
            gone = [m for m in meths if hit(m)]
            if gone and len(gone) == len(meths) and all(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Expr, ast.Assign)) for m in node.body):
                drop.append((*span(node), node.name))
            else:
                drop.extend((*span(m), f"{node.name}.{m.name}") for m in gone)
    for s, e, _ in sorted(drop, reverse=True):
        del lines[s - 1:e]
    return "".join(lines), [n for _, _, n in sorted(drop)]


def put(task, rel, text):
    p = OUT / task / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline=NL)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    report = {}
    for t in TASKS:
        name, repo, src = t["task"], t["repo"], t["src"]
        d = clone(name, repo)
        removed = {}
        for tf, keys in t["remove"].items():
            p = d / tf
            if keys == "*":
                p.unlink()
                removed[tf] = ["(파일 전체)"]
                continue
            new, names = remove_tests(p.read_text(encoding="utf-8"), keys, t.get("remove_by") == "name")
            if not names:
                raise SystemExit(f"{name}: {tf} 에서 지울 테스트가 없다")
            p.write_text(new, encoding="utf-8", newline=NL)
            removed[tf] = names
        setup = git(d, "diff")
        git(d, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qam", "setup")
        put(name, "private/setup.patch", setup)
        base = (d / src).read_text(encoding="utf-8")
        for mname, old, new in t["mutants"]:
            n = base.count(old)
            if n != 1:
                raise SystemExit(f"{name} {mname}: old 가 {n}번 나온다")
            (d / src).write_text(base.replace(old, new), encoding="utf-8", newline=NL)
            put(name, f"private/mutants/{mname}.patch", git(d, "diff"))
            (d / src).write_text(base, encoding="utf-8", newline=NL)
        test_file = f"tests/test_{name}.py"
        put(name, "prompt.md", PROMPT.format(target=t["target"], test_file=test_file, cover=t["cover"]))
        k = len(t["mutants"])
        cfg = {"task": name, "type": "T 테스트 쓰기(돌연변이 채점)", "repo": repo, "grade": "mutants",
               "setup_patch": "private/setup.patch", "test_file": test_file, "write_allow": [test_file],
               "kill_min": -(-7 * k // 10), "required_files": [src], "regress": t["regress"], "ref_test": "private/ref_test.py"}
        put(name, "task.json", json.dumps(cfg, ensure_ascii=False, indent=1) + NL)
        ref = SPEC_DIR / f"{name}.py"
        if ref.is_file():
            put(name, "private/ref_test.py", ref.read_text(encoding="utf-8"))
        report[name] = {"removed": removed, "mutants": k, "kill_min": cfg["kill_min"], "ref": ref.is_file()}
        rmtree(d)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
