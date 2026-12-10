`src/flask/scaffold.py`의 `find_package` 함수를 구현했다.

- `_find_package_path(import_name)`를 호출하여 패키지 경로를 찾는다.
- 해당 경로에서 `site-packages` 디렉토리가 있는지 상위 디렉토리까지 올라가며 확인한다.
- `site-packages`를 찾으면 그 부모 디렉토리(prefix)와 패키지 경로를 `(prefix, package_path)`로 반환한다.
- `site-packages`를 찾지 못하면 `(None, package_path)`를 반환한다.

이로써 `app.py`의 `instance_path` 속성이 시스템 설치 시 `prefix/var/<name>-instance`, 비시스템 설치 시 `<package_path>/instance` 경로를 올바르게 계산한다.