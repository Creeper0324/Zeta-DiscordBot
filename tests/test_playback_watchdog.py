"""假播放看门狗的离线回归测试。"""
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import discord


class PlaybackWatchdogTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        source = Path("zeta_bot/core.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        node = next(
            item for item in tree.body
            if getattr(item, "name", None) == "_playback_watchdog"
        )
        self.session = object()
        self.state = {
            "session_id": self.session,
            "last_progress_at": 1,
        }
        self.voice = Mock()
        self.ctx = SimpleNamespace(
            guild=SimpleNamespace(id=42, voice_client=self.voice),
        )
        self.sleep = AsyncMock()
        self.recover = AsyncMock()
        namespace = {
            "discord": discord,
            "asyncio": SimpleNamespace(sleep=self.sleep),
            "time": SimpleNamespace(monotonic=lambda: 100),
            "_playback_states": {42: self.state},
            "PLAYBACK_WATCHDOG_INTERVAL": 5,
            "PLAYBACK_STALL_TIMEOUT": 20,
            "_recover_stalled_playback": self.recover,
        }
        exec(
            compile(ast.Module(body=[node], type_ignores=[]), "zeta_bot/core.py", "exec"),
            namespace,
        )
        self.watchdog = namespace["_playback_watchdog"]

    async def test_recovers_when_playing_position_has_not_advanced(self):
        self.voice.is_paused.return_value = False
        self.voice.is_playing.return_value = True

        await self.watchdog(self.ctx, self.session)

        self.recover.assert_awaited_once_with(self.ctx, self.session)

    async def test_paused_playback_is_not_treated_as_stalled(self):
        self.voice.is_paused.side_effect = [True, False]
        self.voice.is_playing.return_value = False

        await self.watchdog(self.ctx, self.session)

        self.assertEqual(self.state["last_progress_at"], 100)
        self.recover.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
