모든 59개 테스트가 통과했습니다. 기존 테스트(`test_pylock.py`)도 함께 112개 전체가 통과합니다.

### 작성 내용 요약

`tests/test_h15_t03_from_dict.py`에 `Package._from_dict`의 동작을 검증하는 테스트 59개를 작성했습니다:

- **Required fields**: `name` 필수, 정규화된 이름 필요
- **Optional scalar fields**: `version`, `requires_python`, `marker`, `index`, `dependencies`, `tool` — 타입 변환과 None 기본값
- **VCS source**: `PackageVcs._from_dict` — 필수 필드(`type`, `commit-id`), path/url 검증
- **Directory source**: `PackageDirectory._from_dict` — 필수 `path`
- **Archive source**: `PackageArchive._from_dict` — 필수 `hashes`, path/url 검증
- **Sdist**: `PackageSdist._from_dict` — 필수 `hashes`, path/url 검증
- **Wheels**: `PackageWheel` 시퀀스 — `hashes` 필수, filename name/version 일치 검증
- **Attestation identities**: `kind` 필수 필드 검증
- **Source mixing**: sdist/wheels와 direct source(vcs/directory/archive) 혼합 금지, 직접 소스 정확히 1개 필요
- **`is_direct` property**: 직접 소스 vs 배포 파일 구분