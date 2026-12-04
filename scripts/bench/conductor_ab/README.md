# 지휘자 A/B 실행기 (12-04, `docs/conductor-index-ab-20261203.md` 6절)

12-04 에 실제로 돌린 파일을 그대로 남긴다(경로는 그때 환경 기준).

| 파일 | 어디서 | 하는 일 |
| --- | --- | --- |
| `run_ab.sh` | 노트북 Git Bash | 과제마다 ABBA(D0 D1 D1 D0 D0 D1)로 `claude -p` 를 돌리고 diff 를 본체로 보내 채점한다. 같은 폴더에 `packaging.bundle`(본체 `work/x4/bundles`)과 `prompts/<과제>.md`(본체 `configs/eval/x3-packaging/<과제>/prompt.md`, 숨은 테스트 · 참조 패치는 가져오지 않는다), 빈 `out/` · `runs/` 가 있어야 한다 |
| `note_d0.md` · `note_d1.md` | 노트북 | 과제 지시 뒤에 붙는 환경 안내. D0 = 혼자, D1 = 구현은 워커에 위임 |
| `mcp.json` · `mcp_none.json` | 노트북 | D1 = ssh 로 본체 `C:/strata-ab/mcp.cmd`, D0 = MCP 없음 |
| `prep.cmd` | 본체 `C:\strata-ab` | 회차마다 워커용 본체 사본(고정 커밋)을 새로 만든다 |
| `mcp.cmd` | 본체 `C:\strata-ab` | 키를 파일에서 읽어 `exp/batch-near` 작업 트리의 MCP 서버를 띄운다(값은 출력하지 않음) |
| `post.py` | 본체 `C:\strata-ab` | `conductor_usage.summarize` 요약 · 저장소 밖 접근 검사 · `x4_grade.py` 채점 → `conductor-ab.tsv` |

```text
bash run_ab.sh claude-sonnet-5-5 version_bump dg_group_names marker_extras tags_platform_filter metadata_extra_dupes specifier_bounds
```

환경 변수 `REPS="1 2 3"`(기본) · `ARMS="D1"`(조건 하나만) · `DRY=1`(준비만). 본체 GPU 를 쓰므로 critconn 세션과 합의한 뒤에 돌린다.
