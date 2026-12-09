The implementation is complete. I added the `bump(part: str) -> Version` method to the `Version` class in `src/packaging/version.py`. The method:

- Accepts `"major"`, `"minor"`, or `"micro"` as `part` values
- Increments the corresponding release element by 1 and zeros out all subsequent elements
- Pads the release tuple with zeros if needed (e.g., `1` → micro → `1.0.1`)
- Preserves the epoch
- Discards pre-release, post-release, dev, and local segments
- Raises `ValueError` for invalid `part` values
- Returns a new `Version` object without modifying the original