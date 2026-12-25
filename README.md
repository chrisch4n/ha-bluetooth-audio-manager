# Bluetooth Audio Manager for Home Assistant

> **Fork note (branch `chrischan`).** Patched build of scyto's add-on with fixes
> for #315–#319, volume lock, diagnostics and a PulseAudio setting against
> dropouts with several speakers on one adapter — see the notice at the top of
> [`bluetooth_audio_manager/DOCS.md`](bluetooth_audio_manager/DOCS.md). The setup
> it runs in (three radio streams to Bluetooth FM transmitters) is documented in
> [`docs/chrischan-radiostream.md`](docs/chrischan-radiostream.md), with the
> Home Assistant configuration in [`docs/chrischan-ha/`](docs/chrischan-ha/).
>
> **Functions moving to a separate app.** Functions that do not have to be part
> of the manager move, one by one, to
> [BT Audio Extras](https://github.com/chrisch4n/ha-bt-audio-extras), an app of
> its own that runs next to this one or next to scyto's original. That keeps this
> branch close to upstream and easy to maintain: less to merge with every new
> version, and a diff that shows what really differs. Moved so far:
> gap monitor and silence watch (cc.42), repeat, retry and resume for radio
> stations (cc.43).
>
> **Submitted upstream:** [scyto#327](https://github.com/scyto/ha-bluetooth-audio-manager/pull/327)
> (fixes for #315–#319) and [scyto#328](https://github.com/scyto/ha-bluetooth-audio-manager/pull/328)
> (volume lock, friendly names, 44.1 kHz preference, live-radio robustness,
> diagnostics; builds on #327). Both carry only `src/` and `tests/` of this branch.
> They replace #324/#325, which GitHub closed when a history rewrite of this
> fork briefly detached the branches from `dev`.
> [scyto#326](https://github.com/scyto/ha-bluetooth-audio-manager/pull/326) (18 Nov 2026,
> builds on #328) adds cc.17–cc.28: hardening, adapter reset, several adapters,
> adapter names, guarded "Make main", 48 kHz reconnect, page throttling, resume
> after restart, SBC diagnostics — with DOCS.md, `usb: true` and AppArmor rules
> for both app folders; the link-quality reading is left out.
>
> **Base and work from parallel forks.**
> - Base: [scyto/ha-bluetooth-audio-manager](https://github.com/scyto/ha-bluetooth-audio-manager),
>   branch `dev` (2.1.0 plus the UI escaping fix).
> - [slawa19/ha-bluetooth-audio-manager](https://github.com/slawa19/ha-bluetooth-audio-manager),
>   branch `fix/normalize-mpd-stream-volume`, commit
>   [`0a5e806`](https://github.com/slawa19/ha-bluetooth-audio-manager/commit/0a5e806cc7f978c91a354e10d01c70ced5d9e9c7)
>   — every new MPD stream is set to 100 % in PulseAudio. Cherry-picked
>   unchanged (here `5e73193`, original author kept).
> - [Cayouche1989/ha-bluetooth-audio-manager](https://github.com/Cayouche1989/ha-bluetooth-audio-manager),
>   branch `cayouche/reconnect-2.1.1`, commit
>   [`2c38ea0`](https://github.com/Cayouche1989/ha-bluetooth-audio-manager/commit/2c38ea08619c045e380ab11fddc51a52a329e82e)
>   — auto-reconnect after a failed connect. Only the explicit-connect part,
>   re-implemented here in `fc313d0`; together with `84ad826` it covers both
>   suggestions in scyto#317. The discovery-driven part was not taken over.
> - Everything else on this branch (fixes for scyto#315–#319, cc.2–cc.23) is
>   this fork's own work; details in the
>   [setup doc](docs/chrischan-radiostream.md#basis-und-%C3%BCbernommene-arbeit-aus-anderen-forks).
>
> **Known limitations (fork).**
> - Three A2DP streams on one Realtek RTL8761B stick only run without
>   dropouts with the PulseAudio setting described in DOCS.md; after an
>   overload the SBC bitrate stays lower for a while. Since cc.21 speakers
>   can be spread over several adapters in one instance.
> - If the adapter configured by MAC is missing at startup, the app waits
>   for it (status line, log warning) instead of using another adapter;
>   choose a different adapter in the settings to continue without it.
> - After the app restarts or updates, MPD does not resume playback by itself:
>   a Home Assistant automation has to start it again.
> - Signal strength is only measured during a scan, and a scan disturbs
>   running streams on the same adapter.
> - *Locked volume* is one value for all locked devices and acts on MPD's
>   volume; the speaker's own volume stays at 100 %.
> - With Bluetooth FM transmitters (ES-BT17), the FM sound can degrade until
>   the box is power-cycled; Home Assistant only sees Bluetooth and MPD, not
>   the FM signal.
>
> Full lists: [DOCS.md](bluetooth_audio_manager/DOCS.md) (this build) and
> [setup doc, section 7](docs/chrischan-radiostream.md#7-bekannte-grenzen-stand-07112026)
> (setup incl. FM boxes, German).

[![GitHub Release](https://img.shields.io/github/v/release/scyto/ha-bluetooth-audio-manager?style=flat-square)](https://github.com/scyto/ha-bluetooth-audio-manager/releases)
[![Build Status](https://img.shields.io/github/actions/workflow/status/scyto/ha-bluetooth-audio-manager/build.yaml?branch=main&style=flat-square)](https://github.com/scyto/ha-bluetooth-audio-manager/actions/workflows/build.yaml)
[![GitHub Sponsors](https://img.shields.io/github/sponsors/scyto?style=flat-square)](https://github.com/sponsors/scyto)

A Home Assistant add-on that lets you manage Bluetooth audio devices (A2DP speakers and receivers) from a web UI — with persistent pairing, automatic reconnection, and volume control.

<img width="1347" height="436" alt="image" src="https://github.com/user-attachments/assets/a1dd24b9-9f99-4049-80fc-918e3a5f8909" />

## Why This Exists

Home Assistant has no built-in way to manage Bluetooth audio devices. Without this app, connecting a Bluetooth speaker means SSH-ing into the host, manually running `bluetoothctl` to scan, pair, and connect, setting up PulseAudio sinks by hand, and hoping it all survives a reboot. It usually doesn't.

This app gives you a point-and-click UI right in the HA sidebar. Scan, pair, connect, done — and it reconnects automatically when things drop.

## Use Cases
- **Use to just manage connections** - this app makes it easy to manage BT connections, let your other apps use the BT device as normal
- **Self contained TTS solution** - includes optional Music Player Daemon support to allow use of BT devices for TTS without additional app


## Features

- **One-click device management** — scan, pair, connect, and disconnect from the web UI
- **Auto-reconnect** — reconnects after disconnects or reboots with configurable exponential backoff
- **Per-device idle modes** — Power Save (let speaker sleep), Stay Awake (inaudible keep-alive audio), or Auto-Disconnect (timed full disconnect)
- **Per-device MPD instances**:
  -  each BT device gets its own Music Player Daemon
  -  use the MPD integration to expose it as a `media_player` entity in HA for TTS, automations, and volume control
  -  this is not designed for multiroom audio, please use [Multiroom Audio App for HAOS](https://github.com/chrisuthe/Multi-SendSpin-Player-Container)
- **AVRCP media buttons** — per-device toggle for hardware volume buttons and play/pause/skip tracking
- **REST API with built-in Swagger UI** — connect, disconnect, and control devices from HA automations, scripts, and dashboard buttons; the add-on generates the `rest_command` config for you ([guide](docs/api.md))
- **Multi-adapter support** — detects all Bluetooth adapters with friendly USB device names; switch between them from the UI
- **Real-time monitoring** — live Events view for AVRCP/MPRIS/Transport events, plus a filterable Logs viewer with regex search
- **Dark mode** — automatic system theme detection
- **Safe BLE coexistence** — uses Classic Bluetooth (BR/EDR) only; HA's BLE integrations (sensors, beacons, ESPHome proxies) continue working without interference
- **Security-first** — custom AppArmor profile enforcing least-privilege access, all Bluetooth operations go through BlueZ D-Bus (no raw HCI)



<p align="center">
  <img src="https://github.com/user-attachments/assets/da5e60d5-69ef-41e2-8d8b-27af8fdac120" width="250" />
  &nbsp;&nbsp;&nbsp;
  <img src="https://github.com/user-attachments/assets/64a12aae-c423-49a1-9e2e-48ff310dc9b0" width="450" />
</p>


## Supported Platforms

| Architecture | Examples |
| --- | --- |
| amd64 | Intel NUCs, x86-64 VMs |
| aarch64 | Raspberry Pi 4, Raspberry Pi 5 |
| armv7 (not tested) | Raspberry Pi 3 |
| armhf (not tested)| Older ARM devices |

**Requirements:**

- Home Assistant OS 17.1 or later (or a setup with D-Bus, PulseAudio, and BlueZ)
- A Bluetooth adapter with BR/EDR (Classic Bluetooth) support — built-in or USB dongle
- Target devices must support A2DP (Advanced Audio Distribution Profile)

## Limitations

- **Single active adapter** — one Bluetooth adapter active at a time (switchable in settings, requires add-on restart)
  - recommended to use a dedicated adapater that is left unmanaged by HAOS, however combined adapter should work, YMMV
- **No multiroom sync** — each speaker is an independent PulseAudio sink; synchronized grouped playback is outside the scope of this add-on, if you want something that does this please consider [Multiroom Audio App for HAOS](https://github.com/chrisuthe/Multi-SendSpin-Player-Container)
- **No audio receiving** — streams audio *to* speakers only. Cannot receive audio *from* Bluetooth devices (e.g., a phone streaming music to HA)
- **No LE Audio / LC3** — Classic A2DP only; Bluetooth Low Energy audio is not supported
- **No HFP/HSP yet** — Hands-Free Profile support is planned but waiting on HAOS audio container changes

## Installation

1. In Home Assistant, go to **Settings > Add-ons > Add-on Store**
2. Click the three-dot menu (top right) and select **Repositories**
3. Add the repository URL:

   ```text
   https://github.com/scyto/ha-bluetooth-audio-manager
   ```

4. Find **Bluetooth Audio Manager** in the store and click **Install**
5. Start the app — it appears in the sidebar as **BT Audio**

> **Dev channel:** To install the development build, enable *Show experimental
> apps* in your HA profile settings, then install **Bluetooth Audio Manager
> (Dev)** from the store. It tracks the `dev` branch and updates on every push.

## Quick Start

1. Open **BT Audio** from the sidebar
2. Put your speaker in pairing mode
3. Click the **Add Device** tile
4. Click **Pair** next to your device
5. Click **Connect** — the speaker appears as a PulseAudio audio sink
6. Go to **Settings > System > Audio** to select it as the default output
7. Use TTS, media player, or automations to play audio through it

## Configuration

Configuration options and per-device settings are documented in the
[App documentation](bluetooth_audio_manager/DOCS.md).

## Automating with the REST API

Everything the web UI does is a REST call, and Home Assistant can make those calls itself — so you
can connect a speaker from an automation, a script, a schedule, or a dashboard button. This is the
usual way to keep **Auto Reconnect** turned off (so the add-on stops competing with a phone for the
speaker) while still connecting on demand.

No port forwarding and no API token are needed — HA reaches the add-on over its internal network.

```yaml
rest_command:
  bt_audio_connect:
    url: "http://YOUR-ADDON-HOSTNAME:8099/api/connect"
    method: post
    content_type: "application/json"
    payload: '{"address": "AA:BB:CC:DD:EE:FF"}'
```

The add-on ships an interactive **Swagger UI** at **Settings → API Reference**, which documents
every endpoint, lets you try calls against your real hardware, and generates the `rest_command`
block above with your actual hostname and device address already filled in.

**→ [Full REST API guide](docs/api.md)** — recipes, automation examples, and troubleshooting.

## Links

- [App Documentation](bluetooth_audio_manager/DOCS.md)
- [Dev Documentation](bluetooth_audio_manager_dev/DOCS.md)
- [REST API Guide](docs/api.md)
- [Report a Device Issue](https://github.com/scyto/ha-bluetooth-audio-manager/issues/new?template=device-issue.yml)
- [All Issues](https://github.com/scyto/ha-bluetooth-audio-manager/issues)
- [Sponsor this project](https://github.com/sponsors/scyto)

## About This Project

This project was developed with the assistance of AI (Claude by Anthropic) via Claude Code. A human provided direction, reviewed outputs, and made decisions, but the implementation was AI-assisted.
