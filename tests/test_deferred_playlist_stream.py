"""延迟歌单占位对象不能把网页URL误当作媒体流。"""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from zeta_bot import output_console
from zeta_bot.resource import DownloadType

with patch.object(output_console, "Console", return_value=SimpleNamespace(rp=AsyncMock())):
    from zeta_bot import ytdlp


class DeferredPlaylistStreamTests(unittest.TestCase):
    def test_deferred_bilibili_entry_forces_resolution_at_playback(self):
        page_url = "https://www.bilibili.com/video/BV139pxeGENb?p=4"
        item = ytdlp.create_stream_audio(
            page_url,
            {
                "id": "BV139pxeGENb_p4",
                "title": "P4",
                "duration": 240,
                "url": page_url,
                "_zeta_deferred": True,
            },
            DownloadType.BILIBILI_P,
        )

        self.assertEqual(item.get_stream_origin(), page_url)
        self.assertEqual(item.get_stream_data()["resolved_at"], 0)
        self.assertNotIn("url", item.get_stream_data()["info"])

    def test_primary_site_pages_are_not_direct_media_urls(self):
        self.assertTrue(ytdlp.is_webpage_url("https://www.bilibili.com/video/BV1?p=2"))
        self.assertTrue(ytdlp.is_webpage_url("https://www.youtube.com/watch?v=abc"))
        self.assertFalse(ytdlp.is_webpage_url("https://upos-sz-mirrorcos.bilivideo.com/audio.m4s"))
        self.assertFalse(ytdlp.is_webpage_url("https://rr1---sn.googlevideo.com/videoplayback"))

    def test_blocked_akamai_host_is_rewritten_to_working_bilibili_cdn(self):
        origin = "https://www.bilibili.com/video/BV139pxeGENb?p=4"
        blocked = "https://upos-hz-mirrorakam.akamaized.net/audio.m4s?token=signed"
        candidates = ytdlp.bilibili_audio_url_candidates({"url": blocked}, origin)

        self.assertEqual(
            candidates[0],
            "https://upos-sz-mirrorcos.bilivideo.com/audio.m4s?token=signed",
        )
        self.assertIn(blocked, candidates)


if __name__ == "__main__":
    unittest.main()
