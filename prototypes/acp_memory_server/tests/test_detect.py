"""Regression tests for ACP agent distribution detection."""

import unittest
from unittest.mock import patch

from acp_memory_server.detect import (
    _build_launch,
    _flatten_distribution,
    _is_locally_runnable,
)


class DistributionRegressionTests(unittest.TestCase):
    def test_claude_preserves_npx_distribution(self):
        distribution = {
            "binary": {
                "darwin-aarch64": {
                    "cmd": "./claude-agent-acp",
                },
                "linux-x86_64": {
                    "cmd": "./claude-agent-acp",
                },
            },
            "npx": {
                "package": "@agentclientprotocol/claude-agent-acp@0.118.1",
            },
        }

        result = _flatten_distribution(distribution)

        self.assertEqual(result["strategy"], "npx")
        self.assertEqual(
            result["cmd"],
            "@agentclientprotocol/claude-agent-acp@0.118.1",
        )

    def test_codex_npx_distribution(self):
        result = _flatten_distribution(
            {
                "npx": {
                    "package": "@agentclientprotocol/codex-acp@2.16.1",
                },
            }
        )

        self.assertEqual(result["strategy"], "npx")
        self.assertEqual(
            result["cmd"],
            "@agentclientprotocol/codex-acp@2.16.1",
        )

    def test_gemini_preserves_acp_argument(self):
        result = _flatten_distribution(
            {
                "npx": {
                    "package": "@google/gemini-cli@0.74.1",
                    "args": ["--acp"],
                },
            }
        )

        self.assertEqual(result["strategy"], "npx")
        self.assertEqual(result["args"], ["--acp"])
        self.assertEqual(
            _build_launch(
                result["strategy"],
                result["cmd"],
                result["args"],
            ),
            (
                "npx",
                ["-y", "@google/gemini-cli@0.74.1", "--acp"],
            ),
        )

    def test_legacy_binary_distribution(self):
        result = _flatten_distribution(
            {
                "binary": {
                    "cmd": "example-agent",
                    "args": ["--acp"],
                    "env": {"EXAMPLE": "1"},
                },
            }
        )

        self.assertEqual(
            result,
            {
                "strategy": "binary",
                "cmd": "example-agent",
                "args": ["--acp"],
                "env": {"EXAMPLE": "1"},
            },
        )

    def test_legacy_flat_distribution(self):
        result = _flatten_distribution(
            {
                "strategy": "binary",
                "cmd": "example-agent",
            }
        )

        self.assertEqual(
            result,
            {
                "strategy": "binary",
                "cmd": "example-agent",
                "args": [],
                "env": {},
            },
        )

    def test_uvx_distribution(self):
        result = _flatten_distribution(
            {
                "uvx": {"package": "example-agent"},
            }
        )

        self.assertEqual(result["strategy"], "uvx")
        self.assertEqual(result["cmd"], "example-agent")

    @patch("acp_memory_server.detect.shutil.which")
    def test_installed_binary_is_runnable(self, which):
        which.return_value = "/usr/local/bin/example-agent"

        self.assertTrue(_is_locally_runnable("binary", "example-agent"))
        which.assert_called_once_with("example-agent")

    @patch("acp_memory_server.detect.shutil.which")
    def test_missing_binary_is_not_runnable(self, which):
        which.return_value = None

        self.assertFalse(_is_locally_runnable("binary", "example-agent"))

    def test_unsupported_distribution(self):
        self.assertIsNone(_flatten_distribution({"unknown": {}}))

    def test_invalid_distribution(self):
        self.assertIsNone(_flatten_distribution(None))


if __name__ == "__main__":
    unittest.main()
