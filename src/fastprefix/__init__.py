"""Fast shared prefix/suffix helpers for ``str`` and ``bytes``, plus a drop-in
``os.path.commonprefix`` replacement that doesn't emit a DeprecationWarning."""

from ._fastprefix import (
    commonprefix,
    find_shared_prefix,
    find_shared_prefix_bytes,
    find_shared_suffix,
    find_shared_suffix_bytes,
)

__all__ = [
    "commonprefix",
    "find_shared_prefix",
    "find_shared_prefix_bytes",
    "find_shared_suffix",
    "find_shared_suffix_bytes",
]
