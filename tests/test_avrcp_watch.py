"""The AVRCP player search must not hold up the audio after a connect.

It took 4 s on every connect, in vain for speakers whose AVRCP is switched
off.  Those 4 s also covered the time PulseAudio needs for the speaker's card
(up to 3 s), so leaving them out alone would have made the app take a late
card for a BLE-only link and force a reconnect (23.12.2026).
"""

import asyncio
import selectors
import unittest
from unittest.mock import AsyncMock, MagicMock

try:
    from bt_audio_manager.audio.pulse import PulseAudioManager
    from bt_audio_manager.bluez.device import BluezDevice
    from bt_audio_manager.manager import BluetoothAudioManager
except OSError as exc:  # libpulse.so.0 is absent on non-Linux dev machines
    raise unittest.SkipTest(f"libpulse not available: {exc}") from exc

A = "AA:BB:CC:DD:EE:FF"


class VirtualTimeLoop(asyncio.SelectorEventLoop):
    """An event loop whose sleeps take no real time."""

    def __init__(self):
        self.now = 0.0
        loop = self

        class Selector(selectors.SelectSelector):
            def select(self, timeout=None):
                events = super().select(0)
                if not events and timeout:
                    loop.now += timeout
                return events

        super().__init__(Selector())

    def time(self):
        return self.now


def run(coro_function):
    loop = VirtualTimeLoop()
    try:
        return loop.run_until_complete(coro_function(loop))
    finally:
        loop.close()


def build(loop, *, avrcp, card_after=0.0, transport_after=0.0, player_after=None):
    """A manager and one speaker; ``events`` gets (what, seconds)."""
    events = []

    def note(what):
        events.append((what, round(loop.time(), 1)))

    def there(after):
        return after is not None and loop.time() >= after

    m = BluetoothAudioManager.__new__(BluetoothAudioManager)
    m._connecting, m._suppress_reconnect = set(), set()
    m._device_lifecycle_locks, m.managed_devices, m._device_connect_time = {}, {}, {}
    m._mpd_instances = {}
    m.reconnect_service, m.media_player = None, None
    m.event_bus = MagicMock()
    m.settings = {"avrcp_enabled": avrcp}
    m.store = MagicMock()
    m.store.get_device_settings.side_effect = lambda a: dict(m.settings)

    async def store_settings(address, settings):
        m.settings.update(settings)
        return dict(m.settings)

    m.store.update_device_settings = store_settings
    m.page_retry_wait = lambda a: 0
    m._clear_auto_reconnect_suppression = lambda a: None
    m._broadcast_status = lambda s: None
    m._broadcast_all = AsyncMock()
    m._broadcast_devices = AsyncMock()
    m._note_connect_result = lambda a, e: None
    m._get_audio_profile = lambda a: "a2dp"
    m._should_disconnect_hfp = lambda a: True
    m._disconnect_hfp = AsyncMock(side_effect=lambda a: note("HFP cut"))
    m._apply_idle_mode = AsyncMock()
    m._reschedule_failed_explicit_connect = lambda a: None
    m._start_mpd_if_enabled = AsyncMock(side_effect=lambda a: note("sound"))

    async def transport(address):
        return (0, 44100) if there(transport_after) else None

    m._a2dp_transport_format = transport
    m._ensure_a2dp_transport = AsyncMock(side_effect=lambda a: there(transport_after))

    bus = MagicMock()
    device = BluezDevice(bus, A)

    async def introspect(service, path):
        found = there(player_after)
        if not path.endswith("player0"):
            note("AVRCP search")
        elif found:
            note("AVRCP player")
        node = MagicMock()
        node.tostring.return_value = (
            "<node><node name='player0'/></node>" if found else "<node/>")
        return node

    bus.introspect = introspect
    bus.get_proxy_object.return_value.get_interface.return_value.call_get_all = (
        AsyncMock(return_value={}))
    device.is_connected = AsyncMock(return_value=True)
    device.connect = AsyncMock()
    device.wait_for_services = AsyncMock(return_value=True)
    device.disconnect = AsyncMock(side_effect=lambda: note("disconnected"))
    device.connect_profile = AsyncMock(side_effect=lambda u: note("profile forced"))
    m._get_or_create_device = AsyncMock(return_value=device)
    m.managed_devices[A] = device

    m.pulse = MagicMock()
    m.pulse.has_bt_card = AsyncMock(side_effect=lambda a: there(card_after))
    m.pulse.activate_bt_card_profile = AsyncMock(
        side_effect=lambda a, profile="a2dp": there(card_after))
    m.pulse.wait_for_bt_sink = AsyncMock(return_value="bluez_sink.x")
    return m, events


class ConnectTest(unittest.TestCase):

    def connect(self, **kwargs):
        async def scenario(loop):
            m, events = build(loop, **kwargs)
            ok = await m.connect_device(A, _from_reconnect=True)
            await asyncio.sleep(10)  # let the background search finish
            return ok, events
        return run(scenario)

    def test_avrcp_off_costs_no_time_and_no_search(self):
        ok, events = self.connect(avrcp=False)
        self.assertTrue(ok)
        self.assertEqual(events, [("HFP cut", 0.0), ("sound", 0.0)])

    def test_late_card_is_waited_for_instead_of_reconnecting(self):
        for after, sound in ((1.5, 1.5), (3.2, 3.2)):
            with self.subTest(card_after=after):
                ok, events = self.connect(avrcp=False, card_after=after)
                self.assertTrue(ok)
                self.assertEqual([what for what, _ in events], ["HFP cut", "sound"])
                self.assertAlmostEqual(events[-1][1], sound, delta=0.3)

    def test_avrcp_on_searches_in_the_background(self):
        ok, events = self.connect(avrcp=True, player_after=1.0)
        self.assertTrue(ok)
        self.assertIn(("sound", 0.0), events)
        self.assertIn(("AVRCP player", 2.0), events)

    def test_unknown_speaker_counts_as_avrcp_on(self):
        async def scenario(loop):
            m, _ = build(loop, avrcp=True)
            m.settings.clear()  # no stored setting: the default is on
            return m._is_avrcp_enabled(A)
        self.assertTrue(run(scenario))

    def test_without_a_card_the_old_fallback_still_runs(self):
        ok, events = self.connect(avrcp=False, card_after=None)
        self.assertFalse(ok)
        self.assertEqual(
            events, [("profile forced", 5.0), ("disconnected", 8.0), ("profile forced", 10.0)])


class SpeakerInitiatedConnectTest(unittest.TestCase):

    def connected(self, **kwargs):
        async def scenario(loop):
            m, events = build(loop, **kwargs)
            await m._on_device_connected_async(A)
            await asyncio.sleep(10)
            return events
        return run(scenario)

    def test_hfp_is_not_cut_before_the_audio_link_is_up(self):
        # 21.12.2026: transport 0.7 s after the speaker had connected
        events = self.connected(avrcp=False, transport_after=0.7)
        self.assertEqual([what for what, _ in events], ["HFP cut", "sound"])
        self.assertAlmostEqual(events[0][1], 0.7, delta=0.3)
        self.assertAlmostEqual(events[1][1], 0.7, delta=0.3)

    def test_without_a_transport_it_goes_on_after_five_seconds(self):
        events = self.connected(avrcp=False, transport_after=None)
        self.assertEqual(events, [("HFP cut", 5.0)])


class SwitchedOnLaterTest(unittest.TestCase):

    def test_switching_avrcp_on_starts_the_search(self):
        async def scenario(loop):
            m, events = build(loop, avrcp=False, player_after=0.0)
            m._device_connect_time[A] = 1.0
            m.media_player = MagicMock()
            m.pulse.get_sink_for_address = AsyncMock(return_value=None)
            await m.update_device_settings(A, {"avrcp_enabled": True})
            await asyncio.sleep(1)
            return events
        self.assertIn(("AVRCP player", 0.0), run(scenario))


class CardLookupTest(unittest.IsolatedAsyncioTestCase):

    async def test_card_is_found_by_the_speaker_address(self):
        pulse = PulseAudioManager()
        card = MagicMock()
        card.name = "bluez_card.AA_BB_CC_DD_EE_FF"
        pulse._pulse = MagicMock(card_list=AsyncMock(return_value=[card]))
        self.assertTrue(await pulse.has_bt_card(A))
        self.assertFalse(await pulse.has_bt_card("11:22:33:44:55:66"))


if __name__ == "__main__":
    unittest.main()
