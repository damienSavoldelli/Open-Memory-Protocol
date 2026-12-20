"""Integration tests for ACP agent detection without launching agents."""

import unittest
from unittest.mock import patch

from acp_memory_server.config import AgentOverride, Config
from acp_memory_server.detect import detect_agents

REGISTRY = [
    {
        "id": "claude-acp",
        "distribution": {
            "npx": {
                "package": "@agentclientprotocol/claude-agent-acp@0.118.1",
            },
            "binary": {
                "darwin-aarch64": {"cmd": "./claude-agent-acp"},
            },
        },
    },
    {
        "id": "codex-acp",
        "distribution": {
            "npx": {
                "package": "@agentclientprotocol/codex-acp@2.16.1",
            },
        },
    },
    {
        "id": "gemini",
        "distribution": {
            "npx": {
                "package": "@google/gemini-cli@0.74.1",
                "args": ["--acp"],
            },
        },
    },
    {
        "id": "mistral-vibe",
        "distribution": {
            "binary": {
                "darwin-aarch64": {"cmd": "./vibe-acp"},
            },
        },
    },
]


class AgentDetectionTests(unittest.TestCase):
    def setUp(self):
        patches = [
            patch("platform.system", return_value="Darwin"),
            patch("platform.machine", return_value="arm64"),
            patch(
                "acp_memory_server.filesystem_backend.discover_filesystem_only_agents",
                return_value=[],
            ),
        ]

        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)

        self.installed = {
            "npx": "/usr/local/bin/npx",
            "vibe-acp": "/usr/local/bin/vibe-acp",
            "claude-agent-acp": "/usr/local/bin/claude-agent-acp",
        }

        patcher = patch(
            "acp_memory_server.detect.shutil.which",
            side_effect=self.installed.get,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def detect(self, config=None):
        return {
            agent.id: agent
            for agent in detect_agents(
                REGISTRY,
                config if config is not None else Config(),
            )
        }

    def test_existing_agents_preserve_launch_commands(self):
        agents = self.detect()

        self.assertEqual(agents["claude-acp"].launch_cmd, "npx")
        self.assertEqual(
            agents["claude-acp"].launch_args,
            [
                "-y",
                "@agentclientprotocol/claude-agent-acp@0.118.1",
            ],
        )

        self.assertEqual(agents["codex-acp"].launch_cmd, "npx")
        self.assertEqual(
            agents["codex-acp"].launch_args,
            [
                "-y",
                "@agentclientprotocol/codex-acp@2.16.1",
            ],
        )

        self.assertEqual(agents["gemini"].launch_cmd, "npx")
        self.assertEqual(
            agents["gemini"].launch_args,
            [
                "-y",
                "@google/gemini-cli@0.74.1",
                "--acp",
            ],
        )

    def test_vibe_is_detected_when_installed(self):
        agent = self.detect()["mistral-vibe"]

        self.assertEqual(agent.launch_cmd, "vibe-acp")
        self.assertEqual(agent.launch_args, [])

    def test_vibe_is_ignored_when_not_installed(self):
        del self.installed["vibe-acp"]

        self.assertNotIn("mistral-vibe", self.detect())

    def test_disabled_agent_is_not_detected(self):
        config = Config(
            agent_overrides={
                "mistral-vibe": AgentOverride(
                    id="mistral-vibe",
                    enabled=False,
                ),
            }
        )

        self.assertNotIn("mistral-vibe", self.detect(config))

    def test_explicit_launch_override_is_preserved(self):
        config = Config(
            agent_overrides={
                "mistral-vibe": AgentOverride(
                    id="mistral-vibe",
                    launch_cmd="/custom/bin/vibe-acp",
                    launch_args=["--custom"],
                ),
            }
        )

        agent = self.detect(config)["mistral-vibe"]

        self.assertEqual(agent.launch_cmd, "/custom/bin/vibe-acp")
        self.assertEqual(agent.launch_args, ["--custom"])

    def test_auto_discover_disabled(self):
        self.assertEqual(
            self.detect(Config(auto_discover=False)),
            {},
        )

    def test_manual_agent_without_auto_discovery(self):
        config = Config(
            auto_discover=False,
            agent_overrides={
                "mistral-vibe": AgentOverride(
                    id="mistral-vibe",
                    launch_cmd="/custom/bin/vibe-acp",
                ),
            },
        )

        self.assertEqual(
            self.detect(config)["mistral-vibe"].launch_cmd,
            "/custom/bin/vibe-acp",
        )


if __name__ == "__main__":
    unittest.main()
