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
from ..std import tqdm as std_tqdm

__author__ = {"github.com/": ["gmartinn"]}
__all__ = ['tqdm_redirect', 'tqdm', 'trange']

# Character sets matching std.Bar
CHARSET_UTF = ' ' + ''.join(map(chr, range(0x258F, 0x2587, -1)))  # ' ▏▎▍▌▋▊▉█'
CHARSET_ASCII = " 123456789#"


class tqdm_redirect(std_tqdm):
    """
    Progress bar that appends characters instead of overwriting.

    Outputs one block character per 1% progress (or per 1/ncols if ncols
    is specified), making it suitable for redirected output where
    carriage return doesn't work.

    Supports most standard tqdm parameters:
    - total, initial: control the range
    - ncols: bar width (default: 100)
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
    - No ETA or rate statistics displayed
    """

    def __init__(self, *args, **kwargs):
        """
        Initialize the redirect-friendly progress bar.

        Parameters
        ----------
        All standard tqdm parameters are supported.
        """
        # Capture user's explicit ncols before parent class potentially modifies it
        user_ncols = kwargs.get('ncols', None)

        # Disable terminal status_printer by setting gui=True
        kwargs.setdefault('gui', True)
        super().__init__(*args, **kwargs)

        # If disabled, skip initialization
        if self.disable:
            return

        # Determine bar width: use user's ncols or default to 100
        # (ignore any auto-detected terminal width)
        self._bar_width = user_ncols if user_ncols else 100

        # Select character set based on ascii parameter
        if self.ascii:
            if isinstance(self.ascii, str):
                # Custom charset string provided
                self._charset = self.ascii
            else:
                # Use default ASCII charset
                self._charset = CHARSET_ASCII
        else:
            self._charset = CHARSET_UTF

        # The "full" character is the last one in the charset
        self._bar_char = self._charset[-1]

        # Track last printed position (in bar units, not percentage)
        # Start at 0 so we can print initial progress
        self._last_bar_pos = 0
        self._header_printed = False

        # Print the initial lines
        self._print_header()

        # Print any initial progress (for when initial > 0)
        self._print_progress()

    def _get_current_bar_pos(self):
        """Calculate current bar position (0 to _bar_width)."""
        if self.total is None or self.total == 0:
            return 0
        # Calculate position ensuring we don't exceed bar width
        return min(int(self._bar_width * self.n / self.total), self._bar_width)

    def _print_header(self):
        """Print the scale reference line and progress line prefix."""
        if not self._header_printed and not self.disable:
            # Format total for display
            total_str = str(self.total) if self.total is not None else '?'

            # Build the first line prefix with optional description
            if self.desc:
                desc_text = self.desc.rstrip(': ')
                first_prefix = f"{desc_text}: ? / {total_str}"
            else:
                first_prefix = f"? / {total_str}"

            # Build the second line prefix
            if self.desc:
                desc_text = self.desc.rstrip(': ')
                second_prefix = f"{desc_text}: % complete "
            else:
                second_prefix = "% complete "

            # Pad first prefix to align with second prefix
            first_prefix = first_prefix.ljust(len(second_prefix))

            # Create the scale reference line
            scale_line = f"{first_prefix}|{' ' * self._bar_width}|\n"

            # Progress line prefix
            progress_prefix = f"{second_prefix}|"

            self.fp.write(scale_line)
            self.fp.write(progress_prefix)
            self.fp.flush()
            self._header_printed = True

    def _print_progress(self):
        """Print any new progress blocks."""
        if self.disable:
            return

        current_bar_pos = self._get_current_bar_pos()

        # Print blocks for each new position
        if current_bar_pos > self._last_bar_pos:
            blocks_to_print = current_bar_pos - self._last_bar_pos
            self.fp.write(self._bar_char * blocks_to_print)
            self.fp.flush()
            self._last_bar_pos = current_bar_pos

    def update(self, n=1):
        """
        Manually update the progress bar.

        Unlike standard tqdm which throttles updates based on time,
        redirect mode always checks if a new block should be printed
        since we can only append output.

        Parameters
        ----------
        n  : int or float, optional
            Increment to add to the internal counter [default: 1].

        Returns
        -------
        out  : bool or None
            True if a `display()` was triggered.
        """
        # Use the parent's update which handles time-based throttling
        # Our display() method is called by parent's update/refresh
        return super().update(n)

    def display(self, msg=None, pos=None):
        """
        Append block characters for each new position completed.

        Unlike the standard tqdm display which overwrites, this appends
        characters as progress increases.
        """
        if self.disable:
            return False

        self._print_progress()
        return True

    def close(self):
        """Cleanup and finalize the progress bar."""
        if self.disable:
            return

        # Final progress update
        self._print_progress()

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
        self._header_printed = False
        super().reset(total)
        self._last_bar_pos = self._get_current_bar_pos()
        self._print_header()


# Convenience aliases
tqdm = tqdm_redirect


def trange(*args, **kwargs):
    """Shortcut for tqdm_redirect(range(*args), **kwargs)."""
    return tqdm(range(*args), **kwargs)

