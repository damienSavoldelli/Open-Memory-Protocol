"""Tests for platform-specific ACP binary distributions."""

import unittest
from unittest.mock import patch

from acp_memory_server.detect import _flatten_distribution

VIBE_DISTRIBUTION = {
    "binary": {
        "darwin-aarch64": {
            "cmd": "./vibe-acp",
        },
        "linux-aarch64": {
            "cmd": "./vibe-acp",
        },
        "linux-x86_64": {
            "cmd": "./vibe-acp",
        },
        "windows-x86_64": {
            "cmd": "./vibe-acp.exe",
        },
    },
}


class PlatformBinaryDistributionTests(unittest.TestCase):
    def assert_platform_distribution(self, system, machine, cmd):
        with (
            patch("platform.system", return_value=system),
            patch("platform.machine", return_value=machine),
        ):
            result = _flatten_distribution(VIBE_DISTRIBUTION)

        self.assertEqual(
            result,
            {
                "strategy": "binary",
                "cmd": cmd,
                "args": [],
                "env": {},
            },
        )

    def test_macos_arm64(self):
        self.assert_platform_distribution("Darwin", "arm64", "vibe-acp")

    def test_linux_x86_64(self):
        self.assert_platform_distribution("Linux", "x86_64", "vibe-acp")

    def test_linux_aarch64(self):
        self.assert_platform_distribution("Linux", "aarch64", "vibe-acp")

    def test_windows_amd64(self):
        self.assert_platform_distribution("Windows", "AMD64", "vibe-acp.exe")

    def test_unsupported_platform(self):
        with (
            patch("platform.system", return_value="FreeBSD"),
            patch("platform.machine", return_value="x86_64"),
        ):
            self.assertIsNone(_flatten_distribution(VIBE_DISTRIBUTION))

    def test_unsupported_architecture(self):
        with (
            patch("platform.system", return_value="Darwin"),
            patch("platform.machine", return_value="x86_64"),
        ):
            self.assertIsNone(_flatten_distribution(VIBE_DISTRIBUTION))

    def test_windows_drive_relative_path_rejected(self):
        distribution = {
            "binary": {
                "windows-x86_64": {
                    "cmd": "C:vibe-acp.exe",
                },
            },
        }

        with (
            patch("platform.system", return_value="Windows"),
            patch("platform.machine", return_value="AMD64"),
        ):
            self.assertIsNone(_flatten_distribution(distribution))


if __name__ == "__main__":
    unittest.main()
