"""Show the simulated Dot's bootrom as the only serial port pyserial lists,
and the simulated Dot as the only USB device firebreak.run.identify lists. Give
firebreak.cache a Downloads folder in the state folder, not the user's. Hand
firebreak.mediatek.libusb the bootrom's pseudo-terminal in place of a device,
with its control transfers on a second one, and a trigger that needs no sudo.

Run each process's clock FIREBREAK_SIM_SPEED times faster, except while a call
to the simulated Dot or its eMMC runs. firebreak.mediatek.usbdl's deadlines for
the bootrom's answers count real time.

Listing the ports also settles a reboot that is due, because firebreak polls
only the ports while it waits for the bootrom, and nothing else would run the
simulated Dot's clock on.
"""

from __future__ import annotations

import contextlib
import errno
import fcntl
import importlib.abc
import json
import os
import pathlib
import select
import selectors
import subprocess
import sys
import termios
import time
import types
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Sequence
    from importlib.machinery import ModuleSpec
    from types import ModuleType

BOOTROM_PRODUCT_ID = 0x0003
CHUNK_SECONDS = 0.05
CONTROL_SECONDS = 5
ELEVATES = os.environ.get("FIREBREAK_SIM_ELEVATES", "")
MEDIATEK_VENDOR_ID = 0x0E8D
MODULES = (
    "firebreak.cache",
    "firebreak.run.identify",
    "firebreak.mediatek.libusb",
    "firebreak.mediatek.usbdl",
    "serial.tools.list_ports",
)
NANOSECONDS = 1_000_000_000
PRELOADER_PRODUCT_ID = 0x2000
REAL_MONOTONIC = time.monotonic_ns
REAL_SELECT = select.select
REAL_SLEEP = time.sleep
REAL_WALL = time.time_ns
SELECTORS = (
    "DevpollSelector",
    "EpollSelector",
    "KqueueSelector",
    "PollSelector",
    "SelectSelector",
)
SETTLE_TIMEOUT = 60
SPEED = float(os.environ.get("FIREBREAK_SIM_SPEED") or 1)
USB_CACHE = float(os.environ.get("FIREBREAK_SIM_USB_CACHE") or 0)
WORK = pathlib.Path(
    os.environ.get("FIREBREAK_SIM") or pathlib.Path.home() / ".cache" / "firebreak-sim"
)
CLOCK = WORK / "clock.json"
CLOCK_LOCK = WORK / "clock.lock"
STATE = WORK / "state.json"


class Clock:
    def __init__(self) -> None:
        real = REAL_MONOTONIC()
        self.depth = 0
        self.latest = 0
        self.reading = {
            "busy": [],
            "real": real,
            "virtual": real,
            "wall": REAL_WALL() - real,
        }

    def hold(self, *, depth: int) -> None:
        if (self.depth > 0) == (depth > 0):
            self.depth = depth
            return
        with CLOCK_LOCK.open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            virtual, _ = self.now()
            reading = dict(self.reading, real=REAL_MONOTONIC(), virtual=virtual)
            reading["busy"] = [
                pid
                for pid in reading["busy"]
                if pid != os.getpid() and running(pid=pid)
            ] + ([os.getpid()] if depth > 0 else [])
            temporary = CLOCK.with_name(f"{CLOCK.name}.{os.getpid()}")
            temporary.write_text(json.dumps(reading))
            temporary.replace(CLOCK)
            self.reading = reading
            self.depth = depth

    def monotonic(self) -> float:
        return self.monotonic_ns() / NANOSECONDS

    def monotonic_ns(self) -> int:
        return self.now()[0]

    def now(self) -> tuple[int, float]:
        with contextlib.suppress(OSError, ValueError):
            self.reading = json.loads(CLOCK.read_bytes())
        rate = 1 if self.reading["busy"] else SPEED
        virtual = self.reading["virtual"] + int(
            rate * (REAL_MONOTONIC() - self.reading["real"])
        )
        self.latest = max(self.latest, virtual)
        return self.latest, rate

    def sleep(self, seconds: float) -> None:
        if seconds <= 0:
            REAL_SLEEP(seconds)
            return
        depth = self.depth
        self.hold(depth=0)
        try:
            self.waited(call=REAL_SLEEP, seconds=seconds)
        finally:
            self.hold(depth=depth)

    def time(self) -> float:
        return self.time_ns() / NANOSECONDS

    def time_ns(self) -> int:
        return self.monotonic_ns() + self.reading["wall"]

    def waited(self, *, call: Callable[[float], object], seconds: float) -> object:
        target = self.now()[0] + seconds * NANOSECONDS
        while True:
            virtual, rate = self.now()
            left = (target - virtual) / NANOSECONDS
            result = call(max(0, min(left / rate, CHUNK_SECONDS)))
            if left <= 0 or any(result or ()):
                return result


class Finder(importlib.abc.MetaPathFinder):
    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None,
        target: ModuleType | None = None,
    ) -> ModuleSpec | None:
        if fullname not in MODULES:
            return None
        for finder in sys.meta_path:
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(fullname, path, target)
            if spec is not None:
                spec.loader = Loader(inner=spec.loader)
                return spec
        return None


class Loader(importlib.abc.Loader):
    def __init__(self, *, inner: importlib.abc.Loader) -> None:
        self.inner = inner

    def exec_module(self, module: ModuleType) -> None:
        self.inner.exec_module(module)
        if module.__name__ == "firebreak.cache":
            module.downloads_dir = downloads_dir
        elif module.__name__ == "firebreak.run.identify":
            module.usb_devices = usb_devices
            if USB_CACHE:
                module.USB_CACHE = USB_CACHE
        elif module.__name__ == "firebreak.mediatek.libusb":
            install_libusb(module=module)
        elif module.__name__ == "firebreak.mediatek.usbdl":
            module.time = types.SimpleNamespace(**{
                **vars(time),
                "monotonic": real_monotonic,
            })
        else:
            module.comports = comports


class SimUsb:
    def __init__(self, *, control: str, port: str, timeout: float) -> None:
        self.control = os.open(control, os.O_RDWR | os.O_NOCTTY)
        self.port = os.open(port, os.O_RDWR | os.O_NOCTTY)
        self.timeout = timeout

    def close(self) -> None:
        for descriptor in (self.control, self.port):
            with contextlib.suppress(OSError):
                os.close(descriptor)

    def control_in(
        self, *, index: int, length: int, request: int, request_type: int, value: int
    ) -> bytes:
        return transfer(
            control=self.control,
            request={
                "index": index,
                "length": length,
                "request": request,
                "request_type": request_type,
                "value": value,
            },
        )

    def control_out(self, *, data: bytes, index: int, request: int, value: int) -> None:
        transfer(
            control=self.control,
            request={
                "data": data.hex(),
                "index": index,
                "length": len(data),
                "request": request,
                "request_type": 0x21,
                "value": value,
            },
        )

    def read(self, *, size: int) -> bytes:
        readable, _, _ = select.select([self.port], [], [], self.timeout)
        return os.read(self.port, size) if readable else b""

    def reset_input_buffer(self) -> None:
        termios.tcflush(self.port, termios.TCIFLUSH)

    def write(self, *, data: bytes) -> int:
        view = memoryview(data)
        while view:
            view = view[os.write(self.port, view) :]
        return len(data)


@contextlib.contextmanager
def busy() -> Generator[None, None, None]:
    if FAST_CLOCK is None:
        yield
        return
    FAST_CLOCK.hold(depth=FAST_CLOCK.depth + 1)
    try:
        yield
    finally:
        FAST_CLOCK.hold(depth=FAST_CLOCK.depth - 1)


def comports(*_: object) -> list:
    from serial.tools.list_ports_common import (  # ruff: ignore[import-outside-top-level]
        ListPortInfo,
    )

    state = settled_state()
    if state is None:
        return []
    port = state.get("port")
    if state.get("mode") != "bootrom" or not port:
        return []
    info = ListPortInfo(port, skip_link_detection=True)
    info.vid = MEDIATEK_VENDOR_ID
    info.pid = BOOTROM_PRODUCT_ID
    info.serial_number = None
    info.manufacturer = "MediaTek Inc"
    info.product = "MT65xx Preloader"
    info.hwid = f"USB VID:PID={MEDIATEK_VENDOR_ID:04X}:{BOOTROM_PRODUCT_ID:04X}"
    return [info]


def downloads_dir() -> pathlib.Path:
    return WORK / "Downloads"


def install_clock() -> Clock | None:
    if SPEED <= 1:
        return None
    WORK.mkdir(exist_ok=True, parents=True)
    clock = Clock()
    with CLOCK_LOCK.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not CLOCK.exists():
            CLOCK.write_text(json.dumps(clock.reading))
    clock.now()

    def select_any(
        readers: list, writers: list, errors: list, timeout: float | None = None
    ) -> tuple[list, list, list]:
        if timeout is None or timeout <= 0:
            return REAL_SELECT(readers, writers, errors, timeout)
        return clock.waited(
            call=lambda seconds: REAL_SELECT(readers, writers, errors, seconds),
            seconds=timeout,
        )

    def scaled(original: Callable) -> Callable:
        def select_ready(
            self: selectors.BaseSelector, timeout: float | None = None
        ) -> list:
            if timeout is None or timeout <= 0:
                return original(self, timeout)
            return clock.waited(
                call=lambda seconds: original(self, seconds), seconds=timeout
            )

        return select_ready

    time.monotonic = time.perf_counter = clock.monotonic
    time.monotonic_ns = time.perf_counter_ns = clock.monotonic_ns
    time.sleep = clock.sleep
    time.time = clock.time
    time.time_ns = clock.time_ns
    select.select = select_any
    for name in SELECTORS:
        kind = getattr(selectors, name, None)
        if kind is not None:
            kind.select = scaled(kind.select)
    return clock


def install_libusb(*, module: ModuleType) -> None:
    if ELEVATES in {"0", "1"}:
        module.ELEVATES = ELEVATES == "1"

    def held() -> dict:
        state = settled_state() or {}
        if state.get("mode") != "bootrom" or not state.get("port"):
            message = (
                f"no {MEDIATEK_VENDOR_ID:04x}:{BOOTROM_PRODUCT_ID:04x} answered libusb"
            )
            raise module.NotThereError(message)
        return state

    def bootrom_seen() -> bool:
        try:
            held()
        except module.NotThereError:
            return False
        return True

    def open_bootrom(*, timeout: float = module.READ_TIMEOUT) -> SimUsb:
        state = held()
        return SimUsb(control=state["control"], port=state["port"], timeout=timeout)

    def trigger(*, index: int) -> str:
        state = held()
        control = os.open(state["control"], os.O_RDWR | os.O_NOCTTY)
        try:
            with contextlib.suppress(OSError):
                transfer(
                    control=control,
                    request={
                        "index": index,
                        "length": 0,
                        "request": 0,
                        "request_type": 0xA1,
                        "value": 0,
                    },
                )
        finally:
            os.close(control)
        return ""

    module.authorize = lambda: True
    module.bootrom_seen = bootrom_seen
    module.open_bootrom = open_bootrom
    module.trigger = trigger


def real_monotonic() -> float:
    return REAL_MONOTONIC() / NANOSECONDS


def running(*, pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def settled_state() -> dict | None:
    try:
        state = json.loads(STATE.read_text())
    except (OSError, ValueError):
        return None
    booting = state.get("booting")
    simulator = state.get("simulator")
    if not booting or not simulator or booting["at"] > time.time():
        return state
    try:
        settling = subprocess.run(
            [sys.executable, str(pathlib.Path(simulator) / "dot.py"), "status"],
            capture_output=True,
            check=False,
            text=True,
            timeout=SETTLE_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"settling the simulated Dot failed: {error}", file=sys.stderr)
        return state
    if settling.returncode:
        print(
            f"settling the simulated Dot failed: {settling.stderr.strip()}",
            file=sys.stderr,
        )
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return state


def transfer(*, control: int, request: dict) -> bytes:
    os.write(control, json.dumps(request).encode() + b"\n")
    answer = b""
    while not answer.endswith(b"\n"):
        readable, _, _ = REAL_SELECT([control], [], [], CONTROL_SECONDS)
        if not readable:
            raise OSError(
                errno.ETIMEDOUT, "the simulated bootrom sent no control reply"
            )
        answer += os.read(control, 4096)
    reply = json.loads(answer)
    if "error" in reply:
        raise OSError(errno.EPIPE, reply["error"])
    return bytes.fromhex(reply.get("data", ""))


def usb_devices() -> list:
    from firebreak.run.identify import UsbDevice  # ruff: ignore[import-outside-top-level]

    try:
        state = json.loads(STATE.read_text())
    except (OSError, ValueError):
        return []
    mode = state.get("mode")
    if mode == "recovery" and state.get("outcome", {}).get("flavor") == "twrp-3.2.3":
        mode = "recovery 3.2.3"
    downloading = {
        "bootrom": (MEDIATEK_VENDOR_ID, BOOTROM_PRODUCT_ID, "", ""),
        "preloader": (
            MEDIATEK_VENDOR_ID,
            PRELOADER_PRODUCT_ID,
            "MediaTek",
            "MT65xx Preloader",
        ),
    }.get(mode)
    found = downloading or {
        "biscuit": {
            "device": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEOBC"),
            "recovery": (0x18D1, 0xD001, "Amazon", "Echo Dot (2nd Gen)"),
            "recovery 3.2.3": (0x18D1, 0x4EE2, "Amazon", "Echo Dot 2nd Gen"),
            "unauthorized": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEOBC"),
        },
        "cronos": {
            "device": (0x1949, 0x01E8, "Amazon", "Alexa"),
            "recovery": (0x18D1, 0xD001, "Amazon", "Echo Show 5"),
        },
        "donut": {
            "device": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEODN"),
            "recovery": (0x18D1, 0xD001, "Amazon", "Echo Dot (3rd Gen)"),
            "unauthorized": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEODN"),
        },
        "radar": {
            "device": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEORD"),
            "recovery": (0x18D1, 0x4EE2, "Amazon", "Echo"),
            "unauthorized": (MEDIATEK_VENDOR_ID, 0x201C, "MediaTek", "AEORD"),
        },
        "rook": {
            "device": (0x1949, 0x0132, "Amazon", "Alexa"),
            "recovery": (0x18D1, 0xD001, "Amazon", "Echo Spot"),
        },
    }[state.get("device", "biscuit")].get(mode)
    if found is None:
        return []
    vendor_id, product_id, manufacturer, product = found
    return [
        UsbDevice(
            manufacturer=manufacturer,
            product=product,
            product_id=product_id,
            serial="G090SIM000000001",
            vendor_id=vendor_id,
        )
    ]


sys.meta_path.insert(0, Finder())
FAST_CLOCK = install_clock()
