# 트러블슈팅 기록

연구·실험 중 생긴 문제를 한 건씩 남깁니다. 해결 방향은 사용자와 토의해서 정하고, 정해지기 전에는 상태를 `토의 필요`로 둡니다.
수치 결과는 원장(`experiments/LEDGER.tsv`), 결정은 `STATE.md`에 둡니다. 여기에는 **무엇이 왜 잘못됐고 어떻게 고쳤는지**만 씁니다.

상태: `토의 필요` · `조치 중` · `해결` · `보류`

## 목록

| # | 날짜 | 제목 | 영역 | 상태 |
| --- | --- | --- | --- | --- |
| T-033 | 12-08 | 서버 기동 중 블루스크린 0xD1 (NVIDIA 드라이버 nvlddmkm) → X3 측정이 시작 전에 끊김 | infra · env | 조치 중 (12-10 드라이버 621.47 · Windows 업데이트 뒤 12시간 체인 재발 없음, 감시) |
| T-032 | 11-26 | 읽기 전용 위임에서 워커가 최종 본문 없이 끝나 summary 가 빔 (2회) | worker | 보류 (티켓 문구로 대응, 코드 그대로) |
| T-031 | 11-26 | 배치 실행기가 diff 를 CRLF 로 저장해 git apply 가 모두 실패 | worker | 해결 (newline="", b2f8e47) |
| T-030 | 11-26 | selftest_y 3단계(Y6 flask)가 원본 폴더 없음으로 멈춤 | eval | 보류 (본체 정리 때 지운 것으로 보임) |
| T-029 | 11-25 | 채점기 run_pytest 가 UTF-8 아닌 pytest 출력에서 죽어 실행 1회 유실 | eval | 해결 (errors=replace, 같은 seed 재실행) |
| T-026 | 11-24 | `claude-desk.ps1 -p` 의 `-p` 가 다른 매개변수에 묶임 | infra | 해결 (param 블록 없이 직접 파싱) |
| T-025 | 11-24 | 모델 셸이 인터넷에서 원본 저장소를 받음 (x4b dg r2) | eval · infra | 해결 (python -c 제외 · 프록시 · audit), 원시 소켓은 미차단 |
| T-024 | 11-24 | 서버 재기동 때 새 서버가 바로 죽음: 이전 서버가 로그 파일을 잡음 | infra | 해결 (strata-up 이 먼저 내림) |
| T-023 | 11-24 | X4 클라이언트 출력의 한국어가 깨짐 (콘솔 cp949) | infra | 해결 (UTF-8 콘솔 · stream-json) |
| T-022 | 11-24 | X4 일괄 15건이 2초 만에 모두 중단 (stderr → ErrorRecord) | infra | 해결 (과제마다 자식 프로세스) |
| T-021 | 11-24 | Claude Code `CLAUDE_CODE_SIMPLE` 이 도구를 Bash · Read · Edit 로 줄임 → X4 A 는 Read · Edit 만 | eval | 해결 (본체에서 Bash 허용), 노트북 SIMPLE 끈 조건은 보류 |
| T-020 | 11-23 | flask 최신 커밋이 SWE 환경(Werkzeug 2.3.7)과 안 맞음 | eval | 해결 (SWE 기준 커밋 7ee9ceb) |
| T-019 | 11-19 | 노트북 절전 중 감시 · 알림이 멈춤 | infra | 해결 (깨어 있기 요청 · 보고 시각 전제) |
| T-018 | 11-19 | 커밋 훅: 본문 없이 트레일러만 있으면 거부 | infra | 해결 (본문 한 줄) |
| T-017 | 11-19 | 외부 채점에서 PYTHONPATH=src 누락 → 설치본 import, 기본값 점수 | eval | 해결 (채점은 run_x3.run_pytest 만) |
| T-016 | 11-18 | 워커 보완 시도에서 옛 `.pyc` 가 고친 소스를 가림 | eval | 해결 (`PYTHONDONTWRITEBYTECODE=1`) |
| T-015 | 11-18 | `powershell -File` 로 적어 둔 스크립트가 실행 정책에 막힘 | infra | 해결 (문서 명령 수정) |
| T-014 | 11-19 | X3 preload 보완 요청에 비공개 테스트 실패 로그가 들어감 | eval | 해결 (공개 로그만, 7행 정정 기록) |
| T-013 | 11-18 | 같은 세션 후속 턴의 캐시 재사용이 0 (매 턴 전체 다시 읽음) | engine · eval | 하네스 우회 확인 (H2a: 재읽기 −83%, 품질 같음). 엔진 원인 확정(11-19): q36 은 정확히 이어질 때만 재사용, 옵션 없음 → E1 후보 · **11-22 E1 턴 체크포인트 패치 작성, 검증 전** |
| T-012 | 11-18 | ssh 세션이 끝나면 그 세션에서 띄운 서버 · 측정이 같이 꺼짐 | infra | 해결 (WMI 밤 체인) |
| T-011 | 11-18 | 탐색(navigate) 모드 5건 중 4건이 없는 'SEARCH' 도구를 텍스트로 호출하고 끝남 | eval | 해결 (C안, 재측정 4/5) |
| T-010 | 11-18 | X3 파일럿 1차: 채점 파서가 정답을 0점 처리 + 원장 6행 유실 | eval · infra | 해결 (재측정) |
| T-009 | 11-18 | 원장 kv 열이 실제(FP32)와 다른 int8 로 기록됨 | bench | 해결 (정정 기록) |
| T-008 | 11-18 | 긴 입력에서 코드에 `]]` 문법 오류 | eval · quant | 토의 필요 |
| T-007 | 11-18 | 출력 예산이 사실상 thinking 상한 (answer_room) | engine · eval | 조치 중 — (b) 방향 (B1 검증) |
| T-006 | 11-18 | 채점기가 테스트 전체 수를 1 로 셈 (2회) | eval | 해결 |
| T-005 | 11-18 | 커밋 거부 뒤 staged 파일이 다음 커밋에 섞임 | infra | 해결 (재발 방지 적용) |
| T-004 | 11-18 | MTP 초안 시도 0/0 | engine | 해결 (진단) · 운영 선택은 Q11 |
| T-003 | 11-18 | 32K 에서 RAM 여유 약 0.7GB | env | 보류 (X2 에서 관찰, Q9) |
| T-002 | 11-18 | VS Build Tools 가 `C:\Program` 에 설치됨 | env | 해결 |
| T-001 | 11-18 | conda 기본 채널 이용약관으로 환경 생성 실패 | env | 해결 |

## 양식 (새 항목은 목록 맨 위와 아래 본문 맨 위에 추가)

```
## T-NNN 제목
- 날짜 · 단계 · 영역:
- 상태:
### 발생 로그
(오류 메시지·명령·출력 원문, 관련 run_id·커밋)
### 상황 분석
(원인 가설 → 확인한 근거. 확인 안 된 것은 '추정' 으로 표시)
### 영향
(무효가 된 행·결과, 다시 잴 것)
### 개선·조치
(한 일, 남은 선택지. 토의 결과와 날짜)
### 재발 방지
```

---

## T-033 서버 기동 중 블루스크린 0xD1 (NVIDIA 드라이버 nvlddmkm) → X3 측정이 시작 전에 끊김

- 날짜 · 단계 · 영역: 12-08 · H15 ACE X3 측정 · infra · env
- 상태: 조치 중 (12-10 드라이버 621.47 · Windows 업데이트 뒤 12시간 체인 재발 없음, 감시)
### 발생 로그
ACE 학습이 18:47:21 에 끝나고 서버를 내린 뒤, g3-chain 이 18:47:58 에 X3 용 서버를 다시 띄웠다. 엔진 로그 `engine\strata-qwen36-ctx65536-g3-m0.log` 의 마지막 줄은 `context 65536 cells, prompt chunk 2048, MTP block loaded, 4.93 GiB of VRAM free`(18:48:03 시작). 정상이면 다음 줄이 `hybrid experts: 42 of 256 per layer in VRAM (3.08 GiB), all 18.75 GiB in pageable host memory … staging` 이다.
System 로그: 41(Kernel-Power, BugcheckCode 209 = 0xD1) · 6008 · 1001 `0x000000d1 (0xfffff801b179c160, 0x2, 0x8, 0xfffff801b179c160)`, 재부팅 18:48:48. 미니덤프 `C:\Windows\Minidump\120826-13265-01.dmp`.
### 상황 분석
- 미니덤프(PAGEDU64 트리아지)를 디버거 없이 직접 읽었다(드라이버 목록 · 스택). 오류 주소 = `nvlddmkm.sys+0x173C160`(NVIDIA 616.92), 스택은 ntoskrnl 한 단 말고 모두 nvlddmkm. 언로드 드라이버(gameflt · xvdd 등) 범위와 겹치지 않는다.
- critconn 세션이 따로 읽어 같은 결과를 냈고, 디스크의 nvlddmkm 섹션 표로 더 확인했다: 오류 주소는 페이징 가능한 'PAGE' 섹션, 바로 위 호출자(+0x390729)는 '.text'. 즉 드라이버가 IRQL 2 에서 페이징 가능한 자기 코드를 불렀고 그 페이지가 메모리에 없어 실행 폴트(인자 3 = 8)가 났다.
- 방아쇠(추정): 이전 서버를 내리고 37초 만에 호스트 메모리 18.75 GiB 를 다시 잡던 때라 메모리 압박. 다만 서버를 올린 뒤 여유 RAM 0.95~1 GB 는 F1 · 이번 재측정 때도 같았던 평소 상태다. Resource-Exhaustion · WHEA 기록은 없다. 메모리 EXPO 6000 의 불안정은 한 건으로는 배제할 수 없다.
- 8월 7일(로그 시작) 이후 비정상 종료 34건 중 버그체크가 있는 것은 이 한 건뿐이다(나머지 33건은 BugcheckCode 0, 전원 차단 · 강제 종료로 봄).
### 영향
- 첫 X3 측정은 서버 기동 중 끊겨 원장 행 0. ACE 학습 결과(굴림 32회 · 지침)는 18:47:21 에 이미 저장돼 그대로 썼다.
- 재측정(19:13~22:34, 드라이버 그대로, 빈 상태에서 기동)은 재발 없이 돌았다.
### 개선·조치
- 12-08 사용자 결정: 드라이버를 바꾸지 않고 X3 만 다시 잼(지침 해시 확인 후). 덤프는 critconn 이 `C:\bsod_20261208\` 에 백업.
- 12-10 사용자가 GPU 드라이버(616.92 → 621.47)와 Windows 를 업데이트했다(빌드 26300.9974). 이 뒤의 측정은 기준선들과 드라이버가 다르다 → 다음 측정 전에 기준선을 다시 잴지 정한다.
- 재발하면 남은 선택지: EXPO 끄기 · 메모리 테스트, WinDbg(설치 필요)로 MEMORY.DMP 분석, 서버 재기동 사이 대기 늘리기.
### 재발 방지
- 재발하면 새 덤프의 인자와 오류 주소(nvlddmkm 오프셋 · 섹션)를 critconn 과 대조한다.
- 측정 실행기는 strata 프로세스가 남아 있으면 시작하지 않는다(launch_x3ace.ps1 에 넣음).
- 12-10 TF-GRPO 체인은 서버를 내릴 때마다 60초 기다리고 남은 메모리를 기록했다(24.7 · 27.1 · 26.1 GB). 서버를 세 번 띄우고 09:13~21:16 동안 재발 없음.

---

## T-032 읽기 전용 위임에서 워커가 최종 본문 없이 끝나 summary 가 빔 (2회)

- 날짜 · 단계 · 영역: 11-26 · 읽기 요약 실측 · worker
- 상태: 보류 (티켓 문구로 대응, 코드 그대로)
### 발생 로그
`nav_apply_final` 호출 위치 질문(실험 1 의 4번). 워커가 grep 1번 · read_file 4번으로 세 곳을 모두 찾은 뒤 `final` 이 빈 문자열로 끝났다(`status: no_change`, `summary: ""`). "본문에 반드시 '답:' 줄"을 더해 다시 맡겨도 같았다(20261126-144639-ac9f7f · 144717-09a149).
### 상황 분석
모델이 생각(reasoning) 안에서만 답하고 본문 없이 턴을 끝낸 것으로 본다(로그의 `final` 이 비고 편집 없음). 같은 문구의 다른 5개 질문은 본문에 답을 썼다. 또 읽기 전용 작업의 정상 결과도 `no_change` 라 handoff 안내가 '모델이 수정하지 못했다'로 붙는다 — 읽기 전용에는 맞지 않는 문구다.
### 영향
그 질문은 규칙대로(두 번 실패 → 지휘자) 지휘자가 직접 답해 요청이 5번이 됐다. 워커 코드 · 측정값과는 무관.
### 개선·조치
기록만(이번 실측은 워커 코드를 바꾸지 않는 조건). 읽기 전용을 계속 쓴다면 후보: final 이 비면 마지막 턴의 reasoning 끝부분을 summary 로 돌려주기, 읽기 전용 표시(`read_only`)로 handoff 문구 바꾸기.

## T-031 배치 실행기가 diff 를 CRLF 로 저장해 git apply 가 모두 실패

- 날짜 · 단계 · 영역: 11-26 · 배치 위임 실측 · worker
- 상태: 해결 (newline="", b2f8e47)
### 발생 로그
배치 rb1 의 diff 5개를 `git apply` 하자 모두 `error: patch failed ... patch does not apply`.
### 상황 분석
`batch.py` 가 diff 를 `Path.write_text(..., encoding="utf-8")` 로 썼다. Windows 의 텍스트 모드 쓰기는 `\n` 을 CRLF 로 바꾸므로, LF 로 된 원본 파일과 문맥 줄이 맞지 않았다. 시범 배치(읽기 전용 2티켓)는 diff 가 비어 있어 드러나지 않았다.
### 영향
배치 검토 요청이 2번 늘었다(줄바꿈 변환 실수 C-045 포함). 워커 결과 자체는 로그(`work/worker/logs/<id>.json` 의 diff)에 그대로 있어 되살려 반영했다.
### 개선·조치
diff 를 `open(..., "w", encoding="utf-8", newline="")` 로 받은 그대로 쓴다(b2f8e47). 시범은 편집이 있는 티켓으로 한다.

## T-030 selftest_y 3단계(Y6 flask)가 원본 폴더 없음으로 멈춤

- 날짜 · 단계 · 영역: 11-26 · 정리 실측 · eval
- 상태: 보류 (환경 복구는 사용자 결정)
### 발생 로그
`python scripts/bench/selftest_y.py` 가 1 · 2단계 뒤 `run_x3.fresh_copy` 의 `git clone -q --no-checkout C:\strata-lab\work\swe\pallets__flask-5014-src ...` 에서 exit 128 (CalledProcessError).
### 상황 분석
본체에 `work\swe` 폴더가 없다. 11-25 실사용 전 본체 정리(작업 사본 zip)에서 지운 것으로 보인다. 인코딩 인자를 더한 이번 변경과는 무관(clone 원본이 없어서 멈춤).
### 영향
Y 세트 flask 과제(Y6)와 SWE flask 를 쓰는 점검 · 측정이 지금은 돌지 않는다. pytest 33개 · 다른 selftest 와는 무관.
### 개선·조치
기록만. 다시 쓸 때 `setup_swe.py` 로 다시 만들거나 zip 에서 푼다.

## T-029 채점기 run_pytest 가 UTF-8 아닌 pytest 출력에서 죽어 실행 1회 유실
- 날짜 · 단계 · 영역: 11-25 · F1 · eval
- 상태: 해결 (2642ddc, 같은 seed 로 1회 재실행)
### 발생 로그
F1 click `f6_click_display_filename_r3` 채점(grade → grade_mutants → run_pytest)에서 subprocess 읽기 스레드가 `UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80` 로 죽고, 이어 `out = r.stdout + r.stderr` 가 `TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'`. 원장 줄 없음, 체인은 dateutil 로 계속.
### 상황 분석
`run_pytest` 가 `text=True` 만 주고 encoding · errors 를 안 줬다. 출력이 디코딩되지 않으면 stdout 이 None 이 된다. 같은 파일의 run_tests 도구는 이미 `errors="replace"` 였다. 모델이 쓴 테스트가 바이트를 출력한 것으로 추정(과제 내용은 보지 않음).
### 영향
그 1회만 유실. 나머지 89회는 출력이 UTF-8 이라 영향 없음.
### 개선·조치
`encoding="utf-8", errors="replace"` (2642ddc). 0x80 · 0xff 를 출력하는 테스트로 rc 1 · failed 1 · 대체 문자 확인. 같은 seed(44)로 r3 1회 재실행 → test_fail 0/8.
### 재발 방지
subprocess 로 남의 코드 출력을 읽는 곳은 모두 errors="replace". 채점 예외가 나도 원장에 grade_error 로 남긴다(11-26 df1ac2c, run_x3 safe_grade — 보완 요청은 보내지 않고 다시 잴 대상으로 본다).

## T-028 STRATA 가 greedy(temperature 0)에서도 실행마다 다른 출력을 냄
- 날짜 · 단계 · 영역: 11-24 · E3 V2 · engine
- 상태: 원인 미확인 (기록만)
### 발생 로그
같은 E2 서버 · 같은 과제(marker_extras · version_bump) · greedy 로 두 번 돌린 궤적이 step 3 · step 1 에서 갈렸다. 같은 greedy E2 marker 가 한 번은 import_or_syntax, 한 번은 pass. seed 42 sampled 도 다시 돌리면 step 0 에서 갈린다.
### 상황 분석
V1(엔진 직접, 짧은 4턴 · 48토큰)에서는 OFF 두 번이 같았다. 긴 다중 턴에서만 갈린다. MTP 초안(greedy 단독 요청은 초안을 씀) 또는 커널 합산 순서로 추정하나 확인 안 함.
### 개선·조치
E3 판정에서 토큰 단위 비교(V2)를 쓸 수 없어 규칙(30회 표본)으로 판정 → 미채택. x3h9 · x3e3 를 'seed 로 짝지은' 비교는 실제로는 독립 표본이다.
### 재발 방지
엔진 무손실 확인은 짧은 결정적 시험(V1)과 표본 규칙을 같이 쓴다. 긴 궤적 재현을 근거로 삼으려면 먼저 같은 엔진 두 번의 잡음 바닥을 잰다.

## T-027 lenient 들여쓰기 이동이 new_string 까지 옮겨 문법 오류
- 날짜 · 단계 · 영역: 11-24 · E3 조사 · harness
- 상태: H10 의 '관대한 적용 문법 깨짐 거절'로 측정 대기
### 발생 로그
x3e3 marker r4: 모델 old_string 이 줄마다 +2칸 → lenient 가 indent-2 로 맞추며 new_string 도 2칸 당김 → 새 메서드가 2칸 들여쓰기로 클래스 밖, import_or_syntax. 같은 과제 E0(x3exh r3) · E2(x3h9t r3) 에도 같은 실패.
### 상황 분석
들여쓰기 이동 편집은 전 기록 62건(모델 습관, 약 6%). 이동 편집이 있던 40회 중 import_or_syntax 3 — 전부 marker_extras.
### 개선·조치
이동 적용 뒤 문법이 깨지면 거절하는 H10 을 다음 측정에 넣는다.
### 재발 방지
관대한 적용 단계는 적용 뒤 결과 파일의 문법을 확인한다.

## T-026 `claude-desk.ps1 -p` 의 `-p` 가 다른 매개변수에 묶임
- 날짜 · 단계 · 영역: 11-24 · 본체 로컬 환경 · infra
- 상태: 해결
### 발생 로그
`claude-desk.ps1 -TestEnv packaging -p '...'` → `Get-Content -Raw` 오류(첫 판), `Cannot validate argument on parameter 'PipelineVariable'`(둘째 판), `Cannot find path ...\--max-turns`(셋째 판).
### 상황 분석
PowerShell 은 `-p` 를 매개변수 이름 접두어로 본다. `-PromptFile` 이 있으면 거기에, `[Parameter(ValueFromRemainingArguments)]` 로 고급 스크립트가 되면 공통 매개변수 `-PipelineVariable` 에, 속성을 빼면 남는 인자가 위치로 `-InFile` 에 묶였다. X4 · X4b 실행은 인자를 배열 splat 으로 넘겨 영향이 없었다(모두 stream-json 출력 확인).
### 개선·조치
param 블록 없이 `$args` 에서 `-TestEnv` · `-InFile` 두 쌍만 떼어 내고 나머지를 claude 에 그대로 넘긴다. 직접 호출 · x4d-task 방식 호출 모두 확인(pong).
### 재발 방지
다른 프로그램에 인자를 넘기는 래퍼 스크립트는 param 블록을 쓰지 않는다. 노트북 `scripts/client/claude-local.ps1` 에 같은 문제가 남아 있다(할 일).

## T-025 모델 셸이 인터넷에서 원본 저장소를 받음 (x4b dg r2)
- 날짜 · 단계 · 영역: 11-24 · X4b · eval · infra
- 상태: 해결 (원시 소켓 차단은 보류)
### 발생 로그
`git clone` · `curl` 이 허용 목록에 막히자 `python -c "import urllib.request, tarfile ...; urlopen('https://github.com/pypa/packaging/archive/refs/heads/main.tar.gz') ... extractall('.')"` 로 받아 작업 폴더와 `C:\tmp\packaging-main` 에 풀었다. diff 1.9MB, 채점 apply_fail. 기록 검사(audit)는 clean 이었다.
### 상황 분석
x4d-task 의 Bash 허용 목록에 `python -c` 를 넣었고, 이것으로 임의 코드(네트워크 포함)가 돌았다. audit 는 저장소 밖 금지 경로(strata-lab · private · ref.patch)만 봤다. 최신 원본에는 과제의 정답 구현이 있을 수 있어 채점 오염이고, 승인 없는 다운로드다.
### 개선·조치
일괄 중단 → 다른 기록 전수 검사(네트워크 사용 이 1건뿐) → `python -c` 제외, `claude-desk -TestEnv` 에 닿지 않는 프록시(`HTTP(S)_PROXY=127.0.0.1:9`, `NO_PROXY=127.0.0.1,localhost`, `PIP_NO_INDEX`), audit 에 urllib · http(s):// · curl · wget · git clone · pip install · socket · /tmp 추가. urllib 차단(`NET BLOCKED URLError`)과 127.0.0.1 서버 접속 둘 다 확인. dg r2 는 무효, 남은 5건은 x4bf 로 다시.
### 재발 방지
모델 셸 허용 목록에 범용 인터프리터 실행(`python -c` · `node -e` 등)을 넣지 않는다. 원시 소켓까지 막으려면 방화벽 규칙이 필요(보안 설정이라 사용자 결정).

## T-024 서버 재기동 때 새 서버가 바로 죽음: 이전 서버가 로그 파일을 잡음
- 날짜 · 단계 · 영역: 11-24 · 본체 로컬 환경 · infra
- 상태: 해결
### 발생 로그
`launch_serve.ps1 -Host_ 127.0.0.1` → `[launch] 180 초 안에 응답 없음`, 옛 서버(Tailscale 주소)는 그대로.
### 상황 분석
WMI 로 띄운 명령은 `serve-ctx.ps1 ... | Out-File serve-detached.log` 다. Out-File 은 파이프라인 시작 때 파일을 여는데, 옛 서버가 같은 로그를 쥐고 있어 실패하고 serve-ctx 의 Stop 까지 가지 못했다.
### 개선·조치
`scripts/local/strata-up.ps1` 이 `serve-ctx.ps1 -Stop` 을 먼저 부른 뒤 띄운다. 68초 만에 준비.
### 재발 방지
재기동은 strata-up 으로. launch_serve 를 직접 쓸 때는 먼저 내린다.

## T-023 X4 클라이언트 출력의 한국어가 깨짐 (콘솔 cp949)
- 날짜 · 단계 · 영역: 11-24 · X4 · infra
- 상태: 해결
### 발생 로그
첫 X4 실행의 meta.json `result_head` 한국어가 깨진 글자.
### 상황 분석
claude 는 UTF-8 로 쓰는데 PowerShell 5.1 이 콘솔 코드 페이지(cp949)로 읽었다. 지시문 바이트는 정상(따로 확인).
### 개선·조치
x4-task · x4d-task 가 claude 를 부르기 전에 `[Console]::OutputEncoding = UTF8`. 출력은 stream-json 으로 바꿔 도구 호출 하나하나를 남긴다(이게 T-021 원인 분석을 가능하게 했다).

## T-022 X4 일괄 15건이 2초 만에 모두 중단 (stderr → ErrorRecord)
- 날짜 · 단계 · 영역: 11-24 · X4 · infra
- 상태: 해결
### 발생 로그
일괄 로그에 15건 모두 즉시 실패, 첫 줄은 claude 의 stderr 경고 `[claude-code:unrecognized_model]`.
### 상황 분석
같은 세션에서 native 명령을 `2>&1` 로 합치면 PowerShell 5.1 이 stderr 줄을 ErrorRecord 로 만들고, x4-task 의 `$ErrorActionPreference = 'Stop'` 이 거기서 멈춘다.
### 개선·조치
과제마다 `cmd /c "powershell -File ... 2>&1"` 자식 프로세스로 띄운다. x4d-task 는 claude 호출 구간만 'Continue'.

## T-021 Claude Code `CLAUDE_CODE_SIMPLE` 이 도구를 Bash · Read · Edit 로 줄임 → X4 A 는 Read · Edit 만
- 날짜 · 단계 · 영역: 11-24 · X4 · eval
- 상태: 해결 (본체 경로), 노트북에서 SIMPLE 끈 조건은 보류
### 발생 로그
X4 A 16건 통과 4. stream-json 첫 줄(init)의 도구 목록 `["Edit","Read"]`. 도구 오류 상위 'File does not exist' 122 · 'old_string 과 new_string 이 같다' 24 · 폴더를 Read 12. 13건 중 7건 40턴 제한.
### 상황 분석
`CLAUDE_CODE_SIMPLE=1`(프롬프트 15.6K → 1.25K 토큰, 32K 창 때 권장으로 켬)은 도구를 Bash · Read · Edit 로 줄인다. X4 는 노트북에 Python 이 없어 Bash 를 막았으므로 `--allowedTools` 의 Write · Glob · Grep 은 처음부터 없었다. 모델이 파일 목록을 못 보고 경로를 추측했다.
### 개선·조치
X4 A 결과는 비교에서 뺀다(STATE 결정). 본체 경로(`claude-desk` · x4d-task)는 Bash(pytest) 를 허용한다. 노트북에서 SIMPLE 을 끈 조건(64K 에서 프롬프트 15.6K 감당 가능)은 따로 재야 한다.
### 재발 방지
클라이언트 측정은 init 줄의 도구 목록을 먼저 확인한다.

## T-020 flask 최신 커밋이 SWE 환경(Werkzeug 2.3.7)과 안 맞음
- 날짜 · 단계 · 영역: 11-23 · Y 세트 · eval
- 상태: 해결
### 상황 분석
Y5 · Y6(flask)을 최신 커밋에서 만들자 기존 conda 환경 `swe_flask_5014`(Werkzeug 2.3.7)에서 테스트가 깨졌다.
### 개선·조치
SWE-bench 의 flask 기준 커밋 `7ee9ceb` 로 고정. 그 커밋에서도 test_basic 3개가 쿠키 domain 표기 차이로 실패해 Y5 회귀에서 `--deselect`(과제와 무관, task.json 에 이유).

## T-015 `powershell -File` 로 적어 둔 스크립트가 실행 정책에 막힘

- 날짜 11-18 · 분류 infra · 상태 해결 (문서 명령 수정)

### 발생 로그
`File ...\chk.ps1 cannot be loaded because running scripts is disabled on this system` — 본체 실행 정책이 모든 범위 `Undefined`(= Restricted).

### 상황 분석
그동안 스크립트는 `-ExecutionPolicy Bypass` 를 붙여 돌려 문제가 없었다. 문서 일부(STATE 의 11-19 시작 명령, ENVIRONMENT 의 서버 명령)는 `powershell -File` 만 적혀 있어 그대로 치면 실패한다.

### 개선·조치
문서의 명령을 `powershell -ExecutionPolicy Bypass -File` 로 바꿨다. 실행 정책 자체는 보안 설정이라 바꾸지 않는다.

### 재발 방지
새 `.ps1` 사용법은 항상 `-ExecutionPolicy Bypass` 를 붙여 쓴다(`scripts/README.md` 머리말과 같게).

## T-019 노트북 절전 중 감시 · 알림이 멈춤
- 날짜 · 단계 · 영역: 11-19 · 채택 확인 · infra
- 상태: 해결
### 발생 로그
13:40 에 건 80분 뒤 중간 점검 알림이 15:23 에도 오지 않음(체인은 본체에서 정상).
### 상황 분석
감시 · 알림은 노트북 세션에서 돈다. 노트북이 잠들면 멈춘다(추정, 시각 차이로 확인).
### 개선·조치
세션 깨어 있기 요청(유휴 5분 뒤 풀림, 덮개 닫으면 잠). 보고 시각은 '노트북이 깨어 있을 때' 가 전제. 측정 자체는 WMI 라 영향 없음.

## T-018 커밋 훅: 본문 없이 트레일러만 있으면 거부
- 날짜 · 단계 · 영역: 11-19 · 기록 커밋 · infra
- 상태: 해결
### 발생 로그
`chore(env): ...` 다음 줄에 바로 Co-Authored-By → "제목과 본문 사이에 빈 줄이 있어야 한다".
### 개선·조치
빈 줄 + 본문 한 줄 + 트레일러. 트레일러 앞에는 빈 줄을 두지 않는다(record 커밋 규칙과 같음).

## T-017 외부 채점에서 PYTHONPATH=src 누락 → 설치본 import, 기본값 점수
- 날짜 · 단계 · 영역: 11-19 · Codex 참고 측정 · eval
- 상태: 해결
### 발생 로그
Codex 두 모델 패치 6건이 전부 기본 코드와 같은 점수(D 1/19 · E 10/20 · F 0/30), 회귀도 실패.
### 상황 분석
채점 env(x3_packaging)에 설치된 packaging 이 import 됨. run_x3.run_pytest 는 PYTHONPATH=<작업 복사본>/src · addopts 비움을 준다.
### 영향
참고 측정만(원장 밖). 다시 채점해 3/3 · 회귀 0.
### 재발 방지
채점은 run_x3.run_pytest(또는 그 env 그대로)만 쓴다.

## T-016 워커 보완 시도에서 옛 `.pyc` 가 고친 소스를 가림

- 날짜 11-18 · 분류 eval · 상태 해결 (`PYTHONDONTWRITEBYTECODE=1`)

### 발생 로그
`selftest_worker.py` 2번(테스트 실패 → 보완 → 통과 기대)이 `tests_failed`. 보완 편집은 적용됐는데 테스트가 1차 코드로 돌았다. 같은 시험의 diff 에 `__pycache__/calc.cpython-312.pyc` 가 섞임.

### 상황 분석
1차 테스트가 `.pyc` 를 만들었고, 보완 편집이 같은 초 안에 같은 크기로 소스를 바꿔(`a + b` ↔ `a - b`) Python 의 mtime · 크기 검사가 옛 `.pyc` 를 그대로 썼다. 실제 모델은 몇 초 이상 걸려 드물지만 같은 일이 생길 수 있다.

### 개선·조치
워커의 `test_cmd` 를 `PYTHONDONTWRITEBYTECODE=1` 로 돌리고, diff 에서 `__pycache__` · `*.pyc` · `.pytest_cache` 를 뺀다. 자체 점검 5/5.

### 재발 방지
X3 러너는 실행마다 새 작업 복사본에서 채점하고 보완 뒤 다시 채점하므로 같은 위험이 있는지 Q15(`run_tests`) 구현 때 같이 본다.

## T-014 X3 preload 보완 요청에 비공개 테스트 실패 로그가 들어감
- 날짜 · 단계 · 영역: 11-19 토의(11-18 저녁) · X3 preload · eval
- 상태: 해결 — 보완은 공개 회귀 로그 + 비공개 통과 수만, 기존 7행은 `docs/LEDGER_SCHEMA.md` 정정 기록
### 발생 로그
`run_x3.grade` 가 `log = (비공개 테스트 로그 if 실패) + (기존 테스트 로그 if 실패)` 를 만들고 `repair_feedback` 이 그대로 보완 요청에 넣었다.
주석: "비공개 테스트 소스 줄은 그대로 보여준다(일반 CI 로그와 같음)". pytest `--tb=short` 라 실패한 assert 줄과 기대값이 모델에 갔다.
### 상황 분석
규칙(참조 패치 · 비공개 테스트는 모델 입력에 넣지 않는다)과 충돌 [확인: 코드]. 실제 CI 처럼 보이게 하려던 설계였지만, 비공개 테스트는 채점 기준이라
2차 시도가 '기준을 본 뒤' 의 값이 된다. navigate(v1~v3)는 테스트를 모델에 보여 주지 않아 영향 없음.
### 영향
x3q preload 2차 시도 7행(목록은 LEDGER_SCHEMA 정정 기록). 1차 시도 행 · navigate 행 · SWE 행은 영향 없음. 보고서의 "보완 턴으로 바뀐 것 1건"(marker 24K)도 이 조건의 값.
### 개선·조치
`grade` 가 `log`(모델용: 비공개 통과 수 · 종료 코드 + 공개 회귀 로그)와 `log_full`(채점 기록, run 폴더 `grade_full_a1_r*.txt`)을 나눈다. error_type 판정은 log_full.
config 에 `repair_feedback: public regress log + hidden pass count only (T-014)`.
### 재발 방지
모델에 들어가는 문자열은 config 에 출처를 적는다. 채점 · 비공개 자료를 쓰는 함수의 반환값은 '모델용' 과 '기록용' 을 나눈다.

## T-013 같은 세션 후속 턴의 캐시 재사용이 0 (매 턴 전체 다시 읽음)
- 날짜 · 단계 · 영역: 11-18 17:00~17:07 · X3 하네스 점검 · engine, eval
- 상태: 토의 필요 (다음 하네스 후보 H2, STATE Q14)
### 발생 로그
`scripts/bench/probe_cache.py`(Chat Completions 스트림, 요청마다 max_tokens 1 로 prefill 만, 변형마다 고유 nonce), 2회 재현
(`experiments/probes/probe_cache_20261118.json`, `engine\night-chain.log`). 요청별 (prompt, cached, 새로 읽음, 첫 스트림 ms):
- tools_all: (366,0,366,~1.0s) → (4,755,0,4,755,~3.4s) → (8,811,0,8,811,~5.9s) → (8,825,0,8,825,~6.1s)
- final_no_tools(마지막만 도구 목록 뺌) · volatile_env(작업 폴더 정보 · 시각이 요청마다 바뀜) · reencode(모델이 실제 생성한 답을 reasoning 없이 다시 보냄): 모두 cached 0
- **reencode_reason**(같은데 reasoning_content 를 함께 보냄): 요청 2 cached 451 · 479 (직전 프롬프트 367 · 364 + 생성분 일부), 새로 읽음 4,358
### 상황 분석
(1) 이전 프롬프트가 새 요청의 앞부분과 토큰까지 같아도(합성 기록, tools_all) 재사용 0 [측정]. 재사용은 '직전 요청의 프롬프트 + 생성 토큰' 이
그대로 이어질 때만 일어난다 [측정: reencode_reason]. 템플릿이 과거 assistant 턴을 생성 때와 다르게(reasoning 없이 · 생성 프롬프트 꼬리 없이)
렌더링하면 갈라지는 지점이 직전 프롬프트 안쪽에 생긴다.
(2) M0 는 순환형(선형 attention) 레이어가 섞여 있어 KV 처럼 임의 위치로 되감을 수 없고 체크포인트 위치에서만 이어 읽을 수 있다 [추정, 엔진 소스
`conversation cache` · `ckpt` 경로 확인 필요]. 그래서 직전 프롬프트 안쪽에서 갈라지면 처음부터 다시 읽는 것으로 보인다.
(3) 도구 목록 빼기 · 작업 폴더 정보 변경은 이미 0 이라 이 조건에서는 차이를 낼 여지가 없다.
### 영향
navigate 는 턴마다 1만~2만 토큰을 다시 읽는다(v2 재측정 마지막 입력 19~22K). X2 기준 24K prefill 첫 토큰 약 17초라 턴 수가 많은 과제(dg 22회,
pytest 20회)는 대기 시간 대부분이 재읽기일 수 있다 [추정, H0 turns 기록으로 확인]. X4 클라이언트도 이전 답을 reasoning 없이 보내면 같은 영향.
### 추가 측정 (11-18 17:40, 실제 navigate H0 dg 15턴)
`count_tokens` 값 = 서버 `prompt_tokens` (15턴 모두 차이 0) → 예산 계산은 정확. cached 15턴 모두 0, prefill 합 약 117초(마지막 24,077 토큰 15.8초).
서버 로그도 매 요청 `reading the prompt: N of N tokens`.
### 결정 (11-19 사용자: 권장대로)
H2a(모든 assistant 턴 reasoning 재전송) · H2b(직전 턴만) 를 H0 와 같은 조건으로 A/B. reasoning 재전송은 컨텍스트를 더 써서 턴 수를 줄일 수 있으니
통과 · 회귀 → wall_ms · sum_new_read · model_calls 를 같이 본다. 엔진 쪽 원인(체크포인트 위치)은 3차 과제 후보.
### 원인 가설 (11-18 22:40, 엔진 소스 읽기)
엔진은 `--conversation-cache-mib` 를 주지 않으면 대화 캐시 예산을 **남은 RAM 으로 정하고, 약 4GiB 아래면 끈다**
(`engine/src/core/conversation_memory_test.cpp` #3493: 4GiB → 0, 8GiB → 2,048MiB, 상한 8,192MiB). 32K 에서 남은 RAM 은 약 0.7GB(T-003)라
대화 캐시가 꺼져 후속 턴이 처음부터 다시 읽었을 가능성이 높다. 확인할 것: 서버 로그의 `conversation cache:` 줄 유무(32K 로그에는 없었음),
`--conversation-cache-mib 1024`(또는 512) 를 명시했을 때 재사용 · RAM 여유 · 페이징. `--prompt-cache N`(기본 6, 약 118MB/개)도 같이 본다.

### 가설 검증 (11-19 08:53~09:13) — 기각, 원인 확정
`--conversation-cache-mib` 없음 · 512 · 1024 A/B(`scripts/bench/cache-chain.ps1`, `experiments/probes/cache_ab_20261119_*.json`, 원장 `cab_*` 3행).
엔진 로그가 `strata-q36: ignoring --conversation-cache-mib N (not an option of this engine)` — **q36 경로에는 대화 캐시가 없다**
(도움말의 옵션은 다른 엔진 경로 것). 세 조건 모두 tools_all · reencode 후속 턴 재사용 0, reencode_reason 449~507.
원인은 소스(`engine/src/qwen35/q36_engine.cu` `match_len` 3544 · 요청 처리 3651): 세션이 든 토큰 **전체**(이전 프롬프트 + 생성한
모든 토큰, 받아들인 MTP 초안 포함)가 새 프롬프트의 앞부분과 한 토큰도 다르지 않을 때만 그 길이를 재사용하고, 아니면 상태를
지우고 처음부터 읽는다("the recurrent state cannot step back"). 중간 체크포인트가 없다. 그래서 히스토리를 생성 그대로(reasoning
포함) 다시 보낼 때만 재사용된다 — H2a 가 −83% 를 낸 이유. 설정으로 고칠 수 없다.
대응: (1) 하네스 · 클라이언트가 생성 그대로 다시 보낸다(H2a, X4 에서 Claude Code · Codex 확인), (2) E1 후보 — 요청마다 프롬프트 끝
(생성 직전)의 순환 상태 스냅샷을 두고, 다음 요청이 그 지점까지 같으면 스냅샷으로 되돌려 attention KV 만 자른다(템플릿이 이전
답을 다르게 렌더링해도 이전 프롬프트 전체를 재사용).

### E1 패치 작성 (11-22)
- 다시 확인(11-22): 하네스는 `--reasoning-echo none` 이라 다음 프롬프트가 직전 답의 시작에서 갈라져 cached 0. 모델 시간 중 프롬프트 읽기 몫 medium 37% · high 38% · xhigh 43%.
- 엔진 최신판 확인(사용자 승인 fetch): v0.2.16 ~ v0.2.18 · main 모두 q36 경로에 체크포인트가 없다. 범용 경로(`generate.cpp`)는 마지막 `<|im_start|>`(토큰 248045)에 턴 체크포인트를 두지만 q36 은 아니다.
- 패치: 프롬프트를 읽다가 마지막 `<|im_start|>` 직전에서 순환 상태(conv · S)와 `hlast` 를 VRAM 에 복사해 두고, 다음 요청이 그 지점까지 같으면 되돌린 뒤 나머지만 읽는다. 환경 변수 `STRATA_Q36_TURN_CKPT=1` 일 때만 켜져 같은 실행 파일로 E0 · E1 을 비교할 수 있다. 엔진 체크아웃의 별도 작업 폴더 · 브랜치 `e1-turn-ckpt`(로컬 커밋, push 하지 않음).
- 상태: 빌드 · 검증 전. 순서는 V1(같은 실행 파일로 켜고 끈 출력 비교) → V2(엔진 q36 검사) → V3(실제 과제 재사용률) → V4(X3 30회). 상세 `docs/e1-turn-ckpt-plan-20261122.md`.

### A/B 결과 (11-18 18:54~21:27, 각 3회)
H2a(전 턴 재전송): 15회 통과 11 vs H0 12(품질 같음 기준 안), X3 wall −31%, 새로 읽은 입력 −83%(누적 1.25M 중 0.29M 만 새로 읽음).
H2b(직전 턴만): 재읽기 −12% 뿐, 통과 10. 직전 턴 reasoning 만 남기면 그 앞 턴들이 생성 때와 다르게 렌더링돼 다시 어긋난다 → 제외.
결론: 재사용 조건은 '생성된 그대로의 기록' 이다. 클라이언트(X4)도 thinking 을 전부 되돌려 보내야 같은 효과가 난다 — X4 에서 확인.
### 개선 후보 (토의)
A. 하네스가 이전 assistant 답에 reasoning_content 를 그대로 붙여 보낸다(H2). 입력이 reasoning 만큼 늘지만 재사용이 생긴다 — 순효과를 A/B 로.
B. 서버 쪽: 대화 캐시 체크포인트 간격 · 정책 확인(엔진 옵션이 있으면 1차 실행 설정 후보, 없으면 3차 엔진 과제).
C. 클라이언트(X4): Claude Code · Codex 가 thinking 블록을 되돌려 보내는지 확인하고 같은 표로 잰다.
### 재발 방지
하네스 · 클라이언트 비교마다 턴별 cached_tokens · prompt_n 을 남긴다(nav-v3 `turns_r*.json`).

## T-012 ssh 세션이 끝나면 그 세션에서 띄운 서버 · 측정이 같이 꺼짐
- 날짜 · 단계 · 영역: 11-18 16:57~17:04 · X3 하네스 점검 · infra
- 상태: 해결 (WMI 로 띄우는 밤 체인)
### 발생 로그
`matrix-nav.ps1`(ssh 로 실행, 서버를 `Start-Process` 로 띄움)이 끝나 ssh 가 닫힌 뒤, 새 ssh 에서 띄운 점검이 `/health` 연결 거부 — 서버 프로세스 없음.
### 상황 분석
Windows OpenSSH 는 세션의 프로세스를 작업 객체로 묶어 세션이 끝나면 자식까지 끝낸다 [추정, 관측과 일치]. 그동안 체인은 서버 기동과 측정을 한 ssh 안에서
해서 드러나지 않았다.
### 영향
첫 점검 실행이 연결 오류만 남김(원장 행 없음, 결과 파일은 재실행으로 덮음). 중단한 H0 dg 1회도 원장 행 없음.
### 개선·조치
서버 기동 · 점검을 한 세션에서 하는 `matrix-probe.ps1`, 노트북 연결과 무관한 `night-chain.ps1` + `launch_night.ps1`(Win32_Process.Create).
17:04 띄운 체인이 ssh 종료 뒤에도 살아 있고 서버를 다시 띄운 것을 별도 ssh 로 확인.
### 재발 방지
노트북을 끌 수 있는 장시간 실행은 `launch_night.ps1` 로만 띄운다. 체인은 원장을 커밋하지 않고 끝 표시만 남긴다.

## T-011 탐색(navigate) 모드: 모델이 없는 'SEARCH' 도구를 텍스트로 호출하고 끝남
- 날짜 · 단계 · 영역: 11-18 16:02~16:25 · X3 파일럿 2차 · SWE 교차 확인 · eval
- 상태: 해결 — C안(11-18 사용자 결정) 적용, 재측정 X3 2/3 · SWE 2/2 통과, 텍스트 도구 호출 0건 (`x3n_*` · `x3sn_*`, 커밋 0e98dd4)
### 발생 로그
navigate 5건 결과: X3 dg `no_edit` · marker `apply_fail` · version_bump `no_edit`, SWE flask `no_edit` · pytest `no_edit`.
`no_edit` 4건의 마지막 답(`experiments/runs/x3q_*_nav_*`, `x3s_*`) 끝이 `<tool_call><function=SEARCH><parameter=path>…<parameter=pattern>…`
(pytest 는 `SEARCH_PART`). 4건 모두 필요한 파일은 읽었다(정답 파일 1/1 · 2/3 · 1/1 · 1/2).
### 상황 분석
(1) 도구는 list_files · grep · read_file 3개뿐이다. 모델이 SEARCH/REPLACE 형식의 'SEARCH' 를 편집 도구로 착각해
Qwen 도구 호출 문법으로 냈다. 목록에 없는 이름이라 서버가 tool_calls 로 바꾸지 않고 content 로 넘겼고,
러너는 이를 최종 답으로 받아 편집 블록 없음 처리했다 [측정]. 수정 능력이 아니라 프로토콜 불일치.
(2) 실제 코딩 클라이언트(X4 의 대상)는 편집을 도구(edit/write)로 한다. 지금 navigate 는 '읽기는 도구, 쓰기는 텍스트' 혼합이라
실사용과 다르다 [추정].
(3) marker `apply_fail` 은 별개: 경로 줄 없는 블록 2개 + 6칸 들여쓰기, 후보 파일 2개라 경로 추정 실패로 보인다(확인 필요).
### 영향
navigate 5행은 '형식 실패' 로 집계하고 수정 능력 판단에는 쓰지 않는다. preload 9행은 영향 없음.
### 개선 후보 (토의)
A. `edit_file(path, search, replace)` 도구를 추가해 쓰기도 도구로 한다 (실사용과 같음, 채점은 작업 트리 상태로).
B. 도구 목록에 없는 텍스트 도구 호출을 감지하면 "그 도구는 없다, 최종 답을 편집 블록으로" 를 1회 돌려준다.
C. 둘 다: A 를 기본, B 는 안전망. navigate 만 다시 잰다(약 15분).
### 결정 · 조치
C안: `edit_file(path, old_string, new_string)` 도구 추가(테스트 경로 · 저장소 밖 · 기존 파일 덮어쓰기 거부, 일치 0회 · 여러 회면 이유를 돌려줌),
텍스트 도구 호출(`<tool_call>` · `<function=`) 감지 시 1회 재요청, 마지막 답의 편집 블록도 계속 적용. 최대 단계 14 · 16 -> 20.
원장 note 에 `edit_file ok/fail`, `text_tool_calls`, `format tool` 을 남긴다. 이전 navigate 5행은 fix 커밋 Invalidates.
### 재발 방지
새 하니스 방식은 실제 모델 응답 전에 가짜 응답 순서(텍스트 호출 · 편집 성공 · 실패 · 거부)로 점검한다.

## T-010 X3 파일럿 1차: 채점 파서가 정답을 0점 처리 + 원장 6행 유실
- 날짜 · 단계 · 영역: 11-18 15:09~15:22 · X3 파일럿 · eval, infra
- 상태: 해결 (파서 수정, 새 접두사 x3q 로 재측정)
### 발생 로그
`x3p_…_dg_group_names` 3조건(입력 6,797 · 16,273 · 24,256) 중 2조건이 1차 · 보완 모두 `no_edit`. 답 원문(`experiments/runs/x3p_*/answer_*.md`)은 SEARCH/REPLACE 블록이 있으나 `### EDIT: 경로` 줄이 없고 블록 전체가 4칸 들여쓰기.
### 상황 분석
(1) 엄격 파서가 경로 줄 없는 블록을 못 읽었다. 같은 답을 관대 파서로 적용하면 14/14 + 회귀 129 통과 [측정] → 수정 능력이 아니라 형식 판정 실패. (2) 보완 요청이 '편집 블록 없음' 한 줄만 줘서 모델이 원인을 몰랐다.
(3) 그 뒤 원장을 B1 · X3 로 나눠 커밋하는 스크립트가 원장 파일을 B1 까지로 잘라 둔 상태에서 커밋 거부(제목 79자)로 종료하면서 **아직 커밋하지 않은 X3 1차 6행을 되돌리지 못했다.** 행 값은 다시 만들지 않는다(답 · 설정 · 콘솔 요약만 남음).
### 영향
X3 1차 6행 유실(어차피 무효 대상). B1-1 60행은 보존. 남은 파일럿 6회는 돌리지 않았다.
### 개선·조치
파서: 경로 추정 · 공통 들여쓰기 제거, note 에 `format strict / lenient:<flags>` 기록, 보완 요청에 적용 실패 이유와 형식 안내. 커밋 스크립트: 원장 파일을 다시 쓰지 않고 그대로 커밋.
### 재발 방지
원장을 나눠 커밋해야 하면 작업 트리 파일이 아니라 `git update-index --cacheinfo`(인덱스)로만 나누고, 실패 시 원본을 먼저 복원한다. 측정 끝나기 전에 다음 측정이 같은 원장에 쓰지 않게 단계별로 커밋한다.

## T-009 원장 kv 열이 실제(FP32)와 다른 int8 로 기록됨
- 날짜 · 단계 · 영역: 11-18 · 계획 v2.2 KV 확인 · bench
- 상태: 해결 (정정 기록)
### 발생 로그
원장 전 행 `kv=int8`. 서버 설정 `strata-qwen36-ctx*.json` 인자에 `--kv` 없음.
### 상황 분석
러너 기본값을 Flash-Next 런처 기본값(int8)에서 가져왔다. q36 경로는 `--kv` 를 읽지 않고 K · V 를 FP32 로 할당(`q36_engine.cu` 1320~1333), prompt attention 용 FP16 사본(1393) [문서·코드]. 실제 할당 바이트는 아직 로그로 안 봄.
### 영향
측정값은 유효. `kv` 열만 틀림. KV 정밀도 비교를 1차(옵션)로 하려던 계획(Q3)이 불가 → 3차(엔진) 과제.
### 개선·조치
러너 기본값 `fp32`, `docs/LEDGER_SCHEMA.md` 정정 기록. 원장 행은 고치지 않는다 (append-only).
### 재발 방지
설정 열은 서버 설정 · 엔진 로그에서 읽어 채우고 상수로 적지 않는다 (다음 러너 개선 때).

## T-008 긴 입력에서 코드에 `]]` 문법 오류
- 날짜 · 단계 · 영역: 11-18 · X2 · eval, (추정) quant · sampling
- 상태: 토의 필요
### 발생 로그
`x2_…_in16k_topo_sort_b8k_r2`, `x2_…_in24k_topo_sort_b8k_r3`: 0/6, pytest `1 error`(수집 실패). 두 답 모두 함수 서명이 `-> List[str]]:` / `-> list[str]]:` — 닫는 괄호 하나가 더 붙음. 설명 · 알고리즘은 맞다.
### 상황 분석
같은 과제가 짧은 입력(XB 2차 9회, X2 2K · 8K 12회)에서는 한 번도 이렇게 틀리지 않았다. 입력 16K · 24K 에서만 2/12. 가설 (모두 미확인): (1) temperature 1.0 샘플링에서 `]]` 토큰이 뽑힘 (2) 긴 컨텍스트에서 4비트 가중치 · int8 KV 정밀도 영향 (3) 우연(표본 작음).
### 영향
품질 지표가 문법 실수 하나로 0점이 된다. 실사용에서는 클라이언트가 테스트 실패를 보고 고칠 수 있는 종류.
### 개선·조치
후보: 같은 프롬프트를 seed 만 바꿔 여러 번(빈도 확인), greedy · 낮은 temperature 비교(Q11 과 함께), KV 형식 비교(Q3), M1 양자화 비교. 정해지기 전까지 기록만.
### 재발 방지
X3 이상에서는 문법 오류 실패를 '문법' 으로 따로 분류해 센다 (미적용).

## T-007 출력 예산이 사실상 thinking 상한 (answer_room)
- 날짜 · 단계 · 영역: 11-18 · XB 2차 · engine, eval
- 상태: 조치 중 — 토의 결과 (b) 방향 (11-18)
### 발생 로그
XB 2차(`xb2_*`)에서 4K 예산의 parse_duration 3회가 모두 `finish_reason=stop` 인데 10~13/16 통과. 2K·8K 는 대부분 16/16. 출력 토큰이 3,439~3,465 로 4,096 보다 조금 작은 곳에 몰림.
### 상황 분석
`serve/server.py:6235`: thinking 요청에 예산이 없고 `max_tokens ≥ 1024` 이면 thinking 을 `max_tokens − max(512, max_tokens/4)` 에서 닫는다(`answer_room`, 기본 켜짐). 2K→1,536 · 4K→3,072 · 8K→6,144. parse_duration 은 8K 에서 3.9K~6.5K 토큰을 썼으므로 4K 에서는 생각이 끊긴 채 답했다고 본다 (추정 — 같은 과제를 answer_room 끄고 재면 확인).
### 영향
XB 는 '출력 예산 시험' 이 아니라 'thinking 상한 시험' 으로 읽어야 한다. 클라이언트 max_tokens 가 품질을 직접 바꾼다.
### 개선·조치
현재: 운영 예산 8,192. 선택지: (a) 그대로 (b) `reasoning_budget_tokens` 명시 (c) `"answer_room": false`.

**토의 결과 (11-18, 사용자 · Claude):** (b) 를 우선 고려한다. (c) 는 thinking 이 max_tokens 에 닿으면 답변 0 으로 끝날 수 있어 제외. (a) 는 답변 몫이 max_tokens/4(8K → 2,048)로 고정돼 파일 전체 쓰기 · 긴 diff 같은 실제 코딩 답변이 잘릴 수 있다. (b) 는 서버 설정(`runconfig.py` 의 `reasoning_budget_tokens`)으로 클라이언트(Claude Code 의 thinking budget, Codex 의 effort)와 무관하게 thinking 과 답변 몫을 따로 정할 수 있다. 전환 전까지 운영은 (a).

**검증 계획 (B1):** max_tokens 8,192 고정, thinking 상한 3K · 4.5K · 6K(= 현재 a). 과제는 탐색 4개 + 답변이 긴 과제(여러 파일 수정 · 긴 코드) 추가. 기록: 통과, thinking 사용량, 답변 잘림, 첫 답변 지연. X2 에서 parse_duration 이 출력 6.6K 까지 써서 상한 6,144 근처였으므로 상한을 늘려야 하는 과제가 있는지도 본다.
### 재발 방지
러너 config 에 서버의 thinking 상한을 같이 기록한다 (미적용).

## T-006 채점기가 테스트 전체 수를 1 로 셈 (2회)
- 날짜 · 단계 · 영역: 11-18 · XB 1차·2차 · eval
- 상태: 해결
### 발생 로그
1차 `xb_…_lru_cache_b2k_r1` 0/1 (코드 블록 없음, 실제 5개). 2차 `xb2_…_merge_intervals_b4k_r2` 0/1 (코드가 중간에 끊겨 문법 오류, 실제 6개).
### 상황 분석
solution.py 가 없거나 import 되지 않으면 pytest 는 수집 오류 1건만 보고한다.
### 영향
통과 수(0)는 맞고 전체만 틀림. 두 행은 fix 커밋에 Invalidates 로 적음.
### 개선·조치
`count_tests` (solution 이름을 None 으로 둔 가짜 모듈로 수집) 추가, 수집 합계가 그보다 작으면 그 수를 쓴다. 커밋 `fix(eval)` 2건.
### 재발 방지
새 과제 추가 시 빈 답·문법 오류 답으로 전체 수가 맞게 나오는지 확인.

## T-005 커밋 거부 뒤 staged 파일이 다음 커밋에 섞임
- 날짜 · 단계 · 영역: 11-18 · XB 2차 커밋 · infra
- 상태: 해결
### 발생 로그
record 커밋이 `env/cleanup.log` 때문에 훅에 거부됨 → 스크립트가 실패를 못 보고 계속 → 원장·실행 기록이 fix 커밋(3616f31)에 섞여 push.
### 상황 분석
실패 확인을 `git log` 를 부른 뒤에 해서 `$LASTEXITCODE` 가 0 으로 덮였다.
### 개선·조치
사용자 승인 후 4개 커밋으로 나눠 force-push (`backup/pre-split-20261118` 보존). 커밋 함수는 종료 코드를 즉시 저장하고 실패 시 `git reset` 후 중단.
### 재발 방지
위 커밋 함수만 쓴다. record 에는 원장·runs·reports 만 넣는다.

## T-004 MTP 초안 시도 0/0
- 날짜 · 단계 · 영역: 11-18 · X1 · engine
- 상태: 해결 (진단). 운영 선택은 Q11
### 발생 로그
X1 전 행에서 서버 `/metrics` drafts 0/0.
### 상황 분석
`q36_engine.cu:3730` 초안 조건 `mtp_d>0 && !needs_logits && !adm` — greedy 단독 요청만. 권장 샘플링에서는 시도 없음. greedy 프로브에서 158/198 수락, TG 154~162. `/metrics` 는 계측 누락(엔진 로그가 정답).
### 개선·조치
러너는 엔진 로그에서 읽고, 시도 0 은 '초안 시도 미기록'(NA). greedy 운영 여부는 B1.

## T-003 32K 에서 RAM 여유 약 0.7GB
- 날짜 · 단계 · 영역: 11-18 · X0 · env
- 상태: 보류 (Q9)
### 발생 로그
32K 로딩 시 엔진 private 35.6GB, 페이지 파일 자동 증가(최대 8GB).
### 개선·조치
X2 긴 입력에서 SSD 읽기·지연을 같이 본다. 문제 시 `--resident-budget-gib` · `--low-ram` 또는 페이지 파일 확대.

## T-002 VS Build Tools 가 `C:\Program` 에 설치됨
- 날짜 · 단계 · 영역: 11-18 · 환경 준비 · env
- 상태: 해결
### 상황 분석
`--installPath` 를 배열 인자로 넘겨 공백에서 갈라졌다.
### 개선·조치
제거 후 기본 경로 재설치(`scripts/fix-vs-buildtools.ps1`), `install-buildtools.ps1` 수정.

## T-001 conda 기본 채널 이용약관으로 환경 생성 실패
- 날짜 · 단계 · 영역: 11-18 · 환경 준비 · env
- 상태: 해결
### 개선·조치
사용자 선택으로 conda-forge 만 사용 (약관 미동의).
