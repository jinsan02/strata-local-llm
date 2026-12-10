# Strata Local LLM

16GB GPU 한 장에서 35B 로컬 코딩 워커에 어떤 일을 맡길 수 있는지 평가했습니다. 튜닝과 분리한 30개 과제를 각각 세 번 실행해 68/90회 통과했습니다.

[최종 보고서](https://github.com/jinsan02/strata-local-llm/wiki/최종-보고서) · [평가 설계](https://github.com/jinsan02/strata-local-llm/wiki/평가-설계) · [현재 상태](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/STATE.md) · [과제 데이터셋 (Hugging Face)](https://huggingface.co/datasets/haribomalibu/strata-coding-tasks)

## 1. 팀 소개

1인 프로젝트입니다. 사람이 목표 · 판정 규칙 · 채택 결정을 맡고, AI 에이전트 둘에게 역할을 나눠 맡겼습니다. 두 에이전트는 서로의 산출물을 보지 않도록 분리했습니다(최종 평가 출제자와 튜닝 담당).

| <img src="https://github.com/jinsan02.png" width="90"> | <img src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=anthropic&logoColor=white" height="28"> | <img src="https://img.shields.io/badge/Codex-412991?style=for-the-badge&logo=openai&logoColor=white" height="28"> |
| :---: | :---: | :---: |
| [**jinsan02**](https://github.com/jinsan02) | **Claude Code** | **Codex** |
| 목표 · 판정 규칙 설계, 채택 결정, 운영 승인 | 하네스 · 엔진 패치 구현, 측정 체인 운영, 기록 | 최종 평가 F1 출제(30과제), 검증 실패 과제 수정 |

## 2. 프로젝트 개요

| 항목 | 내용 |
| --- | --- |
| 프로젝트명 | **strata-local-llm** — 단일 소비자 GPU 위의 로컬 코딩 워커 |
| 한 줄 소개 | Qwen3.6-35B-A3B 를 [STRATA](https://github.com/Niko1221/Strata) 엔진으로 16GB GPU 에 올리고, 클라우드 에이전트가 작은 코딩 작업을 넘기면 파일 탐색 → 수정 → 테스트까지 하고 diff 를 돌려주는 워커를 만듭니다 |
| 필요성 (배경) | 로컬 LLM 튜닝 글은 많지만 대부분 몇 번 돌려 본 인상이나 처리량 숫자에서 끝납니다. 같은 설정도 실행마다 결과가 흔들려서(30회 중 ±4회), 작은 표본으로는 좋아진 건지 우연인지 가릴 수 없습니다. 또 튜닝에 쓴 과제로 성능을 말하면 과적합을 걸러낼 수 없습니다. 그래서 **모든 측정을 재현 가능한 데이터(원장)로 남기고, 미리 정한 규칙으로만 판정하는 실험 체계**가 먼저 필요했습니다 |
| 목표 | ① 정확도 우선: 정확도가 떨어지는 변경은 빨라도 버립니다 ② 판정 근거가 되는 데이터: 모든 실행을 모델 · 엔진 · 설정 해시와 함께 원장 1행으로 남깁니다 ③ 튜닝과 분리된 최종 평가로 실제 실력을 봅니다 |

## 3. 기술 스택

| 영역 | 기술 | 쓰임 |
| --- | --- | --- |
| **모델** | ![Qwen](https://img.shields.io/badge/Qwen3.6--35B--A3B-615CED?style=flat-square) ![GGUF](https://img.shields.io/badge/GGUF-UD--Q4__K__XL-555555?style=flat-square) | 35B MoE(활성 3B), 4비트 혼합 양자화 22.9GB |
| **추론 엔진** | ![STRATA](https://img.shields.io/badge/STRATA_v0.2.15-333333?style=flat-square) ![CUDA](https://img.shields.io/badge/CUDA_13.2-76B900?style=flat-square&logo=nvidia&logoColor=white) ![C++](https://img.shields.io/badge/C++-00599C?style=flat-square&logo=cplusplus&logoColor=white) | 소스 빌드(sm_120), 디코드 어텐션 커널 패치 E2 |
| **양자화** | ![llama.cpp](https://img.shields.io/badge/llama.cpp-quantize_·_imatrix-555555?style=flat-square) | BF16 → Q8_0 → imatrix → 맞춤 후보 4개(탈락) |
| **하네스 · 평가** | ![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white) ![pytest](https://img.shields.io/badge/pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![Chat Completions](https://img.shields.io/badge/Chat_Completions_API-412991?style=flat-square&logo=openai&logoColor=white) | navigate 루프 · 숨은 테스트 · 돌연변이 채점 |
| **워커 연동** | ![MCP](https://img.shields.io/badge/MCP-delegate__code__task-000000?style=flat-square) | 지휘자 → 로컬 워커 위임 |
| **운영** | ![Windows](https://img.shields.io/badge/Windows_11-0078D6?style=flat-square&logo=windows&logoColor=white) ![PowerShell](https://img.shields.io/badge/PowerShell-5391FE?style=flat-square&logo=powershell&logoColor=white) ![conda](https://img.shields.io/badge/conda--forge-44A833?style=flat-square&logo=anaconda&logoColor=white) | 무인 밤 체인(WMI) · 측정/사용자 모드 전환 |
| **기록 · 재현** | ![Git](https://img.shields.io/badge/Git_hooks-F05032?style=flat-square&logo=git&logoColor=white) ![TSV](https://img.shields.io/badge/LEDGER.tsv-append--only-1971C2?style=flat-square) | 원장 · 커밋 트레일러 검사 · 기록/코드 분리 |
| **시각화** | ![matplotlib](https://img.shields.io/badge/matplotlib-11557C?style=flat-square) ![Lucide](https://img.shields.io/badge/Lucide_icons-F56565?style=flat-square&logo=lucide&logoColor=white) | 차트 · 구조도 아이콘 (Tiny Lab 톤) |

| 장비 · 설정 | 값 |
| --- | --- |
| GPU · RAM | RTX 5070 Ti 16GB (sm_120) · RAM 32GB, 운영 중 VRAM 15.1GB · 남은 RAM 0.6~1.2GB |
| 운영 설정 | 모델 M0(`UD-Q4_K_XL` 양자화 파일) · 엔진 E2(디코드 어텐션 커널 패치) · 64K 문맥 · 노력치 high(한 작업에 쓰는 입력 · 도구 호출 상한) · 하네스 H12(최종 채택한 편집 · 검사 보정 묶음) + H13a(테스트 작성 과제에만 run_tests 도구) · 샘플링 card-coding(모델 카드의 코딩용 권장값) |

이 문서에 나오는 내부 이름은 아래와 같습니다. 실험마다 짧은 이름을 붙여 원장과 커밋에서 같은 이름으로 찾을 수 있게 했습니다.

| 이름 | 뜻 |
| --- | --- |
| 지휘자 · 워커 | 지휘자는 일을 쪼개고 검토하는 클라우드 에이전트(Claude Code 등), 워커는 이 저장소의 로컬 LLM 입니다 |
| M0 | 운영에 쓰는 모델 파일(Unsloth `UD-Q4_K_XL` 양자화). M1a · M1b 등은 직접 만든 양자화 후보입니다 |
| E1 · E2 · E3 | 엔진 변경. E1 = 이전 턴 계산을 저장해 다시 쓰는 턴 체크포인트, E2 = 디코드 어텐션을 GQA 커널로 바꾼 패치, E3 = E2 + 턴 체크포인트 |
| H0 ~ H12 | 하네스(모델에 도구를 주고 편집을 적용 · 검사하는 바깥 코드) 버전. H7 = 편집 위치를 너그럽게 맞추기, H9 = 줄마다 공백을 무시하고 맞추기, H12 = H9 + 이미 적용된 편집 · 문법을 깨는 편집 거절(H10) + 편집 뒤 정의되지 않은 이름 경고(H11). H13a = 테스트 작성 과제에서만 쓴 테스트를 돌려 볼 수 있는 run_tests 도구 |
| C1 | 같은 범위를 다시 읽으려 하면 안내만 하는 실험 |
| card-coding | 모델 카드가 코딩용으로 권장하는 샘플링 값 |
| 노력치 | low ~ xhigh. 한 작업에 허용하는 입력 토큰 문턱과 도구 호출 수 |
| X0 ~ X4 · XB | 측정 단계. X0 ~ X2 = 처리량, XB = 출력 예산, X3 = 튜닝용 코딩 과제 6개(packaging 저장소), X4 = 실제 클라이언트(Claude Code)로 써 보기 |
| Y 세트 | 실제로 맡길 일에 가까운 유형(버그 · 테스트 쓰기 · 리팩터링 등) 6과제. X3 와 다른 저장소도 씁니다 |
| F1 | 튜닝과 분리한 최종 평가. Codex 가 튜닝에 쓰지 않은 저장소 4개에서 30과제를 냈습니다 |
| Q1 | 양자화 후보 비교 단계 |

## 4. WBS

8일 동안 커밋 230개를 남겼습니다(커밋 메시지 규칙상 `record` = 측정 기록, `feat` = 기능, `docs` = 문서). 날짜별 상세는 [위키 · WBS](https://github.com/jinsan02/strata-local-llm/wiki/WBS)에 있습니다.

| 날짜 | 단계 | 주요 작업 | 커밋 |
| --- | --- | --- | ---: |
| 11-18 | 환경 · 기준선 | conda 환경 · 엔진 소스 빌드 · 모델 확보, 처리량 X0~X2, 출력 예산 XB, 하네스 첫 버전(0/5 → 4/5) | 82 |
| 11-19 | 하네스 탐색 | H0~H4 · C1 A/B, 30회 확인 규칙 확정, 무인 밤 체인(WMI) | 22 |
| 11-20 | 샘플링 · 양자화 준비 | card-coding 채택(9 → 16/30), BF16 · imatrix 보정 세트 | 19 |
| 11-21 | 양자화 · 편집 보강 | Q1 후보 4개 탈락 → M0 유지, H7 채택 | 37 |
| 11-22 | 문맥 · 엔진 | 64K + 노력치 high(21/30), 엔진 턴 체크포인트 E1(보류), 저장소 공개 | 21 |
| 11-23 | 엔진 · 새 세트 | E2 커널 채택(디코드 최대 +97%), H9 채택(24/30), Y 세트 | 23 |
| 11-24 | 실사용 · 출제 | X4 실제 클라이언트, E3 판정, F1 30과제 출제 · 검증, 워커 위임 규칙 | 19 |
| 11-25 | 최종 평가 | H12 채택, F1 90회(68/90), 채점기 수정 · 재실행, 보고서 | 7 |
| 11-26 ~ 12-08 | 실사용 · 후속 개선 | 위임 비용 실측, 지휘자 A/B, 채점기 무결성 수정, H13a(테스트 작성 8/30 → 27/30) · 워커 반영 | 53 |
| 12-08 ~ 12-10 | 무학습 강화학습 H15 | 학습 세트 24과제 · 지침 주입(`--playbook`), 허깅페이스 데이터셋 공개, ACE 기각(X3 15/23 vs 17/23) · TF-GRPO 기각(16/30 vs 26/30) → H15 종료, 블루스크린 조치 | 6 |

## 5. 요구사항 명세

관점별 요구사항과 판정 기준입니다. 상세(근거 · 측정 방법)는 [위키 · 요구사항 명세](https://github.com/jinsan02/strata-local-llm/wiki/요구사항-명세)에 있습니다.

| ID | 관점 | 요구사항 | 판정 기준 | 결과 |
| --- | --- | --- | --- | --- |
| R1 | 사용자 | 클라우드 에이전트가 작은 코딩 작업을 로컬 워커에 넘기고 diff · 테스트 결과를 받습니다 | MCP 도구 한 번 호출로 끝까지 | 완료 (`delegate_code_task`) |
| R2 | 정확도 | 정확도가 떨어지는 변경은 채택하지 않습니다 | 같은 seed 30회 짝 비교, 대조 −1 이내 · 회귀 증가 없음 | 변경 21개 판정(채택 6 · 보류 2 · 기각 13), 12-08 H13a 채택 · H15 ACE · TF-GRPO 기각 |
| R3 | 데이터 | 모든 측정은 재현 가능한 원장 1행으로 남깁니다 | 모델 sha256 · 엔진 커밋 · 설정 해시 · 결과, 커밋 훅이 검사 | 원장 1,554행 |
| R4 | 평가 분리 | 최종 평가는 튜닝과 분리된 과제로 한 번 합니다 | 튜닝에 안 쓴 저장소, 다른 에이전트 출제, 튜닝 담당은 내용 비공개 | F1 68/90 |
| R5 | 자원 | 16GB VRAM · 32GB RAM 에서 64K 문맥으로 운영합니다 | OOM 없음, 서버 기동 · 응답 | VRAM 15.1GB · RAM 여유 0.6~1.2GB |
| R6 | 엔진 | 엔진 변경은 출력이 같거나(손실 없음) 품질 관문을 통과해야 합니다 | parity 비교 · 숨은 테스트 합 95% 이상 | E2 채택, E1 · E3 보류 · 미채택 |
| R7 | 보안 | 모델 셸은 인터넷 · 임의 인터프리터를 쓸 수 없고, 서버는 루프백 + API 키로만 엽니다 | 허용 목록 · 프록시 · 실행 기록 감사 | 위반 1건 감사로 적발 · 무효 처리 |

## 6. 실험 데이터 모델 (ERD)

<img src="https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/diagrams/03_data_model.png" width="900">

원장 한 행은 한 과제 × 한 회차 × 한 설정입니다. 설명은 [위키 · 실험 데이터 모델](https://github.com/jinsan02/strata-local-llm/wiki/실험-데이터-모델)에 있습니다.

## 7. 주요 프로시저

<img src="https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/diagrams/01_architecture.png" width="900">

측정 한 회가 과제에서 원장 · 판정까지 가는 데이터 흐름은 [위키 · 데이터 흐름](https://github.com/jinsan02/strata-local-llm/wiki/데이터-흐름), 최종 평가의 분리 구조는 [위키 · 평가 설계](https://github.com/jinsan02/strata-local-llm/wiki/평가-설계)에서 볼 수 있습니다. 그림 원본(`.excalidraw`)은 [`reports/figures/diagrams/`](https://github.com/jinsan02/strata-local-llm/tree/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/diagrams/)에 있어 [excalidraw.com](https://excalidraw.com) 에서 열어 고칠 수 있습니다.

## 8. 수행 결과

### 8-1. 같은 모델로 16/30 → 24/30

![기준 조합의 변화](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/06_baseline_progress.png)

모델 파일은 처음부터 끝까지 그대로입니다. 실패 로그를 유형별로 세어 원인을 좁히고(편집 적용 실패 · 도구 호출 수 부족), 원래 실패할 경우에만 동작하는 보정을 넣었습니다. 점선은 튜닝에 쓰지 않은 저장소로 잰 최종 평가(68/90)입니다.

### 8-2. 30회 짝 비교로 판정한 변경 19개

![채택 · 보류 · 기각](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/09_decisions.png)

빈 원은 같은 seed 의 대조군, 색 점은 후보입니다. 15회 · 9회 탐색에서 좋아 보였던 후보가 30회에서 뒤집힌 일이 세 번 있어서, 판정은 30회 짝 비교와 미리 정한 문턱으로만 했습니다. 속도 이득이 확실한 엔진 변경(E1 · E3)도 품질 관문을 넘지 못해 쓰지 않았습니다. 그림 뒤에 12-08 H13a 채택(8-6)과 H15 ACE · TF-GRPO 기각(8-8)이 더해져 21개입니다.

### 8-3. 최종 평가 F1: 68/90 (75.6%)

> **12-07 정정**: 12-06 에 이 절을 65/90 (72.2%) 으로 고쳤던 것은 잘못이었습니다. f6 attrs 테스트 작성 과제 3회의 9/10 · 8/10 · 9/10 은 숨은 테스트 수가 아니라 심은 버그(돌연변이) 10개 중 잡은 수이고, 통과 기준(10개 중 7개 이상)을 넘은 정상 통과입니다. '실행되지 않은 테스트' 는 확인된 적이 없습니다(점검 스크립트가 과제 종류를 구분하지 않아 생긴 오해). 12-06 의 새 돌연변이 규칙(실제 실패만 잡음으로 셈)에서 결과가 달라지는지는 옛 실행 기록에 편집 원문이 없어 다시 채점할 수 없고, 달라진다는 증거도 없습니다. [채점기 무결성 점검 4절](https://github.com/jinsan02/strata-local-llm/blob/main/docs/grader-integrity-20261206.md)

![F1 유형별](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/07_f1_by_type.png)

튜닝에 쓰지 않은 저장소 4개(attrs · click · dateutil · pluggy)에서 Codex 가 30과제를 만들고, 검증기(기준 실패 · 참조 통과 · 두 번 같은 결과 등)를 통과한 것만 3회씩 돌렸습니다. 버그 보고 · 실패 테스트 고치기는 34/36, 테스트 작성은 5/12였습니다. 테스트 작성의 실패 7회 중 6회는 편집도 성공하고 기존 테스트도 깨지지 않았지만, 새로 쓴 테스트가 일부러 심은 버그(돌연변이)를 하나도 잡지 못했습니다. 돌아가기는 하지만 동작을 충분히 확인하지 못하는 테스트를 쓴다는 뜻입니다. 이 약점은 12-08 H13a 로 고쳤습니다(8-6). F1 은 한 번만 보는 시험이라 다시 재지 않았습니다. 이 결과로 워커에 넘길 일과 넘기지 않을 일을 나눴고, 테스트 작성은 지휘자가 직접 하거나 결과를 꼼꼼히 검토합니다. 상세는 [위키 · F1 최종 평가](https://github.com/jinsan02/strata-local-llm/wiki/F1-최종-평가)에 있습니다.

### 8-4. 엔진 변경 E2: 긴 문맥 생성 속도 최대 2배

![E2 디코드 속도](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/08_e2_decode_speed.png)

디코드 어텐션을 GQA 커널로 바꾼 변경입니다. 출력이 원본 엔진과 비트 단위로 같음을 확인(parity 10/10, 긴 프롬프트 3/3)한 뒤 품질 재측정 없이 채택했습니다.

### 8-5. 실사용 평가: 로컬 워커는 클라우드 토큰을 아끼나

F1 뒤에 이 저장소의 실제 할 일로 지휘자(Claude Code) + 로컬 워커를 써 보고, 같은 성격의 작업을 직접 한 것과 비교했습니다. 클라우드 토큰은 추정이 아니라 Claude Code 세션 기록의 `usage` 를 구간별로 합산한 실측입니다(단가 비율 환산은 참고값).

| 사용법 | 클라우드 비용 (위임 ÷ 직접) | 시간 | 결과 |
| --- | --- | --- | --- |
| 실사용 시연: STRATA 할 일 5건 | 추정만 함 | — | 위임 티켓 5개 done 5/5, 1건은 위임 전 확인이 거절 |
| 짧은 명세로 1티켓씩 위임 (6 대 6) | 1.06 (+6%) | 2.8배 | 6/6 done |
| 읽기 요약을 1질문씩 위임 (6쌍) | 1.34 (+34%) | 11배 | 맞음 4 · 부분 1 · 틀림 1 (직접 6/6) |
| **티켓 6개를 묶어 한 번에 위임** | **0.55 (−45%)** | 3.8배 (대기 포함) | 직접과 같음 |

클라우드 비용의 약 80% 는 요청마다 대화 전체를 다시 읽는 캐시 읽기였습니다. 그래서 비용을 정하는 것은 쓰는 양이 아니라 **요청 횟수**입니다. 몇 줄짜리 일을 하나씩 맡기면 요청 수가 직접 할 때와 같아 아낄 것이 없고, 독립된 티켓을 묶어 맡기고 한 번에 검토할 때 비로소 줄었습니다(`scripts/worker/batch.py`). 상세: [`docs/route-demo-20261126.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/route-demo-20261126.md) · [`docs/usage-measure-20261126.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/usage-measure-20261126.md) · [`docs/read-batch-measure-20261126.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/read-batch-measure-20261126.md).

### 8-6. 테스트 작성 개선 H13a: 8/30 → 27/30

F1 의 약점이던 테스트 작성을 따로 고쳤습니다. 실패 기록을 보면 거의 모두 '쓴 테스트가 원본 코드에서 이미 실패' 해서 심은 버그를 하나도 못 잡은 경우였습니다. 기대값을 확인하지 않고 짐작해 적은 것입니다. 그래서 테스트 작성 과제에서만 쓴 테스트를 돌려 볼 수 있는 run_tests 도구를 주었습니다(11-24 에 모든 과제에 줬을 때는 기능 구현 과제가 24 → 21/30 으로 떨어져 버렸던 도구입니다).

| 측정 (seed 42~46, 짝 비교) | 대조 H12 | H13a |
| --- | --- | --- |
| T 세트: 테스트 작성 6과제 × 5회 (새로 만든 튜닝 세트) | 8/30 | **27/30** (대조만 통과 0회 · H13a 만 통과 19회) |
| 잡은 돌연변이 | 68/260 | **222/260** |
| 회당 시간 중앙값 | 3.7분 | **2.6분** |
| Y3 (H13 전부터 있던 테스트 작성 과제) | 0/5 | **3/5** |

다른 과제는 도구 목록이 바뀌지 않아 X3 23/30 은 그대로이고, Y 는 24 → 27/30 이 됩니다(Y3 만 다시 잼). 워커도 테스트 작성 티켓에만 이 도구를 씁니다. 남은 실패 5건은 확인 없이 끝내기 3(마지막 편집 뒤 다시 돌리지 않음 2 · 실패를 본 채 끝냄 1), 도구 호출 상한 2 입니다. 결과 보고서: [`docs/h13-results-20261208.md`](docs/h13-results-20261208.md), 설계와 판정 기준: [`docs/h13-plan-20261207.md`](docs/h13-plan-20261207.md).

### 8-7. 측정 운영 화면

![원장 누적](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/10_ledger_growth.png)

8일 동안 원장에 쌓인 측정은 1,554회입니다. 회색 띠(밤)에도 WMI 로 띄운 체인이 계속 돌았습니다. 측정 중에는 추적 경로를 건드리지 않고, 끝나면 측정 모드에서 사용자 모드로 자동 전환합니다.

![F1 체인 타임라인](https://raw.githubusercontent.com/jinsan02/strata-local-llm/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/reports/figures/11_f1_timeline.png)

F1 체인 하루(09:01~17:29)의 실행 90회입니다. 막대 하나가 실행 한 번이고 색은 통과(파랑) · 실패(주황)입니다. 저장소 사이 빈칸은 서버 재기동입니다. 마지막 click 1회는 채점기가 UTF-8 이 아닌 출력에서 죽어 기록이 빠진 것을 고친 뒤 같은 seed 로 다시 돌린 것입니다.

체인 로그 일부입니다(과제 내용 없이 진행 · 자원 상태만 찍습니다):

```text
[f1] start 2026-11-25T09:01:26 commit 9b2e80d engine E2 reps 3 h10 True h11 True
[f1] attrs 과제 8개
[g3] harness H12 prefix f1 edit-apply lenient ctx 65536 effort high h9 True task-set final-attrs h10 True h11 True
[g3] M0 loaded=True load_s=68 slots=42 vram_mib=15071 free_ram_gb=1.24
[g3] M0 rep 1 2026-11-25T09:03:45
[g3] M0 rep 1 end 2026-11-25T09:35:39
...
[f1] attrs end 2026-11-25T10:35:31
[f1] click 과제 8개
[g3] M0 loaded=True load_s=62 slots=42 vram_mib=15071 free_ram_gb=0.95
```

### 8-8. 무학습 강화학습 H15 와 공개 데이터셋

모델 가중치는 그대로 두고, 굴려 본 결과에서 글로 된 지침(플레이북)을 만들어 프롬프트에 넣는 방법 3개(ACE · Training-Free GRPO · GEPA)를 같은 틀에서 비교했습니다. 평가 세트를 외우지 않게 학습 세트 24과제를 따로 만들었습니다(SWE-smith 방식으로 기존 함수에 버그를 심고 깨지는 기존 테스트를 숨은 테스트로 씀). 첫 방법 ACE 는 지침 27개를 만들었지만 X3 에서 15/23 으로 대조 17/23 보다 낮아 기각했습니다. 지침이 '먼저 추적하고 다시 읽어라' 같은 일반론이 많아 읽기만 늘고 편집 없이 끝난 실패가 늘었고, 반성 모델이 하네스에 없는 도구를 지어내기도 했습니다. 상세는 [`docs/h15-ace-results-20261208.md`](docs/h15-ace-results-20261208.md)에 있습니다.

두 번째 TF-GRPO 는 같은 과제를 4번씩 굴려 성공한 시도와 실패한 시도를 비교하고, 경험을 12개 · 160자로 제한하며 없는 도구 이름은 거르게 고쳤습니다. 그래도 X3 16/30 으로 같은 날 다시 잰 기준선 26/30 보다 10회 낮았습니다(짝 0:10). 경험 3개가 모두 테스트 작성 과제에서 나와 X3 에는 주어지지 않는 `run_tests` 를 쓰라고 했고, 모델은 탐색만 늘리다 편집 없이 끝나는 일이 늘었습니다. 두 방법 모두 기준 이하라 미리 정한 멈춤 기준에 따라 세 번째 GEPA 는 하지 않고 H15 를 닫았습니다. 이 규모의 로컬 모델에서는 스스로 뽑은 글 지침이 도움이 되지 않았고, 평가와 맞지 않는 지침 한 줄이 길이보다 더 크게 해를 끼쳤습니다. 상세는 [`docs/h15-tfg-results-20261210.md`](docs/h15-tfg-results-20261210.md)에 있습니다.

튜닝 · 학습에 쓴 과제 42개(X3 · Y · T · H15 학습 세트, 최종 평가 F1 제외)는 허깅페이스 데이터셋 [`haribomalibu/strata-coding-tasks`](https://huggingface.co/datasets/haribomalibu/strata-coding-tasks)(Apache-2.0)로 공개했습니다. 과제마다 고정 커밋 · 버그 패치 · 참조 해답 · 숨은 테스트(또는 돌연변이)가 들어 있어 자동 채점할 수 있습니다.

## 9. 회고

15회 비교에서 앞서던 후보가 30회까지 측정하자 뒤집힌 일이 세 번 있었습니다.  
이후에는 몇 번 실행하고 어떤 차이를 채택할지 먼저 정했습니다.  
같은 모델도 하네스를 조정하자 튜닝 과제 통과가 16/30에서 24/30으로 달라져, 최종 판단에는 따로 남겨 둔 과제를 썼습니다.

---

<details>
<summary><b>저장소 구조 · 규칙</b></summary>

| 경로 | 내용 |
| --- | --- |
| [`STATE.md`](https://github.com/jinsan02/strata-local-llm/blob/main/STATE.md) | 현재 위치 · 결정 기록 |
| [`experiments/LEDGER.tsv`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/experiments/LEDGER.tsv) | 원장 (append-only, 스키마 [`docs/LEDGER_SCHEMA.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/LEDGER_SCHEMA.md)) |
| [`scripts/bench/`](https://github.com/jinsan02/strata-local-llm/tree/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/scripts/bench/) | 하네스 `run_x3.py` · 체인 · 자체 점검 |
| [`scripts/worker/`](https://github.com/jinsan02/strata-local-llm/tree/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/scripts/worker/) | MCP 워커 |
| [`docs/`](https://github.com/jinsan02/strata-local-llm/tree/main/docs/) | 실험별 설계 · 결과, [`TROUBLESHOOTING.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/TROUBLESHOOTING.md) |
| [`reports/`](https://github.com/jinsan02/strata-local-llm/tree/main/reports/) | 요약 · 그림 (`figures/plots.py` · `plots2.py` 로 다시 그림) |

규칙 본문은 [`docs/RULES.md`](https://github.com/jinsan02/strata-local-llm/blob/fed5bd76cb9cfe2dee39d3af6f2eececca5d3b40/docs/RULES.md) 한 곳에만 있습니다. 측정 기준 · 채점기 · 기준선을 바꿔서 수치를 올리지 않습니다. 결과는 원장에 코드가 쓰고, `record` 커밋에 코드를 섞지 않습니다. 비밀값과 최종 평가 과제는 커밋하지 않습니다.
</details>
