"""
Automatically choose between `tqdm.contrib.redirect` and `tqdm.auto`.

When output is being redirected (not a TTY), uses the append-only redirect
backend. Otherwise, uses the standard auto backend (which handles notebook
detection).

Usage:
>>> from tqdm.contrib.autoredirect import trange, tqdm
>>> for i in trange(10):
...     ...

This is useful when you want your script to work both interactively
(with the standard updating progress bar) and when piped/redirected
(with the append-only progress bar).
"""
import sys

from ..auto import tqdm as auto_tqdm
from .redirect import tqdm as redirect_tqdm

__all__ = ["tqdm", "trange"]


def _is_redirected(file):
    """Check if file is being redirected (not a TTY)."""
    if file is None:
        file = sys.stderr
    return hasattr(file, "isatty") and not file.isatty()


class tqdm(auto_tqdm):
    """
    Automatically choose between redirect and standard tqdm.

    When the output file is not a TTY (i.e., being redirected to a file
    or pipe), uses tqdm.contrib.redirect for append-only output.
    Otherwise, uses tqdm.auto for standard behavior.
    """

    def __new__(cls, *args, **kwargs):
        # Determine the output file
        file = kwargs.get('file', None)
        if file is None:
            file = sys.stderr

        # Check if explicitly disabled
        disable = kwargs.get('disable', None)

        # If not explicitly disabled and output is redirected, use redirect backend
        if disable is not True and _is_redirected(file):
            # Use redirect backend
            return redirect_tqdm(*args, **kwargs)
        else:
            # Use standard auto backend
            instance = super().__new__(cls)
            return instance


def trange(*args, **kwargs):
    """
    A shortcut for `tqdm.contrib.autoredirect.tqdm(range(*args), **kwargs)`.
    """
    return tqdm(range(*args), **kwargs)
