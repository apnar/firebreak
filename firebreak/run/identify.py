from __future__ import annotations

import base64
import dataclasses
import pathlib
import plistlib
import subprocess
import sys
import time
import xml.parsers.expat
from typing import TYPE_CHECKING

from firebreak.devices import DEFAULTS, DEVICES, TARGETS
from firebreak.mediatek.libusb import SeveralBootromsError, bootrom_seen
from firebreak.mediatek.usbdl import MEDIATEK_VENDOR_ID, ProductId, mediatek_ports
from firebreak.reach.host import (
    MORE_THAN_ONE,
    adb_shell,
    command,
    getvar,
    in_fastboot,
    run,
    usb_serial,
)
from firebreak.run.report import labeled, whole
from firebreak.states import State
from firebreak.ui import SESSION, FatalError, asked_for, status, warn

if TYPE_CHECKING:
    from collections.abc import Callable

    from firebreak.plugin import Device, Target

BOOTROM_POLL = 0.25
DRIVER_CHECK = 10
DRIVER_MISSES = 2
DRIVER_MISSING = (
    "Windows sees an Echo in fastboot mode, but fastboot does not, so its driver"
    " is missing. Install the drivers from"
    " https://github.com/bboe/firebreak#windows in an administrator PowerShell."
)
ECHO_IDS = frozenset({(0x0BB4, 0x0C01), (0x18D1, 0x4EE2), (0x18D1, 0xD001)})
ECHO_MODES = frozenset({
    (0x0BB4, 0x0C01),
    (MEDIATEK_VENDOR_ID, ProductId.BOOTROM),
    (MEDIATEK_VENDOR_ID, ProductId.PRELOADER),
})
ECHO_VENDORS = frozenset({0x0E8D, 0x1949})
FASTBOOT_ID = (0x0BB4, 0x0C01)
INSTANCE_PARTS = 3
NAMED = "device-named"
NAME_POLLS = 30
NO_FASTBOOT_DRIVER = DRIVER_MISSING + " The run continues when fastboot sees the Echo."
POLL = 2
SERIAL_SHOWN = 4
SYSFS_USB = pathlib.Path("/sys/bus/usb/devices")
TWRP_ID = (0x18D1, 0xD001)
USB_CACHE = 10 if sys.platform == "win32" else 1
USB_TIMEOUT = 30
WINDOWS_PATTERNS = ", ".join(
    sorted(
        {f"'USB\\VID_{vendor:04X}&PID_*'" for vendor in ECHO_VENDORS}
        | {
            f"'USB\\VID_{vendor:04X}&PID_{product:04X}\\*'"
            for vendor, product in ECHO_IDS
        }
    )
)
WINDOWS_QUERY = r"""$ProgressPreference = "SilentlyContinue"
$key = "DEVPKEY_Device_BusReportedDeviceDesc"
Get-PnpDevice -PresentOnly -InstanceId PATTERNS -ErrorAction SilentlyContinue |
  Where-Object { $_.InstanceId -match "^USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}\\" } |
  ForEach-Object {
    $id = $_.InstanceId
    $bus = Get-PnpDeviceProperty -InstanceId $id -KeyName $key -ErrorAction Ignore
    "{0}`t{1}" -f $id, $bus.Data
  }""".replace("PATTERNS", WINDOWS_PATTERNS)


@dataclasses.dataclass
class DriverWatch:
    due: float = 0.0
    misses: int = 0

    def confirmed(self) -> bool:
        if self.misses >= DRIVER_MISSES or time.monotonic() < self.due:
            return False
        self.due = time.monotonic() + DRIVER_CHECK
        self.misses = self.misses + 1 if fastboot_driver_missing() else 0
        return self.misses == DRIVER_MISSES


@dataclasses.dataclass(frozen=True)
class Identity:
    device: Device | None
    how: str


@dataclasses.dataclass(frozen=True)
class UsbDevice:
    manufacturer: str
    product: str
    product_id: int
    serial: str
    vendor_id: int

    def __str__(self) -> str:
        serial = self.serial[:SERIAL_SHOWN] or "<none>"
        if len(self.serial) > SERIAL_SHOWN:
            serial += "..."
        return (
            f"{self.vendor_id:04x}:{self.product_id:04x}"
            f" {self.manufacturer or '<none>'!r} {self.product or '<none>'!r}"
            f" serial {serial}"
        )


def adb_device() -> str | None:
    try:
        state = run(arguments=["adb", "get-state"], timeout=USB_TIMEOUT).stdout
        if state.strip() not in {"device", "recovery"}:
            return None
        return whole(
            marker=NAMED,
            said=adb_shell(
                command=f"getprop ro.product.device; echo {NAMED}",
                timeout=USB_TIMEOUT,
            ),
        )
    except subprocess.TimeoutExpired:
        return None


def an_echo(*, usb: UsbDevice) -> bool:
    return (usb.vendor_id, usb.product_id) in ECHO_MODES or any(
        usb.product in device.models
        or (
            usb.product in device.twrp_models
            and (usb.vendor_id, usb.product_id) == TWRP_ID
        )
        for device in DEVICES
    )


def bootrom_appeared() -> bool:
    for _ in range(round(POLL / BOOTROM_POLL)):
        time.sleep(BOOTROM_POLL)
        if port_state() == State.BOOTROM:
            return True
    return False


def check_target(*, target: Target) -> None:
    identity = identify()
    if identity.device is None or identity.device == target.device:
        return
    raise FatalError(
        message=f"this is an {identity.device.title}, by its {identity.how}, and"
        f" {target.name} is for the {target.device.title}, so nothing was done."
    )


def choices(*, device: Device | None, name: str | None) -> list[Target]:
    return [
        targets[wanted]
        for each, targets in TARGETS.items()
        if device in {None, each} and (wanted := name or DEFAULTS.get(each)) in targets
    ]


def choose_target(
    *,
    device: Device | None,
    name: str | None,
    reader: Callable[[], Device | None] | None = None,
) -> Target:
    picked = choices(device=device, name=name)
    if len(picked) == 1:
        check_target(target=picked[0])
        return picked[0]
    if device is not None:
        raise FatalError(
            message=f"firebreak has no {name or 'default'} target for the"
            f" {device.title}, so nothing was done."
        )
    identity = named_device()
    found, how = identity.device, identity.how
    if found is None and reader is not None:
        found = reader()
        if found is not None:
            how = "the bootloader in its flash"
    for target in picked:
        if target.device == found:
            return target
    if found is None:
        raise FatalError(
            message=f"firebreak cannot tell which Echo this is, by its"
            f" {identity.how} or by the bootloader in its flash, and"
            f" {name or 'the default target'} is one two devices share, so"
            " nothing was done. " + asked_for()
        )
    raise FatalError(
        message=f"this is an {found.title}, by its {how}, and firebreak has no"
        f" {name or 'default'} target for it, so nothing was done."
    )


def darwin_devices() -> list[UsbDevice]:
    said = stdout_of(arguments=["ioreg", "-a", "-l", "-p", "IOUSB", "-w", "0"])
    try:
        tree = plistlib.loads(said.encode())
    except (plistlib.InvalidFileException, ValueError, xml.parsers.expat.ExpatError):
        return []
    return [
        UsbDevice(
            manufacturer=node.get("USB Vendor Name", ""),
            product=node.get("USB Product Name", ""),
            product_id=node["idProduct"],
            serial=node.get("USB Serial Number", ""),
            vendor_id=node["idVendor"],
        )
        for node in walked(node=tree)
        if "idVendor" in node and "idProduct" in node
    ]


def downloading() -> State | None:
    fast = port_state()
    if fast is not None:
        return fast
    found = {(usb.vendor_id, usb.product_id) for usb in usb_seen()}
    if (MEDIATEK_VENDOR_ID, ProductId.BOOTROM) in found:
        return State.BOOTROM
    if (MEDIATEK_VENDOR_ID, ProductId.PRELOADER) in found:
        return State.PRELOADER
    return None


def echo_devices() -> list[UsbDevice]:
    return [
        usb
        for usb in usb_seen()
        if (
            usb.vendor_id in ECHO_VENDORS or (usb.vendor_id, usb.product_id) in ECHO_IDS
        )
    ]


def fastboot_driver_missing() -> bool:
    return (
        sys.platform == "win32"
        and any(
            (usb.vendor_id, usb.product_id) == FASTBOOT_ID for usb in echo_devices()
        )
        and not in_fastboot()
    )


def identify(*, found: list[UsbDevice] | None = None) -> Identity:
    if in_fastboot():
        product = getvar(name="product")
        device = next((device for device in DEVICES if device.product == product), None)
        return Identity(device=device, how=f"fastboot product {product or '<none>'}")
    if found is None:
        found = echo_devices()
    named = {
        device
        for device in DEVICES
        for usb in found
        if usb.product in device.models
        or (
            usb.product in device.twrp_models
            and (usb.vendor_id, usb.product_id) == TWRP_ID
        )
    }
    products = ", ".join(sorted({repr(usb.product) for usb in found})) or "nothing"
    if not named and usb_serial():
        said = adb_device()
        if said:
            named = {device for device in DEVICES if device.name == said}
            products = f"{products}, and adb's ro.product.device {said!r}"
    return Identity(
        device=named.pop() if len(named) == 1 else None,
        how=f"USB product {products}",
    )


def identity_lines() -> list[str]:
    found = echo_devices()
    identity = identify(found=found)
    if identity.device:
        SESSION.device = identity.device
        SESSION.named = identity.device.title
    title = identity.device.title if identity.device else "not known"
    return [labeled(label="device", value=f"{title}, by its {identity.how}")] + [
        labeled(label="usb", value=usb) for usb in found
    ]


def linux_devices() -> list[UsbDevice]:
    found = []
    for node in sorted(SYSFS_USB.glob("*")) if SYSFS_USB.is_dir() else []:
        try:
            vendor_id = int((node / "idVendor").read_text(encoding="ascii"), 16)
            product_id = int((node / "idProduct").read_text(encoding="ascii"), 16)
        except (OSError, ValueError):
            continue
        found.append(
            UsbDevice(
                manufacturer=sysfs_text(path=node / "manufacturer"),
                product=sysfs_text(path=node / "product"),
                product_id=product_id,
                serial=sysfs_text(path=node / "serial"),
                vendor_id=vendor_id,
            )
        )
    return found


def named_device() -> Identity:
    identity = identify()
    polls = 0
    waiting = False
    watch = DriverWatch()
    while identity.device is None and not (
        SESSION.short or downloading() == State.BOOTROM
    ):
        if polls == 0:
            waiting = True
            status(text="Waiting for an Echo to appear and say which device it is.")
        if polls == NAME_POLLS:
            if waiting:
                print()
                waiting = False
            warn(
                text="Waiting for the Echo to say which device it is, which it"
                " does in fastboot, in a recovery and in a Fire OS that answers adb."
                " This continues by itself once"
                " it does. An Echo that shows no light never says: hold its"
                " bootrom with `firebreak short` first, and the run after that"
                " reads the name from its flash."
            )
        if watch.confirmed():
            if waiting:
                print()
                waiting = False
            warn(text=NO_FASTBOOT_DRIVER)
        polls += 1
        if bootrom_appeared():
            break
        identity = identify()
    if waiting:
        print()
    return identity


def port_state() -> State | None:
    try:
        ports = set(mediatek_ports().values())
    except OSError:
        ports = set()
    try:
        seen = ProductId.BOOTROM in ports or bootrom_seen()
    except SeveralBootromsError as error:
        raise FatalError(message=f"{MORE_THAN_ONE}. {error}.") from error
    if seen:
        return State.BOOTROM
    if ProductId.PRELOADER in ports:
        return State.PRELOADER
    return None


def short_gesture(*, device: Device | None) -> str:
    if device is None:
        names = ", ".join(sorted(each.name for each in TARGETS))
        return (
            "firebreak cannot say where to short it without --device:"
            f" {names}. It waits for a bootrom either way, and writes nothing"
            " while it waits."
        )
    if device.short_gesture:
        return device.short_gesture
    return (
        f"No one has found the {device.title}'s test point, so firebreak cannot"
        " say where to short it. It waits for a bootrom either way, and writes"
        " nothing while it waits."
    )


def stdout_of(*, arguments: list[str]) -> str:
    return (
        command(
            arguments=[*arguments],
            standard_error=subprocess.DEVNULL,
            standard_input=subprocess.DEVNULL,
            standard_output=subprocess.PIPE,
            timeout=USB_TIMEOUT,
        )
        .stdout.decode(encoding="utf-8", errors="replace")
        .replace("\r", "")
    )


def sysfs_text(*, path: pathlib.Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def usb_devices() -> list[UsbDevice]:
    readers = {
        "darwin": darwin_devices,
        "linux": linux_devices,
        "win32": windows_devices,
    }
    reader = readers.get(sys.platform)
    if reader is None:
        return []
    try:
        return reader()
    except (OSError, subprocess.TimeoutExpired):
        return []


def usb_seen() -> list[UsbDevice]:
    now = time.monotonic()
    if SESSION.usb_read is not None and now - SESSION.usb_read[0] < USB_CACHE:
        return SESSION.usb_read[1]
    found = usb_devices()
    SESSION.usb_read = (now, found)
    return found


def walked(*, node: object) -> list[dict]:
    if isinstance(node, list):
        return [found for child in node for found in walked(node=child)]
    if not isinstance(node, dict):
        return []
    return [node, *walked(node=node.get("IORegistryEntryChildren", []))]


def windows_devices() -> list[UsbDevice]:
    encoded = base64.b64encode(WINDOWS_QUERY.encode(encoding="utf-16-le")).decode()
    said = stdout_of(
        arguments=[
            "powershell",
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-EncodedCommand",
            encoded,
        ]
    )
    found = []
    for row in said.splitlines():
        instance, _, product = row.partition("\t")
        parts = instance.split("\\")
        if len(parts) != INSTANCE_PARTS or not parts[1].startswith("VID_"):
            continue
        ids = dict(part.split("_", 1) for part in parts[1].split("&") if "_" in part)
        try:
            vendor_id, product_id = int(ids["VID"], 16), int(ids["PID"], 16)
        except (KeyError, ValueError):
            continue
        found.append(
            UsbDevice(
                manufacturer="",
                product=product.strip(),
                product_id=product_id,
                serial=parts[2] if "&" not in parts[2] else "",
                vendor_id=vendor_id,
            )
        )
    return found
