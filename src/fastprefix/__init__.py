"""Fast shared prefix/suffix helpers for ``str``, plus a drop-in
``os.path.commonprefix`` replacement that doesn't emit a DeprecationWarning."""

from ._fastprefix import commonprefix, find_shared_prefix, find_shared_suffix

__all__ = ["commonprefix", "find_shared_prefix", "find_shared_suffix"]
