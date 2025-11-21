"""
Unit Tests for logger.py
=========================

Run with: python test.py

Tests all logger functionality including:
- Basic logging functions
- Context managers
- Decorators
- Timers
- Level changes
- Error handling
"""

import unittest
import sys
import io
import json
import logging
import time
from unittest.mock import patch, MagicMock
from datetime import datetime

# Import logger module
from bugboy import (
    bug, info, warn, error, critical, success,
    set_level, log_block, log_function_call, Timer,
    _logger, Colors, ColoredFormatter, JSONFormatter
)


class TestBasicLogging(unittest.TestCase):
    """Test basic logging functions."""
    
    def setUp(self):
        """Capture log output before each test."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
        _logger.setLevel(logging.DEBUG)
    
    def tearDown(self):
        """Clean up after each test."""
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_bug_function(self):
        """Test debug logging."""
        bug("Debug message", test_var=123)
        output = self.get_log_output()
        
        self.assertIn("Debug message", output)
        self.assertIn("DEBUG", output)
        self.assertIn("🐛", output)
    
    def test_info_function(self):
        """Test info logging."""
        info("Info message", user_id=456)
        output = self.get_log_output()
        
        self.assertIn("Info message", output)
        self.assertIn("INFO", output)
        self.assertIn("ℹ️", output)
    
    def test_warn_function(self):
        """Test warning logging."""
        warn("Warning message", cpu=95)
        output = self.get_log_output()
        
        self.assertIn("Warning message", output)
        self.assertIn("WARNING", output)
        self.assertIn("⚠️", output)
    
    def test_error_function(self):
        """Test error logging."""
        error("Error message", error_code=500)
        output = self.get_log_output()
        
        self.assertIn("Error message", output)
        self.assertIn("ERROR", output)
        self.assertIn("❌", output)
    
    def test_critical_function(self):
        """Test critical logging."""
        critical("Critical message")
        output = self.get_log_output()
        
        self.assertIn("Critical message", output)
        self.assertIn("CRITICAL", output)
        self.assertIn("🔥", output)
    
    def test_success_function(self):
        """Test success logging."""
        success("Success message", order_id="ABC123")
        output = self.get_log_output()
        
        self.assertIn("Success message", output)
        self.assertIn("SUCCESS", output)
        self.assertIn("✅", output)
    
    def test_logging_with_extra_data(self):
        """Test logging with keyword arguments."""
        info("Test message", user_id=123, email="test@example.com", active=True)
        output = self.get_log_output()
        
        self.assertIn("Test message", output)
        # Extra data should be in JSON format
        self.assertIn("user_id", output)
        self.assertIn("123", output)
    
    def test_error_with_exc_info(self):
        """Test error logging with exception info."""
        try:
            raise ValueError("Test exception")
        except ValueError:
            error("Caught exception", exc_info=True)
        
        output = self.get_log_output()
        self.assertIn("Caught exception", output)
        # Exception info should be in the output somewhere
        # Note: The current implementation may not include full traceback in colored output
        self.assertIn("ERROR", output)
    
    def test_error_with_exc_info_json(self):
        """Test error logging with exception info using JSON formatter."""
        # Switch to JSON formatter to verify exception is captured
        json_capture = io.StringIO()
        json_handler = logging.StreamHandler(json_capture)
        json_handler.setFormatter(JSONFormatter())
        _logger.handlers = [json_handler]
        
        try:
            raise ValueError("Test exception")
        except ValueError:
            error("Caught exception", exc_info=True)
        
        output = json_capture.getvalue()
        data = json.loads(output)
        
        self.assertEqual(data['message'], "Caught exception")
        self.assertEqual(data['level'], "ERROR")
        self.assertIn('exception', data)
        self.assertIn('ValueError', data['exception'])
        self.assertIn('Test exception', data['exception'])
        
        json_capture.close()
    
    def test_caller_detection(self):
        """Test that caller file and line are detected."""
        info("Caller test")
        output = self.get_log_output()
        
        # Should contain filename
        self.assertIn("test.py", output)


class TestLogLevels(unittest.TestCase):
    """Test log level filtering."""
    
    def setUp(self):
        """Setup for level tests."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
    
    def tearDown(self):
        """Reset log level."""
        _logger.setLevel(logging.DEBUG)
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_set_level_warning(self):
        """Test that setting level to WARNING filters out DEBUG and INFO."""
        # Set level on both logger and handler
        _logger.setLevel(logging.WARNING)
        self.handler.setLevel(logging.WARNING)
        
        bug("Debug message")
        info("Info message")
        warn("Warning message")
        
        output = self.get_log_output()
        
        self.assertNotIn("Debug message", output)
        self.assertNotIn("Info message", output)
        self.assertIn("Warning message", output)
    
    def test_set_level_error(self):
        """Test that setting level to ERROR filters out lower levels."""
        # Set level on both logger and handler
        _logger.setLevel(logging.ERROR)
        self.handler.setLevel(logging.ERROR)
        
        info("Info message")
        warn("Warning message")
        error("Error message")
        
        output = self.get_log_output()
        
        self.assertNotIn("Info message", output)
        self.assertNotIn("Warning message", output)
        self.assertIn("Error message", output)
    
    def test_set_level_function(self):
        """Test the set_level function itself."""
        _logger.setLevel(logging.DEBUG)
        set_level('WARNING')
        
        # Verify level was changed (this will include the set_level log message)
        output = self.get_log_output()
        self.assertIn("Log level changed to WARNING", output)


class TestContextManager(unittest.TestCase):
    """Test log_block context manager."""
    
    def setUp(self):
        """Setup for context manager tests."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
        _logger.setLevel(logging.DEBUG)
    
    def tearDown(self):
        """Clean up."""
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_log_block_success(self):
        """Test log_block with successful execution."""
        with log_block("Test operation"):
            time.sleep(0.1)
        
        output = self.get_log_output()
        
        self.assertIn("Started: Test operation", output)
        self.assertIn("Completed: Test operation", output)
        self.assertIn("duration_seconds", output)
    
    def test_log_block_exception(self):
        """Test log_block with exception."""
        try:
            with log_block("Failing operation"):
                raise RuntimeError("Test error")
        except RuntimeError:
            pass
        
        output = self.get_log_output()
        
        self.assertIn("Started: Failing operation", output)
        self.assertIn("Failed: Failing operation", output)
        # The context manager logs the error, check for ERROR level
        self.assertIn("ERROR", output)
    
    def test_log_block_timing(self):
        """Test that log_block records duration."""
        with log_block("Timed operation"):
            time.sleep(0.05)
        
        output = self.get_log_output()
        self.assertIn("duration_seconds", output)


class TestDecorators(unittest.TestCase):
    """Test logging decorators."""
    
    def setUp(self):
        """Setup for decorator tests."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
        _logger.setLevel(logging.DEBUG)
    
    def tearDown(self):
        """Clean up."""
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_log_function_call_decorator(self):
        """Test function call logging decorator."""
        @log_function_call
        def add_numbers(a, b):
            return a + b
        
        result = add_numbers(2, 3)
        output = self.get_log_output()
        
        self.assertEqual(result, 5)
        self.assertIn("Calling add_numbers", output)
        self.assertIn("add_numbers returned", output)
    
    def test_log_function_call_with_exception(self):
        """Test decorator with function that raises exception."""
        @log_function_call
        def failing_function():
            raise ValueError("Test error")
        
        with self.assertRaises(ValueError):
            failing_function()
        
        output = self.get_log_output()
        
        self.assertIn("Calling failing_function", output)
        self.assertIn("raised exception", output)


class TestTimer(unittest.TestCase):
    """Test Timer utility."""
    
    def setUp(self):
        """Setup for timer tests."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
        _logger.setLevel(logging.DEBUG)
    
    def tearDown(self):
        """Clean up."""
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_timer_elapsed(self):
        """Test timer elapsed time."""
        timer = Timer()
        time.sleep(0.1)
        elapsed = timer.elapsed()
        
        self.assertGreaterEqual(elapsed, 0.1)
        self.assertLess(elapsed, 0.2)
    
    def test_timer_log(self):
        """Test timer log method."""
        timer = Timer()
        time.sleep(0.05)
        timer.log("Operation completed")
        
        output = self.get_log_output()
        
        self.assertIn("Operation completed", output)
        self.assertIn("elapsed_seconds", output)
    
    def test_timer_reset(self):
        """Test timer reset."""
        timer = Timer()
        time.sleep(0.1)
        timer.reset()
        time.sleep(0.05)
        elapsed = timer.elapsed()
        
        self.assertLess(elapsed, 0.1)


class TestFormatters(unittest.TestCase):
    """Test log formatters."""
    
    def test_colored_formatter(self):
        """Test ColoredFormatter output."""
        formatter = ColoredFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="/test/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        
        output = formatter.format(record)
        
        self.assertIn("Test message", output)
        self.assertIn("INFO", output)
        self.assertIn("file.py:42", output)
    
    def test_json_formatter(self):
        """Test JSONFormatter output."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="/test/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None,
            func="test_func"
        )
        
        output = formatter.format(record)
        data = json.loads(output)
        
        self.assertEqual(data['message'], "Test message")
        self.assertEqual(data['level'], "INFO")
        self.assertEqual(data['file'], "file.py")
        self.assertEqual(data['line'], 42)
        self.assertEqual(data['function'], "test_func")
    
    def test_json_formatter_with_extra_data(self):
        """Test JSONFormatter with extra data."""
        formatter = JSONFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="/test/file.py",
            lineno=42,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.extra_data = {"user_id": 123, "action": "login"}
        
        output = formatter.format(record)
        data = json.loads(output)
        
        self.assertEqual(data['data']['user_id'], 123)
        self.assertEqual(data['data']['action'], "login")


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and error handling."""
    
    def setUp(self):
        """Setup for edge case tests."""
        self.log_capture = io.StringIO()
        self.handler = logging.StreamHandler(self.log_capture)
        self.handler.setFormatter(ColoredFormatter())
        _logger.handlers = [self.handler]
        _logger.setLevel(logging.DEBUG)
    
    def tearDown(self):
        """Clean up."""
        self.log_capture.close()
    
    def get_log_output(self):
        """Get captured log output."""
        return self.log_capture.getvalue()
    
    def test_empty_message(self):
        """Test logging with empty message."""
        info("")
        output = self.get_log_output()
        self.assertIn("INFO", output)
    
    def test_special_characters_in_message(self):
        """Test logging with special characters."""
        info("Message with 'quotes' and \"double quotes\" and \n newlines")
        output = self.get_log_output()
        self.assertIn("quotes", output)
    
    def test_unicode_in_message(self):
        """Test logging with unicode characters."""
        info("Unicode: ñ 中文 🎉")
        output = self.get_log_output()
        self.assertIn("Unicode", output)
    
    def test_very_long_message(self):
        """Test logging with very long message."""
        long_message = "A" * 10000
        info(long_message)
        output = self.get_log_output()
        self.assertIn("A" * 100, output)
    
    def test_none_values_in_extra_data(self):
        """Test logging with None values in extra data."""
        info("Test", value=None, other=123)
        output = self.get_log_output()
        self.assertIn("Test", output)


def run_tests():
    """Run all tests with nice output."""
    print("\n" + "=" * 70)
    print(" LOGGER UNIT TESTS".center(70))
    print("=" * 70 + "\n")
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestBasicLogging))
    suite.addTests(loader.loadTestsFromTestCase(TestLogLevels))
    suite.addTests(loader.loadTestsFromTestCase(TestContextManager))
    suite.addTests(loader.loadTestsFromTestCase(TestDecorators))
    suite.addTests(loader.loadTestsFromTestCase(TestTimer))
    suite.addTests(loader.loadTestsFromTestCase(TestFormatters))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 70)
    print(" TEST SUMMARY".center(70))
    print("=" * 70)
    print(f"  Tests Run: {result.testsRun}")
    print(f"  Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"  Failures:  {len(result.failures)}")
    print(f"  Errors:    {len(result.errors)}")
    print("=" * 70 + "\n")
    
    # Return exit code
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    exit_code = run_tests()
    sys.exit(exit_code)