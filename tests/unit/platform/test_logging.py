# SPDX-License-Identifier: GPL-3.0-only
"""Unit tests for logging configuration."""

from __future__ import annotations

import logging
import tempfile
import unittest
from pathlib import Path

from mathix.platform.logging import configure_logging, get_logger, reset_logging_for_testing


class TestLogging(unittest.TestCase):
    def setUp(self):
        # Use a temporary directory for logs
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="mathix_log_test_"))
        # Reset logging state for test isolation
        reset_logging_for_testing()

    def tearDown(self):
        import shutil

        reset_logging_for_testing()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_configure_logging_creates_file(self):
        """configure_logging must create the log file and directory."""
        configure_logging(log_dir=self.tmp_dir, console=False)
        log_file = self.tmp_dir / "mathix.log"
        self.assertTrue(log_file.exists())

    def test_get_logger_returns_logger(self):
        """get_logger must return a logging.Logger instance."""
        logger = get_logger("test.module")
        self.assertIsInstance(logger, logging.Logger)

    def test_log_message_appears_in_file(self):
        """A logged message must be written to the log file."""
        configure_logging(log_dir=self.tmp_dir, console=False, level=logging.DEBUG)
        logger = get_logger("test.message")
        logger.info("hello world")

        # Flush handlers to ensure the message is written
        for handler in logging.getLogger().handlers:
            handler.flush()

        log_file = self.tmp_dir / "mathix.log"
        content = log_file.read_text(encoding="utf-8")
        self.assertIn("hello world", content)
        self.assertIn("INFO", content)

    def test_configure_logging_is_idempotent(self):
        """Calling configure_logging twice must not duplicate handlers."""
        configure_logging(log_dir=self.tmp_dir, console=False)
        handler_count_1 = len(logging.getLogger().handlers)
        configure_logging(log_dir=self.tmp_dir, console=False)
        handler_count_2 = len(logging.getLogger().handlers)
        self.assertEqual(handler_count_1, handler_count_2)

    def test_log_rotation(self):
        """Log rotation must create backup files when size limit is reached."""
        # Very small max_bytes to force rotation quickly
        configure_logging(
            log_dir=self.tmp_dir,
            console=False,
            level=logging.DEBUG,
            max_bytes=100,
            backup_count=2,
        )
        logger = get_logger("test.rotation")

        # Write enough messages to trigger rotation
        for _ in range(50):
            logger.info("x" * 20)  # ~20 bytes per message

        for handler in logging.getLogger().handlers:
            handler.flush()

        # Check that backup files were created
        log_files = list(self.tmp_dir.glob("mathix.log*"))
        self.assertGreaterEqual(len(log_files), 2)  # main + at least one backup
