"""
Progress bar optimized for redirected output (no carriage return support).

Instead of overwriting the progress bar, appends one block character per 1%
progress. This is ideal when output is being redirected to a file or piped
to another process where carriage return has no effect.

Usage:
>>> from tqdm.contrib.redirect import tqdm, trange
>>> for i in trange(100):
...     ...
"""
import sys

from ..std import tqdm as std_tqdm

__author__ = {"github.com/": ["gmartinn"]}
__all__ = ['tqdm_redirect', 'tqdm', 'trange']


class tqdm_redirect(std_tqdm):
    """
    Progress bar that appends characters instead of overwriting.

    Outputs one block character (█) per 1% progress, making it suitable
    for redirected output where carriage return doesn't work.
    """

    def __init__(self, *args, **kwargs):
        """
        Initialize the redirect-friendly progress bar.

        Parameters
        ----------
        All standard tqdm parameters are supported.
        """
        # Disable terminal status_printer by setting gui=True
        kwargs.setdefault('gui', True)
        super().__init__(*args, **kwargs)

        self._last_percent = 0  # Start at 0, print blocks for 1-100%
        self._header_printed = False
        self._bar_char = '█'
        self._bar_width = 100  # One character per percent

        # Print the initial lines
        self._print_header()

    def _print_header(self):
        """Print the scale reference line and progress line prefix."""
        if not self._header_printed and not self.disable:
            # Format total for display
            total_str = str(self.total) if self.total is not None else '?'

            # Create the scale reference line: "? / 200    |<100 spaces>|"
            # Pad to align the pipe with "% complete |"
            prefix = f"? / {total_str}"
            # "% complete " is 11 chars, so pad prefix to 11 chars
            prefix = prefix.ljust(11)
            scale_line = f"{prefix}|{' ' * self._bar_width}|\n"

            # Progress line prefix
            progress_prefix = "% complete |"

            self.fp.write(scale_line)
            self.fp.write(progress_prefix)
            self.fp.flush()
            self._header_printed = True

    def _get_current_percent(self):
        """Calculate current percentage (0-100)."""
        if self.total is None or self.total == 0:
            return 0
        return int(100 * self.n / self.total)

    def display(self, msg=None, pos=None):
        """
        Append block characters for each new percent completed.

        Unlike the standard tqdm display which overwrites, this appends
        one █ character per 1% progress.
        """
        if self.disable:
            return False

        current_percent = self._get_current_percent()

        # Print blocks for each new percent
        if current_percent > self._last_percent:
            blocks_to_print = current_percent - self._last_percent
            self.fp.write(self._bar_char * blocks_to_print)
            self.fp.flush()
            self._last_percent = current_percent

        return True

    def close(self):
        """Cleanup and finalize the progress bar."""
        if self.disable:
            return

        # Fill remaining blocks if we haven't reached 100%
        current_percent = self._get_current_percent()
        if current_percent > self._last_percent:
            blocks_to_print = current_percent - self._last_percent
            self.fp.write(self._bar_char * blocks_to_print)
            self._last_percent = current_percent

        # Print closing pipe and newline
        if self._header_printed:
            self.fp.write("|\n")
            self.fp.flush()

        # Mark as disabled to prevent double-close
        self.disable = True

        # Cleanup instance tracking
        self._decr_instances(self)

    def clear(self, nolock=False):
        """No-op for redirect mode (can't clear appended output)."""
        pass

    def reset(self, total=None):
        """Reset the progress bar for reuse."""
        self._last_percent = 0
        self._header_printed = False
        super().reset(total)
        self._print_header()


# Convenience aliases
tqdm = tqdm_redirect


def trange(*args, **kwargs):
    """Shortcut for tqdm_redirect(range(*args), **kwargs)."""
    return tqdm(range(*args), **kwargs)
