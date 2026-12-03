"""Runtime hardware checks shared by the local inference services."""

import sys
from ctypes import CDLL, c_void_p
from functools import lru_cache


@lru_cache(maxsize=1)
def metal_available():
    if sys.platform != "darwin":
        return False

    try:
        metal = CDLL("/System/Library/Frameworks/Metal.framework/Metal")
        default_device = metal.MTLCreateSystemDefaultDevice
        default_device.restype = c_void_p
        return bool(default_device())
    except (AttributeError, OSError):
        return False
