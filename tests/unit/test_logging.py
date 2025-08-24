"""Tests for logging configuration."""

import logging
from unittest.mock import MagicMock, patch

import pytest
import structlog

from claude_hooks.utils.logging import setup_logging


class TestSetupLogging:
    """Tests for setup_logging function."""

    def teardown_method(self):
        """Clean up logging configuration after each test."""
        # Reset structlog configuration to avoid test interference
        structlog.reset_defaults()

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_defaults(self, mock_basic_config, mock_structlog_configure):
        """Test setup_logging with default parameters."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            result = setup_logging()

            # Check basic logging configuration
            mock_basic_config.assert_called_once()
            args, kwargs = mock_basic_config.call_args
            assert kwargs["level"] == logging.INFO
            assert kwargs["format"] == "%(message)s"

            # Check structlog configuration
            mock_structlog_configure.assert_called_once()
            config_args = mock_structlog_configure.call_args[1]
            assert config_args["wrapper_class"] == structlog.stdlib.BoundLogger
            assert config_args["cache_logger_on_first_use"] is True

            # Check processors for JSON format (default)
            processors = config_args["processors"]
            [type(p).__name__ for p in processors]
            assert "JSONRenderer" in str(processors)  # JSON format should be used

            assert result == mock_logger

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_debug_level(self, mock_basic_config, _mock_structlog_configure):
        """Test setup_logging with DEBUG level."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            setup_logging(level="DEBUG")

            args, kwargs = mock_basic_config.call_args
            assert kwargs["level"] == logging.DEBUG

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_warning_level(self, mock_basic_config, _mock_structlog_configure):
        """Test setup_logging with WARNING level."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            setup_logging(level="WARNING")

            args, kwargs = mock_basic_config.call_args
            assert kwargs["level"] == logging.WARNING

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_text_format(self, _mock_basic_config, mock_structlog_configure):
        """Test setup_logging with text format."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            setup_logging(format_type="text")

            # Check structlog configuration has text processors
            config_args = mock_structlog_configure.call_args[1]
            processors = config_args["processors"]

            # Should use ConsoleRenderer for text format
            assert "ConsoleRenderer" in str(processors)
            assert "JSONRenderer" not in str(processors)

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_json_format(self, _mock_basic_config, mock_structlog_configure):
        """Test setup_logging with JSON format explicitly."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            setup_logging(format_type="json")

            # Check structlog configuration has JSON processors
            config_args = mock_structlog_configure.call_args[1]
            processors = config_args["processors"]

            # Should use JSONRenderer for JSON format
            assert "JSONRenderer" in str(processors)
            assert "ConsoleRenderer" not in str(processors)

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_custom_logger_name(self, _mock_basic_config, _mock_structlog_configure):
        """Test setup_logging with custom logger name."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger") as mock_get_logger:
            mock_get_logger.return_value = mock_logger
            result = setup_logging(logger_name="test_logger")

            mock_get_logger.assert_called_once_with("test_logger")
            assert result == mock_logger

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_default_logger_name(self, _mock_basic_config, _mock_structlog_configure):
        """Test setup_logging with default logger name."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger") as mock_get_logger:
            mock_get_logger.return_value = mock_logger
            setup_logging()

            mock_get_logger.assert_called_once_with("claude_hooks")

    def test_setup_logging_processor_configuration_json(self):
        """Test that JSON format configures correct processors."""
        with patch("structlog.configure") as mock_configure:
            setup_logging(format_type="json")

            config_args = mock_configure.call_args[1]
            processors = config_args["processors"]

            # Verify essential processors are present
            [type(p).__name__ for p in processors if hasattr(p, "__name__")]

            # Check that JSONRenderer is in the processors
            json_renderer_present = any("JSONRenderer" in str(p) for p in processors)
            assert json_renderer_present, "JSONRenderer should be present for JSON format"

            # Check that ConsoleRenderer is not present
            console_renderer_present = any("ConsoleRenderer" in str(p) for p in processors)
            assert not console_renderer_present, "ConsoleRenderer should not be present for JSON format"

    def test_setup_logging_processor_configuration_text(self):
        """Test that text format configures correct processors."""
        with patch("structlog.configure") as mock_configure:
            setup_logging(format_type="text")

            config_args = mock_configure.call_args[1]
            processors = config_args["processors"]

            # Check that ConsoleRenderer is in the processors
            console_renderer_present = any("ConsoleRenderer" in str(p) for p in processors)
            assert console_renderer_present, "ConsoleRenderer should be present for text format"

            # Check that JSONRenderer is not present
            json_renderer_present = any("JSONRenderer" in str(p) for p in processors)
            assert not json_renderer_present, "JSONRenderer should not be present for text format"

    def test_setup_logging_invalid_level(self):
        """Test setup_logging with invalid level raises AttributeError."""
        # Invalid levels should raise AttributeError
        with patch("structlog.configure"), patch("structlog.get_logger"), pytest.raises(AttributeError):
            setup_logging(level="INVALID")

    def test_setup_logging_case_insensitive_level(self):
        """Test that logging levels are case insensitive."""
        with (
            patch("logging.basicConfig") as mock_basic_config,
            patch("structlog.configure"),
            patch("structlog.get_logger"),
        ):
            setup_logging(level="debug")  # lowercase

            args, kwargs = mock_basic_config.call_args
            assert kwargs["level"] == logging.DEBUG

    @patch("structlog.configure")
    @patch("logging.basicConfig")
    def test_setup_logging_all_parameters(self, mock_basic_config, mock_structlog_configure):
        """Test setup_logging with all parameters specified."""
        mock_logger = MagicMock()
        with patch("structlog.get_logger", return_value=mock_logger):
            result = setup_logging(level="ERROR", format_type="text", logger_name="custom_logger")

            # Check basic logging
            args, kwargs = mock_basic_config.call_args
            assert kwargs["level"] == logging.ERROR

            # Check structlog configuration
            mock_structlog_configure.assert_called_once()

            # Check logger name
            structlog.get_logger.assert_called_with("custom_logger")

            assert result == mock_logger


class TestLoggingIntegration:
    """Integration tests for logging functionality."""

    def test_actual_logger_creation(self):
        """Test that actual logger can be created and used."""
        # This test actually runs the logging setup to ensure it works end-to-end
        logger = setup_logging(level="INFO", format_type="json", logger_name="test")

        # Verify we got a structlog logger (can be BoundLogger or BoundLoggerLazyProxy)
        assert hasattr(logger, "info")  # Should have logging methods
        assert hasattr(logger, "debug")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "error")

        # Test that we can log without errors (output will go to stdout)
        try:
            logger.info("Test message", test_field="test_value")
            logger.debug("Debug message")  # Should not appear with INFO level
            logger.warning("Warning message", extra_data={"key": "value"})
        except Exception as e:
            pytest.fail(f"Logging failed: {e}")

    def test_actual_text_logger_creation(self):
        """Test that actual text logger can be created and used."""
        logger = setup_logging(level="DEBUG", format_type="text", logger_name="text_test")

        # Verify we got a structlog logger with logging methods
        assert hasattr(logger, "info")
        assert hasattr(logger, "error")

        try:
            logger.info("Text format test", component="logging")
            logger.error("Test error", error_code=500)
        except Exception as e:
            pytest.fail(f"Text logging failed: {e}")
