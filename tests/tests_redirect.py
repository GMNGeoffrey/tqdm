"""
Tests for `tqdm.contrib.redirect`.
"""
from tqdm.contrib.redirect import tqdm, trange, tqdm_redirect

from .tests_tqdm import StringIO, closing


class TestRedirect:
    """Test contrib.redirect"""

    def test_basic(self):
        """Test basic progress bar output."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, file=our_file, ascii=False):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert len(lines) == 2
        # First line: scale reference
        assert '? / 100' in lines[0]
        assert '|' in lines[0]
        # Second line: progress bar with 10 blocks
        assert '% complete |' in lines[1]
        assert lines[1].count('█') == 10

    def test_ncols(self):
        """Test ncols parameter controls bar width."""
        for ncols in [10, 20, 50]:
            with closing(StringIO()) as our_file:
                for _ in tqdm(range(100), ncols=ncols, file=our_file, ascii=False):
                    pass
                output = our_file.getvalue()

            lines = output.strip().split('\n')
            # Check the scale line has correct number of spaces
            scale_line = lines[0]
            space_section = scale_line.split('|')[1]
            assert len(space_section) == ncols

            # Check progress line has correct number of blocks
            progress_line = lines[1]
            assert progress_line.count('█') == ncols

    def test_default_ncols(self):
        """Test default ncols is 100."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), file=our_file, ascii=False):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # Default should be 100 blocks
        assert lines[1].count('█') == 100

    def test_ascii(self):
        """Test ascii parameter uses # instead of unicode blocks."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, ascii=True, file=our_file):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert lines[1].count('#') == 10
        assert '█' not in lines[1]

    def test_ascii_custom_charset(self):
        """Test custom ascii charset."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, ascii=' X', file=our_file):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert lines[1].count('X') == 10

    def test_desc(self):
        """Test desc parameter is included in output."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, desc='Test', file=our_file):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert 'Test:' in lines[0]
        assert 'Test:' in lines[1]

    def test_initial(self):
        """Test initial parameter starts progress at correct position."""
        with closing(StringIO()) as our_file:
            # Start at 50% (initial=50, total=100)
            for _ in tqdm(range(50), initial=50, total=100, ncols=20, file=our_file, ascii=False):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # Should have 20 blocks (full bar)
        assert lines[1].count('█') == 20

    def test_initial_prints_immediately(self):
        """Test initial progress is printed immediately."""
        with closing(StringIO()) as our_file:
            pbar = tqdm(total=100, initial=50, ncols=20, file=our_file, ascii=False)
            # Get output before any iterations
            output_before = our_file.getvalue()
            pbar.close()

        lines = output_before.strip().split('\n')
        # Should have 10 blocks (50% of 20)
        progress_line = lines[1] if len(lines) > 1 else lines[0]
        assert progress_line.count('█') == 10

    def test_disable(self):
        """Test disable parameter prevents all output."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), disable=True, file=our_file):
                pass
            output = our_file.getvalue()

        assert output == ''

    def test_trange(self):
        """Test trange convenience function."""
        with closing(StringIO()) as our_file:
            for _ in trange(100, ncols=10, file=our_file, ascii=False):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert len(lines) == 2
        assert lines[1].count('█') == 10

    def test_partial_progress(self):
        """Test partial progress displays correct number of blocks."""
        with closing(StringIO()) as our_file:
            pbar = tqdm(total=100, ncols=20, file=our_file, ascii=False)
            for _ in range(25):  # 25% progress
                pbar.update(1)
            pbar.close()
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # 25% of 20 = 5 blocks
        assert lines[1].count('█') == 5

    def test_context_manager(self):
        """Test usage as context manager."""
        with closing(StringIO()) as our_file:
            with tqdm(total=100, ncols=10, file=our_file, ascii=False) as pbar:
                for _ in range(100):
                    pbar.update(1)
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert len(lines) == 2
        assert lines[1].count('█') == 10

    def test_closing_pipe(self):
        """Test that closing pipe is added at the end."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, file=our_file):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # Progress line should end with |
        assert lines[1].endswith('|')

    def test_total_none(self):
        """Test handling of unknown total."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(iter(range(10)), ncols=10, file=our_file):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # Should have '?' for total
        assert '? / ?' in lines[0] or '?' in lines[0]

    def test_class_alias(self):
        """Test that tqdm is alias for tqdm_redirect."""
        assert tqdm is tqdm_redirect

    def test_mininterval_throttling(self):
        """Test that mininterval throttling is preserved from parent."""
        with closing(StringIO()) as our_file:
            # Very fast iterations should still complete correctly
            for _ in tqdm(range(1000), ncols=100, file=our_file,
                          ascii=False, mininterval=0.1):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        # Should still have 100 blocks at completion
        assert lines[1].count('█') == 100

    def test_leave_true(self):
        """Test leave=True keeps output (default behavior for redirect)."""
        with closing(StringIO()) as our_file:
            for _ in tqdm(range(100), ncols=10, file=our_file, ascii=False,
                          leave=True):
                pass
            output = our_file.getvalue()

        # Output should be present
        assert '█' in output
        lines = output.strip().split('\n')
        assert len(lines) == 2

    def test_large_total(self):
        """Test with a large total value."""
        with closing(StringIO()) as our_file:
            pbar = tqdm(total=1000000, ncols=50, file=our_file, ascii=False)
            for _ in range(100):
                pbar.update(10000)  # 1% each
            pbar.close()
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert '? / 1000000' in lines[0]
        assert lines[1].count('█') == 50

    def test_float_progress(self):
        """Test with float updates."""
        with closing(StringIO()) as our_file:
            pbar = tqdm(total=100.0, ncols=20, file=our_file, ascii=False)
            for _ in range(10):
                pbar.update(10.0)
            pbar.close()
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert lines[1].count('█') == 20


class TestAutoRedirect:
    """Test contrib.autoredirect"""

    def test_redirected_uses_redirect_backend(self):
        """Test that redirected output uses redirect backend."""
        from tqdm.contrib.autoredirect import tqdm as auto_tqdm
        from tqdm.contrib.redirect import tqdm_redirect

        with closing(StringIO()) as our_file:
            # StringIO is not a TTY, so should use redirect backend
            pbar = auto_tqdm(total=100, ncols=20, file=our_file, ascii=False)
            assert isinstance(pbar, tqdm_redirect)
            for _ in range(100):
                pbar.update(1)
            pbar.close()
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert len(lines) == 2
        assert '? / 100' in lines[0]
        assert lines[1].count('█') == 20

    def test_is_redirected_helper(self):
        """Test _is_redirected helper function."""
        from tqdm.contrib.autoredirect import _is_redirected

        # StringIO has no isatty or returns False
        assert _is_redirected(StringIO()) is True

        # Create a mock TTY file
        class MockTTY:
            def isatty(self):
                return True

        assert _is_redirected(MockTTY()) is False

    def test_trange_shortcut(self):
        """Test trange shortcut in autoredirect."""
        from tqdm.contrib.autoredirect import trange as auto_trange

        with closing(StringIO()) as our_file:
            for _ in auto_trange(100, ncols=20, file=our_file, ascii=False):
                pass
            output = our_file.getvalue()

        lines = output.strip().split('\n')
        assert lines[1].count('█') == 20

    def test_disable_true_no_output(self):
        """Test disable=True produces no output even when redirected."""
        from tqdm.contrib.autoredirect import tqdm as auto_tqdm

        with closing(StringIO()) as our_file:
            for _ in auto_tqdm(range(100), file=our_file, disable=True):
                pass
            output = our_file.getvalue()

        assert output == ''
