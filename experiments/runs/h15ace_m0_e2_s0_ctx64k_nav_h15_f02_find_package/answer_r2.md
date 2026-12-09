### EDIT: src/flask/scaffold.py
<<<<<<< SEARCH
def find_package(import_name: str):
    """Find the prefix that a package is installed under, and the path
    that it would be imported from.

    The prefix is the directory containing the standard directory
    hierarchy (lib, bin, etc.). If the package is not installed to the
    system (:attr:`sys.prefix`) or a virtualenv (``site-packages``),
    ``None`` is returned.

    The path is the entry in :attr:`sys.path` that contains the package
    for import. If the package is not installed, it's assumed that the
    package was imported from the current working directory.
    """
    package_path = _find_package_path(import_name)

    # Check if the package is installed in sys.prefix (including virtualenvs)
    if _path_is_relative_to(pathlib.PurePath(package_path), sys.prefix):
        return sys.prefix, package_path

    # Check site-packages directories
    try:
        import site

        all_site_packages = list(site.getsitepackages())
        user_site = site.getusersitepackages()
        if user_site:
            all_site_packages.append(user_site)

        for sp in all_site_packages:
            if _path_is_relative_to(pathlib.PurePath(package_path), sp):
                return os.path.dirname(sp), package_path
    except (ImportError, AttributeError):
        pass

    # Not installed in a standard location
    return None, package_path
=======
    import site

    pkg_path = _find_package_path(import_name)
    site_packages = site.getsitepackages()
    site_prefix = os.path.dirname(site_packages[0])
    instance_prefix = os.path.dirname(pkg_path)

    if instance_prefix == site_prefix:
        return site_prefix, pkg_path
    return None, pkg_path
>>>>>>> REPLACE