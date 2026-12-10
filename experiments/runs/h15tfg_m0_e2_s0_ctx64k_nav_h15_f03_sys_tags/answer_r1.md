### EDIT: src/packaging/tags.py
<<<<<<< SEARCH
    raise NotImplementedError
=======
    name = interpreter_name()
    if name == "cp":
        yield from cpython_tags(warn=warn)
    elif name == "pp":
        yield from generic_tags("pp", warn=warn)
        yield Tag("pp3", "none", "any")
    else:
        yield from generic_tags(warn=warn)
    yield from compatible_tags()
>>>>>>> REPLACE