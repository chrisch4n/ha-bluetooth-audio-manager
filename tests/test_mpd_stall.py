"""Stalled streams: MPD says "play" but its position stands still.

23.12.2026: RADIO BOB! drops its streams at night.  Some connections stay
open without data; MPD then waits for ever and the speaker is silent.
"""

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bt_audio_manager.audio.mpd import MPDManager, StallDetector


def feed(detector, positions, *, start=100.0, step=2.0, state="play"):
    """One check every *step* seconds; the times (relative) it asks to re-open."""
    hits = []
    for i, position in enumerate(positions):
        if detector.check(state, position, start + i * step) is not None:
            hits.append(i * step)
    return hits


class StallDetectorTest(unittest.TestCase):

    def test_playing_stream_is_left_alone(self):
        self.assertEqual(feed(StallDetector(), [2.0 * i for i in range(200)]), [])

    def test_position_comes_as_text_from_mpd(self):
        self.assertEqual(feed(StallDetector(), [f"{2.0 * i:.3f}" for i in range(20)]), [])

    def test_standstill_is_noticed_within_five_seconds(self):
        # plays until t=11 s, then nothing arrives any more
        positions = [min(2.0 * i, 11.0) for i in range(12)]
        hits = feed(StallDetector(), positions)
        self.assertEqual(hits[0], 14.0)  # 3 s after it stopped

    def test_short_hiccup_is_tolerated(self):
        self.assertEqual(feed(StallDetector(), [0, 2, 4, 4, 6, 8, 10]), [])

    def test_slow_start_is_not_cut_off(self):
        """21.12.2026: after the drop the server needed up to 4.8 s."""
        self.assertEqual(feed(StallDetector(), [0, 0, 0, 0, 0, 0, 1.5, 3.5]), [])

    def test_start_without_any_sound_is_retried_with_growing_patience(self):
        d = StallDetector()
        hits, position_time = [], 0.0
        for i in range(140):
            if d.check("play", 0.0, i * 1.0) is not None:
                hits.append(i - position_time)
                position_time = i + 1.0  # the next check sees a new start
        self.assertEqual(hits[:4], [15.0, 30.0, 60.0, 60.0][:len(hits)])

    def test_next_song_starts_over(self):
        # repeat re-opened the stream: position back to 0, server is slow
        self.assertEqual(feed(StallDetector(), [6, 8, 10, 0, 0, 0, 0, 1, 3]), [])

    def test_pause_and_stop_are_not_stalls(self):
        for state in ("pause", "stop", "unknown", None):
            with self.subTest(state=state):
                self.assertEqual(feed(StallDetector(), [5.0] * 30, state=state), [])

    def test_resuming_after_a_pause_counts_from_the_resume(self):
        d = StallDetector()
        self.assertEqual(feed(d, [0, 2, 4]), [])
        self.assertEqual(feed(d, [4] * 30, start=106.0, state="pause"), [])
        self.assertEqual(feed(d, [4, 6, 8], start=166.0), [])

    def test_no_position_no_verdict(self):
        self.assertEqual(feed(StallDetector(), [None] * 30), [])

    def test_a_stream_that_keeps_stalling_is_not_hammered(self):
        d = StallDetector()
        hits, now = [], 0.0
        for _ in range(12):  # plays 4 s, then stands still until re-opened
            position = 0.0
            while d.check("play", position, now) is None:
                now += 1.0
                position = min(position + 1.0, 4.0)
            hits.append(now)
            now += 1.0
        gaps = [b - a for a, b in zip(hits, hits[1:])]
        self.assertLess(max(gaps[:4]), 10.0)
        self.assertGreater(min(gaps[5:]), 15.0)


class WatchReopensTest(unittest.IsolatedAsyncioTestCase):

    async def run_watch(self, statuses):
        mpd = MPDManager("AA:BB:CC:DD:EE:FF", 6600, "Box")
        mpd._running = True
        mpd.restart_playback = AsyncMock(return_value=True)
        queue = list(statuses)

        async def get_status():
            if not queue:
                mpd._running = False
                return {"state": "unknown"}
            return queue.pop(0)

        mpd.get_status = get_status
        clock, real_sleep = [0.0], asyncio.sleep

        async def fake_sleep(delay):
            clock[0] += delay
            await real_sleep(0)

        loop = asyncio.get_running_loop()
        with patch("bt_audio_manager.audio.mpd.asyncio.sleep", fake_sleep), \
             patch.object(loop, "time", side_effect=lambda: clock[0]):
            await mpd._watch_playback()
        return mpd

    async def test_stalled_stream_is_reopened(self):
        step = MPDManager.WATCH_INTERVAL
        playing = [{"state": "play", "elapsed": str(step * i)} for i in range(5)]
        mpd = await self.run_watch(playing + [playing[-1]] * 3)
        mpd.restart_playback.assert_awaited_once()

    async def test_playing_stream_is_not_touched(self):
        step = MPDManager.WATCH_INTERVAL
        mpd = await self.run_watch(
            [{"state": "play", "elapsed": str(step * i)} for i in range(50)])
        mpd.restart_playback.assert_not_called()


class RestartPlaybackTest(unittest.IsolatedAsyncioTestCase):

    def build(self, status):
        mpd = MPDManager("AA:BB:CC:DD:EE:FF", 6600, "Box")
        mpd._ensure_connected = AsyncMock()
        mpd._client = MagicMock(
            status=AsyncMock(return_value=status), stop=AsyncMock(),
            play=AsyncMock(), seek=AsyncMock(),
        )
        return mpd, mpd._client

    async def test_live_stream_is_stopped_and_played(self):
        mpd, client = self.build({"state": "play", "song": "0", "elapsed": "812.4"})
        self.assertTrue(await mpd.restart_playback())
        client.stop.assert_awaited_once()
        client.play.assert_awaited_once()
        client.seek.assert_not_called()

    async def test_stopped_or_paused_by_the_user_stays_that_way(self):
        for state in ("stop", "pause"):
            with self.subTest(state=state):
                mpd, client = self.build({"state": state, "song": "0"})
                self.assertFalse(await mpd.restart_playback())
                client.play.assert_not_called()

    async def test_a_file_continues_where_it_was(self):
        mpd, client = self.build(
            {"state": "play", "song": "0", "elapsed": "61.5", "duration": "240.0"})
        self.assertTrue(await mpd.restart_playback())
        client.seek.assert_awaited_once_with("0", "61.5")
        client.play.assert_not_called()


if __name__ == "__main__":
    unittest.main()
