"""A streaming Python client for Open Science Framework files."""

__version__ = "0.1.0a1"
__all__ = ["OSF", "__version__"]


def __getattr__(name):
    # Keep imports of the public, no-credentials reader independent.
    if name == "OSF":
        from .api import OSF
        return OSF
    raise AttributeError(name)
