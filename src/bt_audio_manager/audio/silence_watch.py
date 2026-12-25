"""Peak level of what PulseAudio renders for a speaker, for the silence watch."""

from __future__ import annotations

import os
import subprocess
import time

RATE = 8000  # Hz, mono s16le


def parec_command(sink: str, client: str, latency_ms: int = 20) -> list[str]:
    """``parec`` reading *sink*'s monitor at 8 kHz mono.

    No ``--no-move``: the add-on's parec rejects it and exits at once
    (cc.34 recorded nothing).
    """
    return [
        "parec", f"--device={sink}.monitor",
        "--format=s16le", f"--rate={RATE}", "--channels=1", "--raw",
        f"--latency-msec={latency_ms}", f"--client-name={client}",
    ]


def peak_of(data: bytes) -> int:
    """Largest absolute sample of s16le mono *data* (0 = digital silence)."""
    usable = len(data) - len(data) % 2
    if not usable:
        return 0
    samples = memoryview(data[:usable]).cast("h")
    return max(max(samples), -min(samples))


def monitor_peak(sink: str, seconds: float = 1.0, timeout: float = 5.0) -> int | None:
    """Record *seconds* of *sink*'s monitor; peak sample, or None if unreadable.

    Blocking (run it in a thread).
    """
    want = int(RATE * seconds) * 2
    try:
        proc = subprocess.Popen(
            parec_command(sink, "bt-audio-manager-silence-watch", latency_ms=50),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )
    except (FileNotFoundError, OSError):
        return None
    data = b""
    deadline = time.monotonic() + timeout
    try:
        fd = proc.stdout.fileno()
        while len(data) < want and time.monotonic() < deadline:
            chunk = os.read(fd, want - len(data))
            if not chunk:
                break
            data += chunk
    except OSError:
        pass
    finally:
        if proc.poll() is None:
            try:
                proc.terminate()
            except ProcessLookupError:
                pass
        try:
            proc.wait(timeout=2)
        except Exception:
            pass
        proc.stdout.close()
    if len(data) < want // 2:
        return None  # sink gone or PulseAudio unreachable: no verdict
    return peak_of(data)
