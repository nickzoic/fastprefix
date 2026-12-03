"""Fast shared prefix/suffix and longest-common-substring helpers for ``str``
and ``bytes``, plus a drop-in ``os.path.commonprefix`` replacement that
doesn't emit a DeprecationWarning."""

from ._fastprefix import (
    CommonSubstringIndex,
    commonprefix,
    find_longest_common_substring,
    find_longest_common_substring_bytes,
    find_shared_prefix,
    find_shared_prefix_bytes,
    find_shared_prefix_many,
    find_shared_suffix,
    find_shared_suffix_bytes,
    find_shared_suffix_many,
    longest_common_substring,
)

__all__ = [
    "CommonSubstringIndex",
    "commonprefix",
    "find_longest_common_substring",
    "find_longest_common_substring_bytes",
    "find_shared_prefix",
    "find_shared_prefix_bytes",
    "find_shared_prefix_many",
    "find_shared_suffix",
    "find_shared_suffix_bytes",
    "find_shared_suffix_many",
    "longest_common_substring",
]
