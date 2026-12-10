### EDIT: src/packaging/utils.py
<<<<<<< SEARCH
      .. versionchanged:: 26.3
         Raises :class:`InvalidWheelFilename` when an interpreter component is
         not an identifier, a tag set component is empty, or the project name is
         empty.
      """
=======
      .. versionchanged:: 26.3
         Raises :class:`InvalidWheelFilename` when an interpreter component is
         not an identifier, a tag set component is empty, or the project name is
         empty.

      .. versionchanged:: 26.4
         Added the *platforms* parameter.
      """
>>>>>>> REPLACE

### EDIT: src/packaging/utils.py
<<<<<<< SEARCH
      except InvalidTag:
          raise InvalidWheelFilename(
              f"Invalid wheel filename (invalid tag component): {filename!r}"
          ) from None
      return (name, version, build, tags)
=======
      except InvalidTag:
          raise InvalidWheelFilename(
              f"Invalid wheel filename (invalid tag component): {filename!r}"
          ) from None

      if platforms is not None:
          if isinstance(platforms, str):
              raise TypeError(
                  f"platforms must be an iterable of strings, not str"
              )
          normalized_platforms = frozenset(
              _normalize_platform_string(p) for p in platforms
          )
          platform_tags = frozenset(tag.platform for tag in tags)
          if "any" not in platform_tags and not platform_tags.isdisjoint(
              normalized_platforms
          ):
              pass
          elif "any" in platform_tags:
              pass
          else:
              raise InvalidWheelFilename(
                  f"Invalid wheel filename (platform tags do not match "
                  f"any of the specified platforms): {filename!r}"
              )

      return (name, version, build, tags)
>>>>>>> REPLACE