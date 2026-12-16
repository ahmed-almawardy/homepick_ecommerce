"""Select the native implementation once at worker startup."""
import os

if os.getenv("NOVA_DISABLE_CYTHON") == "1":
    from . import commerce as engine
else:
    try:
        from . import _commerce as engine
    except ImportError:
        from . import commerce as engine

COMPILED = engine.__name__.endswith("._commerce")
