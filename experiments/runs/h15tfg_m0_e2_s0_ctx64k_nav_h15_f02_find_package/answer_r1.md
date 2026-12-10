src/flask/scaffold.py의 `find_package` 함수를 구현했습니다.
`_find_package_path`를 호출하여 패키지의 경로를 찾은 뒤, 해당 경로가 `sys.prefix` 안에 있는지 확인하여 `(prefix, package_path)`를 반환합니다.
`sys.prefix` 안에 있다면 `prefix`는 `sys.prefix`가 되고, 그렇지 않으면 `None`이 됩니다.