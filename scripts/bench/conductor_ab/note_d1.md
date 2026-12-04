

---
작업 환경:
- 너는 pypa/packaging 저장소(현재 폴더, 고정 커밋)에서 위 작업을 지휘한다. 이 환경에서는 테스트를 직접 돌릴 수 없다.
- **구현은 본체(desktop-5070)의 로컬 코딩 워커에 맡긴다** — MCP 도구 `delegate_code_task`. 너는 필요한 만큼 코드를 살펴 티켓을 쓰고(나눠도 된다), 워커 결과를 검토해 이 폴더에 반영한다. 직접 편집은 워커가 같은 티켓에서 두 번 실패했을 때만 한다. 코드 위치 · 호출 관계는 `code_index` 로도 찾을 수 있다.
- 워커는 본체 사본 `__M__`(이 폴더와 같은 커밋)에서 새 작업 트리를 만들어 고치고, diff 와 테스트 결과를 돌려준다. `repo` 인자와 `code_index` 의 `repo` 는 반드시 `__M__` 를 쓴다.
- 워커 테스트 명령(test_cmd) 형식: `set PYTHONPATH=src&& C:\ProgramData\anaconda3\envs\x3_packaging\python.exe -m pytest -q -p no:cacheprovider -o addopts= tests/<파일>`
- 워커가 돌려준 diff 는 이 폴더에 반영한다: Write 도구로 이 폴더의 `_worker/1.patch`(두 번째부터 `2.patch`, `3.patch` …)에 저장한 뒤, Bash 로 `git apply _worker/1.patch` 한 명령만 실행한다(`cd` · `&&` 를 붙이면 막힌다). 이 폴더 밖이나 `.git/` 에 저장한 파일은 쓸 수 없다. `_worker/` 는 채점에서 뺀다.
- 테스트 파일은 고치지 마라. 이 폴더와 `__M__` 밖의 파일(본체의 다른 경로 포함)은 보지 마라. 인터넷은 쓰지 않는다.
- 끝났을 때 이 폴더의 작업 트리에 최종 변경이 남아 있어야 한다. 커밋은 하지 않는다.
