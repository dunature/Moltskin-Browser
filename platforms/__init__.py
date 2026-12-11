"""Compatibility shim forwarding to ``moltskin._platforms.__init__``."""

import sys as _sys
import moltskin._platforms as _impl

_sys.modules[__name__] = _impl
