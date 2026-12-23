"""Silence watch: a playing speaker that only gets digital silence.

Test on 25.11.2026: an MPD stream muted in PulseAudio kept its speaker
silent for 5 minutes while Home Assistant showed "playing" and nothing
noticed.  The app now samples each playing speaker's sink monitor.
"""

import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bt_audio_manager.audio import gap_monitor
from bt_audio_manager.manager import BluetoothAudioManager

A = "41:42:00:00:08:75"
SINK = "bluez_sink.41_42_00_00_08_75.a2dp_sink"


def build(peaks):
    m = BluetoothAudioManager.__new__(BluetoothAudioManager)
    m.pulse = MagicMock(get_sink_for_address=AsyncMock(return_value=SINK))
    mpd = MagicMock(is_running=True, restart_playback=AsyncMock(return_value=True))
    mpd.get_status = AsyncMock(return_value={"state": "play"})
    m._mpd_instances = {A: mpd}
    it = iter(peaks)
    patcher = patch.object(gap_monitor, "monitor_peak", lambda sink, seconds: next(it))
    return m, mpd, patcher


class SilenceWatchTest(unittest.IsolatedAsyncioTestCase):

    async def run_checks(self, m, n):
        out = []
        for _ in range(n):
            out.append(await m.check_silence())
        return out

    async def test_two_silent_checks_reopen_the_stream_once(self):
        m, mpd, p = build([0, 0, 0, 0, 0])
        with p:
            results = await self.run_checks(m, 5)
        self.assertEqual(results, [[], [A], [], [], []])
        mpd.restart_playback.assert_awaited_once()
        self.assertEqual([s["address"] for s in m.silent_speakers()], [A])

    async def test_faint_noise_counts_as_silence(self):
        # a "silent" MP3 decodes to faint noise (test on 25.11.2026)
        m, mpd, p = build([30, 64])
        with p:
            results = await self.run_checks(m, 2)
        self.assertEqual(results[-1], [A])
        self.assertEqual(m.silence_watch_status()["last_peak"], {A: 64})

    async def test_music_resets_the_count(self):
        m, mpd, p = build([0, 1200, 0, 1200, 0])
        with p:
            await self.run_checks(m, 5)
        mpd.restart_playback.assert_not_called()
        self.assertEqual(m.silent_speakers(), [])

    async def test_sound_back_clears_the_report(self):
        m, mpd, p = build([0, 0, 0, 900])
        with p:
            await self.run_checks(m, 4)
        self.assertEqual(m.silent_speakers(), [])

    async def test_cooldown_between_reopens(self):
        m, mpd, p = build([0, 0, 0, 800, 0, 0, 0])
        with p:
            await self.run_checks(m, 7)
        mpd.restart_playback.assert_awaited_once()  # second silence within the cooldown

    async def test_still_silent_after_the_cooldown_is_reopened_again(self):
        """23.12.2026: only the second check in a row could re-open a stream,
        so a silence that began within the cooldown was never answered."""
        m, mpd, p = build([0] * 6)
        clock = [1000.0]
        with p, patch("bt_audio_manager.manager.time.time", lambda: clock[0]):
            for _ in range(6):
                await m.check_silence()
                clock[0] += m.SILENCE_REOPEN_COOLDOWN / 3
        self.assertEqual(mpd.restart_playback.await_count, 2)  # checks 2 and 5

    async def test_stopped_speaker_is_no_longer_reported(self):
        m, mpd, p = build([0, 0])
        with p:
            await self.run_checks(m, 2)
            self.assertEqual(len(m.silent_speakers()), 1)
            mpd.get_status.return_value = {"state": "stop"}
            await m.check_silence()
        self.assertEqual(m.silent_speakers(), [])

    async def test_unknown_state_keeps_the_report(self):
        m, mpd, p = build([0, 0])
        with p:
            await self.run_checks(m, 2)
            mpd.get_status.return_value = {"state": "unknown"}
            await m.check_silence()
        self.assertEqual(len(m.silent_speakers()), 1)

    async def test_unreadable_monitor_gives_no_verdict(self):
        m, mpd, p = build([0, None, 0])
        with p:
            results = await self.run_checks(m, 3)
        self.assertEqual(results[-1], [A])

    async def test_paused_speaker_is_not_sampled(self):
        m, mpd, p = build([])
        mpd.get_status.return_value = {"state": "pause"}
        with p:
            self.assertEqual(await m.check_silence(), [])

    async def test_nothing_without_pulseaudio(self):
        m, mpd, p = build([])
        m.pulse = None
        with p:
            self.assertEqual(await m.check_silence(), [])


class PeakTest(unittest.TestCase):

    def test_peak_of_silence_and_sound(self):
        self.assertEqual(gap_monitor.peak_of(b"\x00\x00" * 100), 0)
        self.assertEqual(gap_monitor.peak_of(b"\x10\x00\xf0\xff"), 16)  # 16 and -16
        self.assertEqual(gap_monitor.peak_of(b""), 0)

    def test_recorder_command(self):
        cmd = gap_monitor.parec_command(SINK, "x")
        self.assertIn(f"--device={SINK}.monitor", cmd)
        # cc.34: the add-on's parec exits at once on --no-move
        self.assertNotIn("--no-move", cmd)


class GapMonitorRestartTest(unittest.TestCase):
    """25.11.2026: the recorder of a dropped speaker followed onto another
    speaker's monitor and reported that speaker twice."""

    def test_recording_starts_again_after_the_sink_vanished(self):
        mon = gap_monitor.GapMonitor([SINK], minutes=1)
        calls = []

        def once(sink):
            calls.append(sink)
            if len(calls) == 3:
                mon._stopping = True
                return False
            return True  # ended early: sink gone
        mon._read_once = once
        with patch.object(gap_monitor, "RESTART_DELAY_S", 0):
            mon._read_blocking(SINK)
        self.assertEqual(len(calls), 3)
        self.assertEqual(mon.restarts[SINK], 2)


if __name__ == "__main__":
    unittest.main()
