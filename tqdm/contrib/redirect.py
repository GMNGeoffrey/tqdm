"""
Progress bar optimized for redirected output (no carriage return support).

Instead of overwriting the progress bar, appends one block character per
percent of progress. This is ideal when output is being redirected to a file
or piped to another process where carriage return has no effect.

Usage:
>>> from tqdm.contrib.redirect import tqdm, trange
>>> for i in trange(100):
...     ...
"""
from ..std import tqdm as std_tqdm

__author__ = {"github.com/gmngeoffrey"}
__all__ = ['tqdm_redirect', 'tqdm', 'trange']

# Default fill characters
BAR_CHAR_UTF = '█'
BAR_CHAR_ASCII = '#'

# Default bar width when terminal width cannot be detected (redirected output)
DEFAULT_BAR_WIDTH = 100

# Approximate space needed for rate suffix: " [MM:SS, 123.45it/s]" ≈ 20 chars
RATE_SUFFIX_WIDTH = 20


class tqdm_redirect(std_tqdm):
    """
    Progress bar that appends characters instead of overwriting.

    Outputs block characters as progress increases, making it suitable
    for redirected output where carriage return doesn't work.

    Supports most standard tqdm parameters:
    - total, initial: control the range
    - ncols: total width of output (auto-detected, fallback bar width: 100)
    - ascii: use ASCII characters instead of unicode
    - desc: description shown in the header (must be set at init)
    - disable: disable output entirely
    - file: output destination
    - mininterval, maxinterval, miniters: time-based throttling

    Limitations (due to append-only output):
    - set_description() after init has no effect
    - set_postfix() after init has no effect
    - clear() is a no-op
    - Nested bars not supported
    """

    def __init__(self, *args, **kwargs):
        """
        Initialize the redirect-friendly progress bar.

        Parameters
        ----------
        All standard tqdm parameters are supported.
        """
        # We need to set this first because super().__init__ calls display
        self._header_printed = False
        super().__init__(*args, **kwargs)

        # If disabled, skip initialization
        if self.disable:
            return

        # Select fill character based on ascii parameter
        if self.ascii:
            if isinstance(self.ascii, str):
                # Custom charset string provided - use last character
                self._bar_char = self.ascii[-1]
            else:
                # Use default ASCII character
                self._bar_char = BAR_CHAR_ASCII
        else:
            self._bar_char = BAR_CHAR_UTF

        self.previous_bar_pos = 0

        # Build prefix strings for header and progress lines
        total_str = str(self.total) if self.total is not None else '?'
        desc_str = f"{self.desc}: " if self.desc else ""
        self._header_prefix = f"{desc_str}? / {total_str} "
        self._progress_prefix = f"{desc_str}% complete "
        len_prefix = max(len(self._progress_prefix), len(self._header_prefix))

        # Calculate bar width based on ncols (if detected) or use default
        # Reserve space for: prefix + "|" + bar + "|" + rate_suffix
        if self.ncols is not None:
            # ncols specified or detected from terminal
            self._bar_width = max(1, self.ncols - len_prefix - 2 - RATE_SUFFIX_WIDTH)
        else:
            # ncols not detected (redirected output): use default bar width
            self._bar_width = DEFAULT_BAR_WIDTH

        # Pad header prefix to align with progress prefix
        self._header_prefix = self._header_prefix.ljust(len_prefix)
        self._progress_prefix = self._progress_prefix.ljust(len_prefix)

        # Print the header (scale reference line and progress line prefix)
        self._print_header()

    def _format_rate(self):
        """Format the rate string like standard tqdm: [elapsed, rate]."""
        elapsed = self._time() - self.start_t
        elapsed_str = self.format_interval(elapsed)

        # Calculate rate
        n_done = self.n - self.initial
        if elapsed > 0 and n_done > 0:
            rate = n_done / elapsed
            inv_rate = 1 / rate
            # Use inverse rate format if slower than 1 it/s
            if inv_rate > 1:
                rate_str = f'{inv_rate:5.2f}s/{self.unit}'
            else:
                rate_str = f'{rate:5.2f}{self.unit}/s'
        else:
            rate_str = f'?{self.unit}/s'

        return f' [{elapsed_str}, {rate_str}]'

    def _print_header(self):
        """Print the scale reference line and progress line prefix."""
        if self._header_printed or self.disable:
            return

        # Scale reference line (with space reserved for rate suffix)
        self.fp.write(f"{self._header_prefix}|{' ' * self._bar_width}|{' ' * RATE_SUFFIX_WIDTH}\n")
        # Progress line prefix
        self.fp.write(f"{self._progress_prefix}|")
        self.fp.flush()
        self._header_printed = True

        # Print any initial progress
        self.display()

    def _get_bar_pos(self, n):
        """Calculate bar position (0 to _bar_width) for a given n value."""
        if self.total is None or self.total == 0:
            return 0
        return min(int(self._bar_width * n / self.total), self._bar_width)

    def display(self, msg=None, pos=None):
        """
        Append block characters for new progress.
        """
        if self.disable or not self._header_printed:
            return False

        new_bar_pos = self._get_bar_pos(self.n)

        # Print blocks for each new position
        if new_bar_pos > self.previous_bar_pos:
            blocks_to_print = new_bar_pos - self.previous_bar_pos
            self.fp.write(self._bar_char * blocks_to_print)
            self.fp.flush()
            self.previous_bar_pos = new_bar_pos

        return True

    def close(self):
        """Cleanup and finalize the progress bar."""
        if self.disable:
            return

        # Final progress update to print any remaining blocks
        self.display()

        # Print closing pipe and rate info
        if self._header_printed:
            rate_suffix = self._format_rate()
            self.fp.write(f"|{rate_suffix}\n")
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
        self._header_printed = False
        super().reset(total)
        self._print_header()


# Convenience aliases
tqdm = tqdm_redirect


def trange(*args, **kwargs):
    """Shortcut for tqdm_redirect(range(*args), **kwargs)."""
    return tqdm(range(*args), **kwargs)
