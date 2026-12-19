from __future__ import annotations

import base64
import dataclasses
import plistlib
import re
import subprocess
import sys
import types
from typing import TYPE_CHECKING

import pytest

from firebreak.devices import BISCUIT, CROWN, RADAR, TARGETS
from firebreak.devices.rook import ROOK
from firebreak.run import identify
from firebreak.states import State
from firebreak.ui import FatalError, asked_for

if TYPE_CHECKING:
    import pathlib

    from firebreak.plugin import Device

AEOBC = identify.UsbDevice(
    manufacturer="MediaTek",
    product="AEOBC",
    product_id=0x201C,
    serial="G090000000000000",
    vendor_id=0x0E8D,
)
AEORD = identify.UsbDevice(
    manufacturer="Amazon",
    product="Echo (2nd Gen)",
    product_id=0xD001,
    serial="",
    vendor_id=0x18D1,
)
ALEXA_ROOK = identify.UsbDevice(
    manufacturer="Amazon",
    product="Alexa",
    product_id=0x0132,
    serial="G070000000000000",
    vendor_id=0x1949,
)
BOOTROM = identify.UsbDevice(
    manufacturer="",
    product="Generic CDC",
    product_id=0x0003,
    serial="",
    vendor_id=0x0E8D,
)
ECHO = identify.UsbDevice(
    manufacturer="Amazon",
    product="Echo",
    product_id=0x4EE2,
    serial="G2A0",
    vendor_id=0x18D1,
)
FASTBOOT = identify.UsbDevice(
    manufacturer="",
    product="Android",
    product_id=0x0C01,
    serial="G090000000000000",
    vendor_id=0x0BB4,
)
KEYBOARD = identify.UsbDevice(
    manufacturer="Apple", product="AEORD", product_id=1, serial="", vendor_id=0x05AC
)


ROUND = round(identify.POLL / identify.BOOTROM_POLL)


def answered(*, monkeypatch: pytest.MonkeyPatch, stdout: str) -> list[list[str]]:
    asked: list[list[str]] = []

    def command(*, arguments: list[str], **_: object) -> types.SimpleNamespace:
        asked.append(arguments)
        return types.SimpleNamespace(stdout=stdout.encode())

    monkeypatch.setattr(name="command", target=identify, value=command)
    return asked


def connected(
    *,
    fastboot: str | None = None,
    monkeypatch: pytest.MonkeyPatch,
    recovery: str | None = None,
    state: str = "recovery",
    usb: list[identify.UsbDevice] | None = None,
) -> None:
    monkeypatch.setattr(
        name="in_fastboot", target=identify, value=lambda: fastboot is not None
    )
    monkeypatch.setattr(name="getvar", target=identify, value=lambda **_: fastboot)
    monkeypatch.setattr(name="usb_devices", target=identify, value=lambda: usb or [])
    identify.SESSION.usb_read = None
    monkeypatch.setattr(
        name="usb_serial", target=identify, value=lambda: recovery and "G2A0"
    )
    monkeypatch.setattr(
        name="run",
        target=identify,
        value=lambda **_: types.SimpleNamespace(stdout=f"{state}\n"),
    )
    monkeypatch.setattr(
        name="adb_shell",
        target=identify,
        value=lambda **_: f"{recovery}\n{identify.NAMED}",
    )


def test_a_booted_dot_is_named_by_its_usb_product(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, usb=[AEOBC, KEYBOARD])
    assert identify.identify() == identify.Identity(
        device=BISCUIT, how="USB product 'AEOBC'"
    )


def test_a_bootrom_ends_the_wait_for_a_device_name_at_its_next_quarter_second(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=False)
    slept: list[float] = []
    identified: list[identify.Identity] = []
    read = identify.identify
    monkeypatch.setattr(
        name="port_state",
        target=identify,
        value=lambda: State.BOOTROM if len(slept) == ROUND + 3 else None,
    )
    monkeypatch.setattr(
        name="identify",
        target=identify,
        value=lambda: identified.append(read()) or identified[-1],
    )
    monkeypatch.setattr(name="sleep", target=identify.time, value=slept.append)
    assert identify.named_device().device is None
    assert slept == [identify.BOOTROM_POLL] * (ROUND + 3)
    assert len(identified) == 2


def test_a_bootrom_libusb_sees_is_seen_through_a_usb_read_that_predates_it(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = [False]
    monkeypatch.setattr(name="bootrom_seen", target=identify, value=lambda: seen[0])
    assert identify.downloading() is None
    seen[0] = True
    assert identify.downloading() is State.BOOTROM


def test_a_bootrom_port_is_seen_through_a_usb_read_that_predates_it(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    ports: dict[str, int | None] = {}
    monkeypatch.setattr(name="mediatek_ports", target=identify, value=lambda: ports)
    assert identify.downloading() is None
    ports["COM3"] = 0x0003
    assert identify.downloading() is State.BOOTROM
    ports["COM3"] = 0x2000
    assert identify.downloading() is State.PRELOADER


def test_a_cut_answer_from_a_recovery_names_no_device(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, recovery="biscuit")
    monkeypatch.setattr(name="adb_shell", target=identify, value=lambda **_: "biscuit")
    identity = identify.identify()
    assert identity.device is None
    assert "None" not in identity.how


@pytest.mark.parametrize("name", [None, "stock"], ids=["default", "stock"])
def test_a_device_with_no_target_is_refused_without_asking_usb(
    *, monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="named_device", target=identify, value=lambda **_: pytest.fail("polled")
    )
    with pytest.raises(FatalError) as caught:
        identify.choose_target(device=CROWN, name=name)
    assert caught.value.message == (
        f"firebreak has no {name or 'default'} target for the Echo Show 8"
        " (1st Generation), so nothing was done."
    )


def test_a_dot_in_fastboot_is_named_by_its_product(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(fastboot="RADAR", monkeypatch=monkeypatch)
    assert identify.identify() == identify.Identity(
        device=RADAR, how="fastboot product RADAR"
    )


def test_a_driver_watch_confirms_two_misses_ten_seconds_apart(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]
    answers = iter([True, False, True, True])
    monkeypatch.setattr(name="monotonic", target=identify.time, value=lambda: clock[0])
    monkeypatch.setattr(
        name="fastboot_driver_missing", target=identify, value=lambda: next(answers)
    )
    watch = identify.DriverWatch()
    seen = []
    for clock[0] in (0, 5, 10, 20, 30, 40, 50):
        seen.append(watch.confirmed())
    assert seen == [False, False, False, False, True, False, False]


@pytest.mark.parametrize(
    argnames=("platform", "fastboot", "usb", "want"),
    argvalues=[
        ("win32", None, [FASTBOOT], True),
        ("win32", "biscuit", [FASTBOOT], False),
        ("win32", None, [AEOBC], False),
        ("darwin", None, [FASTBOOT], False),
    ],
)
def test_a_fastboot_dot_that_fastboot_cannot_see_lacks_its_driver(
    *,
    fastboot: str | None,
    monkeypatch: pytest.MonkeyPatch,
    platform: str,
    usb: list[identify.UsbDevice],
    want: bool,
) -> None:
    connected(fastboot=fastboot, monkeypatch=monkeypatch, usb=usb)
    monkeypatch.setattr(name="platform", target=identify.sys, value=platform)
    assert identify.fastboot_driver_missing() is want


def test_a_fastboot_with_an_unknown_product_names_no_device(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(fastboot="", monkeypatch=monkeypatch)
    assert identify.identify() == identify.Identity(
        device=None, how="fastboot product <none>"
    )


@pytest.mark.parametrize(
    argnames=("state", "device"),
    argvalues=[("device", ROOK), ("unauthorized", None)],
)
def test_a_fire_os_that_answers_adb_names_its_device(
    *, device: Device | None, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    connected(monkeypatch=monkeypatch, recovery="rook", state=state, usb=[ALEXA_ROOK])
    assert identify.identify().device == device


def test_a_long_wait_for_a_device_name_says_so_once(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    radar = TARGETS[RADAR]
    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=False)
    slept: list[float] = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        if len(slept) == (identify.NAME_POLLS + 2) * ROUND:
            connected(fastboot="RADAR", monkeypatch=monkeypatch)

    monkeypatch.setattr(name="sleep", target=identify.time, value=sleep)
    assert identify.choose_target(device=None, name="stock") == radar["stock"]
    said = capsys.readouterr().out
    joined = " ".join(said.split())
    assert said.count("Waiting for the Echo to say which device it is") == 1
    assert joined.count("Waiting for an Echo to appear and say which device it is") == 1
    assert joined.index("Waiting for an Echo to appear") < joined.index(
        "Waiting for the Echo to say"
    )
    assert "hold its bootrom with `firebreak short` first" in joined
    assert "stop" not in said


@pytest.mark.parametrize("usb", [[AEOBC], []], ids=["biscuit", "unknown"])
def test_a_matching_or_unknown_device_is_let_through(
    *, monkeypatch: pytest.MonkeyPatch, usb: list[identify.UsbDevice]
) -> None:
    connected(monkeypatch=monkeypatch, usb=usb)
    identify.check_target(target=TARGETS[BISCUIT]["stock"])


def test_a_name_one_device_has_is_checked_against_it(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, usb=[AEOBC])
    assert (
        identify.choose_target(device=None, name=None) == (TARGETS[BISCUIT]["fireos6"])
    )
    connected(monkeypatch=monkeypatch, usb=[AEORD])
    with pytest.raises(FatalError, match="this is an Echo \\(2nd Generation\\)"):
        identify.choose_target(device=None, name="fireos5")


@pytest.mark.parametrize(
    argnames=("name", "chosen"),
    argvalues=[(None, "fireos6"), ("stock", "stock")],
    ids=["default", "stock"],
)
def test_a_name_two_devices_share_is_chosen_by_the_device(
    *, chosen: str, monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    connected(monkeypatch=monkeypatch, usb=[AEOBC])
    assert identify.choose_target(device=None, name=name) == TARGETS[BISCUIT][chosen]


def test_a_name_two_devices_share_is_radar_s_on_a_radar(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    radar = TARGETS[RADAR]
    connected(fastboot="RADAR", monkeypatch=monkeypatch)
    assert identify.choose_target(device=None, name="stock") == radar["stock"]
    assert identify.choose_target(device=None, name=None) == (radar["fireos6"])


def test_a_name_two_devices_share_is_read_from_the_bootloader_in_flash(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, usb=[BOOTROM])
    monkeypatch.setattr(name="sleep", target=identify.time, value=pytest.fail)
    assert (
        identify.choose_target(device=None, name="stock", reader=lambda: BISCUIT)
        == TARGETS[BISCUIT]["stock"]
    )


def test_a_name_two_devices_share_is_refused_on_an_echo_in_its_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, usb=[BOOTROM])
    monkeypatch.setattr(name="sleep", target=identify.time, value=pytest.fail)
    with pytest.raises(FatalError) as caught:
        identify.choose_target(device=None, name="stock", reader=lambda: None)
    assert caught.value.message == (
        "firebreak cannot tell which Echo this is, by its USB product 'Generic"
        " CDC' or by the bootloader in its flash, and stock is one two devices"
        " share, so nothing was done. " + asked_for()
    )
    with pytest.raises(FatalError, match="cannot tell which Echo"):
        identify.choose_target(device=None, name=None, reader=lambda: None)


def test_a_name_two_devices_share_waits_for_the_echo_to_name_its_device(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    radar = TARGETS[RADAR]
    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=False)
    slept: list[float] = []

    def sleep(seconds: float) -> None:
        slept.append(seconds)
        if len(slept) == 2 * ROUND:
            connected(fastboot="RADAR", monkeypatch=monkeypatch)

    monkeypatch.setattr(name="sleep", target=identify.time, value=sleep)
    assert identify.choose_target(device=None, name="stock") == radar["stock"]
    assert slept == [identify.BOOTROM_POLL] * 2 * ROUND
    assert "waiting for the Echo" not in capsys.readouterr().out


@pytest.mark.parametrize("name", [None, "stock"], ids=["default", "stock"])
def test_a_name_with_no_target_for_the_device_is_refused(
    *, monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    connected(fastboot="CROWN", monkeypatch=monkeypatch)
    with pytest.raises(FatalError) as caught:
        identify.choose_target(device=None, name=name)
    assert caught.value.message == (
        "this is an Echo Show 8 (1st Generation), by its fastboot product CROWN,"
        f" and firebreak has no {name or 'default'} target for it, so nothing was"
        " done."
    )


@pytest.mark.parametrize("name", [None, "stock"], ids=["default", "stock"])
def test_a_named_device_chooses_its_target_on_an_unknown_echo(
    *, monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    radar = TARGETS[RADAR]
    connected(monkeypatch=monkeypatch)
    assert identify.choose_target(device=RADAR, name=name) == (radar[name or "fireos6"])


def test_a_named_device_is_refused_on_another_device(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, usb=[AEOBC])
    with pytest.raises(FatalError) as caught:
        identify.choose_target(device=RADAR, name="stock")
    assert caught.value.message == (
        "this is an Echo Dot (2nd Generation), by its USB product 'AEOBC', and"
        " stock is for the Echo (2nd Generation), so nothing was done."
    )


def test_a_port_list_that_fails_leaves_the_usb_read_to_answer(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failed() -> dict[str, int | None]:
        message = "SetupDiGetClassDevs failed"
        raise OSError(message)

    preloader = dataclasses.replace(AEOBC, product_id=0x2000)
    monkeypatch.setattr(name="mediatek_ports", target=identify, value=failed)
    monkeypatch.setattr(name="usb_devices", target=identify, value=lambda: [preloader])
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    assert identify.downloading() is State.PRELOADER


def test_a_preloader_port_outranks_a_bootrom_the_kept_usb_read_still_shows(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom = dataclasses.replace(AEOBC, product_id=0x0003)
    monkeypatch.setattr(name="usb_devices", target=identify, value=lambda: [bootrom])
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    assert identify.downloading() is State.BOOTROM
    monkeypatch.setattr(
        name="mediatek_ports", target=identify, value=lambda: {"COM6": 0x2000}
    )
    assert identify.downloading() is State.PRELOADER


@pytest.mark.parametrize(
    "error",
    [OSError("ioreg"), subprocess.TimeoutExpired(cmd="ioreg", timeout=30)],
    ids=["missing", "slow"],
)
def test_a_reader_that_fails_lists_nothing(
    *, error: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failed() -> list[identify.UsbDevice]:
        raise error

    monkeypatch.setattr(name="platform", target=identify.sys, value="darwin")
    monkeypatch.setattr(name="darwin_devices", target=identify, value=failed)
    assert identify.usb_devices() == []


def test_a_recovery_is_not_asked_when_the_usb_product_names_the_device(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, recovery="radar", usb=[AEOBC])
    assert identify.identify() == identify.Identity(
        device=BISCUIT, how="USB product 'AEOBC'"
    )


@pytest.mark.parametrize(
    argnames=("said", "device"),
    argvalues=[("radar", RADAR), ("biscuit", BISCUIT), ("echo", None)],
)
def test_a_recovery_names_its_device_when_its_usb_product_does_not(
    *, device: Device | None, monkeypatch: pytest.MonkeyPatch, said: str
) -> None:
    connected(monkeypatch=monkeypatch, recovery=said, usb=[ECHO])
    assert identify.identify() == identify.Identity(
        device=device,
        how=f"USB product 'Echo', and adb's ro.product.device {said!r}",
    )


def test_a_recovery_that_does_not_answer_names_no_device(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch, recovery="biscuit")

    def timed_out(**_: object) -> str:
        raise subprocess.TimeoutExpired(cmd=["adb", "shell"], timeout=30)

    monkeypatch.setattr(name="adb_shell", target=identify, value=timed_out)
    identity = identify.identify()
    assert identity.device is None
    assert "ro.product.device" not in identity.how


def test_a_short_gesture_names_where_to_short_the_device_it_is_given() -> None:
    assert "R60" in identify.short_gesture(device=BISCUIT)
    assert "R60" in identify.short_gesture(device=RADAR)
    assert "No one has found the Echo Show 8 (1st Generation)'s test point" in (
        identify.short_gesture(device=CROWN)
    )
    assert (
        "without --device: biscuit, cronos, cupcake, donut, radar"
        in identify.short_gesture(device=None)
    )


def test_a_short_run_on_an_echo_with_no_such_target_says_which_echo_it_is(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(fastboot="CROWN", monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=True)
    monkeypatch.setattr(name="sleep", target=identify.time, value=pytest.fail)
    with pytest.raises(FatalError, match="this is an Echo Show 8"):
        identify.choose_target(device=None, name="stock")


def test_a_short_run_takes_the_echo_it_finds(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(fastboot="RADAR", monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=True)
    monkeypatch.setattr(name="sleep", target=identify.time, value=pytest.fail)
    assert identify.choose_target(device=None, name="stock") == TARGETS[RADAR]["stock"]
    assert identify.choose_target(device=RADAR, name=None) == TARGETS[RADAR]["fireos6"]


def test_a_short_serial_is_not_marked_as_cut() -> None:
    usb = dataclasses.replace(AEOBC, serial="AB12")
    assert str(usb).endswith("serial AB12")


@pytest.mark.parametrize(
    argnames=("usb", "title"),
    argvalues=[
        (AEORD, "Echo (2nd Generation)"),
        (dataclasses.replace(AEORD, product="AEOCW"), "Echo Show 8 (1st Generation)"),
    ],
    ids=["radar", "crown"],
)
def test_a_target_for_another_device_is_refused_before_anything_runs(
    *, monkeypatch: pytest.MonkeyPatch, title: str, usb: identify.UsbDevice
) -> None:
    connected(monkeypatch=monkeypatch, usb=[usb])
    with pytest.raises(FatalError, match=f"this is an {re.escape(title)}") as caught:
        identify.check_target(target=TARGETS[BISCUIT]["stock"])
    assert "stock is for the Echo Dot (2nd Generation)" in str(caught.value)


@pytest.mark.parametrize(
    argnames=("product_id", "device"),
    argvalues=[(0xD001, CROWN), (0x4EE2, None)],
    ids=["twrp", "other"],
)
def test_a_twrp_model_names_its_device_only_in_twrp(
    *, device: object, monkeypatch: pytest.MonkeyPatch, product_id: int
) -> None:
    usb = dataclasses.replace(AEORD, product="Echo Show 8", product_id=product_id)
    connected(monkeypatch=monkeypatch, usb=[usb])
    assert identify.identify() == identify.Identity(
        device=device, how="USB product 'Echo Show 8'"
    )


def test_a_usb_device_prints_only_the_start_of_its_serial() -> None:
    assert str(AEOBC) == "0e8d:201c 'MediaTek' 'AEOBC' serial G090..."
    assert str(AEORD) == "18d1:d001 'Amazon' 'Echo (2nd Gen)' serial <none>"
    assert "<none>" in str(
        identify.UsbDevice(
            manufacturer="", product="", product_id=0, serial="", vendor_id=0
        )
    )


def test_a_wait_for_a_device_name_names_a_missing_fastboot_driver_once(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="short", target=identify.SESSION, value=False)
    clock = [0.0]
    monkeypatch.setattr(name="monotonic", target=identify.time, value=lambda: clock[0])
    monkeypatch.setattr(
        name="fastboot_driver_missing", target=identify, value=lambda: True
    )

    def sleep(seconds: float) -> None:
        clock[0] += seconds
        if clock[0] >= 60:
            connected(fastboot="RADAR", monkeypatch=monkeypatch)

    monkeypatch.setattr(name="sleep", target=identify.time, value=sleep)
    assert identify.named_device().device == RADAR
    joined = " ".join(capsys.readouterr().out.split())
    assert joined.count("so its driver is missing") == 1
    assert "The run continues when fastboot sees the Echo." in joined


@pytest.mark.usefixtures("real_usb_devices")
def test_another_platform_lists_nothing(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="platform", target=identify.sys, value="freebsd")
    assert identify.usb_devices() == []


@pytest.mark.parametrize(
    ("platform", "reader"),
    [
        ("darwin", "darwin_devices"),
        ("linux", "linux_devices"),
        ("win32", "windows_devices"),
    ],
)
@pytest.mark.usefixtures("real_usb_devices")
def test_each_platform_uses_its_own_reader(
    *, monkeypatch: pytest.MonkeyPatch, platform: str, reader: str
) -> None:
    monkeypatch.setattr(name="platform", target=identify.sys, value=platform)
    monkeypatch.setattr(name=reader, target=identify, value=lambda: [AEOBC])
    assert identify.usb_devices() == [AEOBC]


@pytest.mark.skipif(
    condition=sys.platform == "win32", reason="a Windows file name cannot hold a colon"
)
def test_linux_reads_sysfs(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    dot = tmp_path / "1-1"
    dot.mkdir()
    for name, text in {
        "idProduct": "201c\n",
        "idVendor": "0e8d\n",
        "manufacturer": "MediaTek\n",
        "product": "AEOBC\n",
        "serial": "G090000000000000\n",
    }.items():
        (dot / name).write_text(text)
    (tmp_path / "1-1:1.0").mkdir()
    bare = tmp_path / "2-1"
    bare.mkdir()
    (bare / "idProduct").write_text("0001\n")
    (bare / "idVendor").write_text("05ac\n")
    monkeypatch.setattr(name="SYSFS_USB", target=identify, value=tmp_path)
    assert identify.linux_devices() == [
        AEOBC,
        identify.UsbDevice(
            manufacturer="", product="", product_id=1, serial="", vendor_id=0x05AC
        ),
    ]


def test_linux_without_sysfs_lists_nothing(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    monkeypatch.setattr(name="SYSFS_USB", target=identify, value=tmp_path / "none")
    assert identify.linux_devices() == []


@pytest.mark.parametrize(
    "stdout",
    ["ioreg: not found", plistlib.dumps("text").decode()],
    ids=["text", "string"],
)
def test_macos_output_that_is_not_a_device_tree_lists_nothing(
    *, monkeypatch: pytest.MonkeyPatch, stdout: str
) -> None:
    answered(monkeypatch=monkeypatch, stdout=stdout)
    assert identify.darwin_devices() == []


def test_macos_reads_the_ioreg_tree(*, monkeypatch: pytest.MonkeyPatch) -> None:
    tree = {
        "IORegistryEntryChildren": [
            {
                "IORegistryEntryChildren": [
                    {
                        "USB Product Name": "AEOBC",
                        "USB Serial Number": "G090000000000000",
                        "USB Vendor Name": "MediaTek",
                        "idProduct": 0x201C,
                        "idVendor": 0x0E8D,
                    },
                    {"IOObjectClass": "hub, no ids"},
                ]
            }
        ]
    }
    asked = answered(monkeypatch=monkeypatch, stdout=plistlib.dumps([tree]).decode())
    assert identify.darwin_devices() == [
        identify.UsbDevice(
            manufacturer="MediaTek",
            product="AEOBC",
            product_id=0x201C,
            serial="G090000000000000",
            vendor_id=0x0E8D,
        )
    ]
    assert asked[0][:2] == ["ioreg", "-a"]


@pytest.mark.parametrize(
    ("usb", "how"),
    [
        ([], "USB product nothing"),
        ([AEOBC, AEORD], "USB product 'AEOBC', 'Echo (2nd Gen)'"),
    ],
    ids=["none", "two"],
)
def test_no_device_or_two_devices_name_none(
    *, how: str, monkeypatch: pytest.MonkeyPatch, usb: list[identify.UsbDevice]
) -> None:
    connected(monkeypatch=monkeypatch, usb=usb)
    assert identify.identify() == identify.Identity(device=None, how=how)


def test_only_the_usb_ids_an_echo_uses_are_counted(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    phone = dataclasses.replace(AEORD, product="Pixel 7", product_id=0x4EE7)
    monkeypatch.setattr(
        name="usb_devices", target=identify, value=lambda: [AEOBC, AEORD, phone]
    )
    assert identify.echo_devices() == [AEOBC, AEORD]


def test_the_bootloader_read_does_not_overrule_the_echo_on_usb(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    radar = TARGETS[RADAR]
    connected(monkeypatch=monkeypatch, usb=[AEOBC])
    assert radar["stock"].device == RADAR
    assert (
        identify.choose_target(device=None, name="stock", reader=lambda: RADAR)
        == TARGETS[BISCUIT]["stock"]
    )
    assert (
        identify.choose_target(device=None, name=None, reader=lambda: RADAR)
        == TARGETS[BISCUIT]["fireos6"]
    )


def test_the_bootrom_and_the_preloader_are_states(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[identify.UsbDevice] = []
    monkeypatch.setattr(name="usb_devices", target=identify, value=lambda: list(seen))
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    assert identify.downloading() is None
    seen.append(dataclasses.replace(AEOBC, product_id=0x2000))
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    assert identify.downloading() is State.PRELOADER
    seen.append(dataclasses.replace(AEOBC, product_id=0x0003))
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    assert identify.downloading() is State.BOOTROM


def test_the_echo_listing_takes_the_cached_usb_read(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads: list[int] = []

    def counted() -> list[identify.UsbDevice]:
        reads.append(1)
        return [AEOBC]

    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="usb_devices", target=identify, value=counted)
    assert identify.echo_devices() == [AEOBC]
    assert identify.echo_devices() == [AEOBC]
    assert reads == [1]


@pytest.mark.parametrize("usb", [[AEOBC, KEYBOARD], []], ids=["biscuit", "nothing"])
def test_the_report_lines_name_the_device_and_its_usb_devices(
    *, monkeypatch: pytest.MonkeyPatch, usb: list[identify.UsbDevice]
) -> None:
    connected(monkeypatch=monkeypatch, usb=usb)
    device = "Echo Dot (2nd Generation), by its USB product 'AEOBC'"
    if not usb:
        device = "not known, by its USB product nothing"
    assert identify.identity_lines() == [
        identify.labeled(label="device", value=device),
        *([identify.labeled(label="usb", value=AEOBC)] if usb else []),
    ]


def test_the_report_lines_read_usb_once(*, monkeypatch: pytest.MonkeyPatch) -> None:
    reads: list[int] = []

    def counted() -> list[identify.UsbDevice]:
        reads.append(1)
        return [AEOBC]

    connected(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="usb_devices", target=identify, value=counted)
    assert len(identify.identity_lines()) == 2
    assert reads == [1]


def test_the_usb_read_is_kept_for_a_moment(*, monkeypatch: pytest.MonkeyPatch) -> None:
    reads = []
    monkeypatch.setattr(
        name="usb_devices", target=identify, value=lambda: reads.append(1) or []
    )
    monkeypatch.setattr(name="usb_read", target=identify.SESSION, value=None)
    monkeypatch.setattr(name="monotonic", target=identify.time, value=lambda: 100.0)
    identify.usb_seen()
    identify.usb_seen()
    assert len(reads) == 1
    monkeypatch.setattr(
        name="monotonic", target=identify.time, value=lambda: 100.0 + identify.USB_CACHE
    )
    identify.usb_seen()
    assert len(reads) == 2


def test_two_bootroms_libusb_sees_stop_the_run(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    def several() -> bool:
        message = "2 bootroms answered libusb"
        raise identify.SeveralBootromsError(message)

    monkeypatch.setattr(name="mediatek_ports", target=identify, value=dict)
    monkeypatch.setattr(name="bootrom_seen", target=identify, value=several)
    with pytest.raises(expected_exception=FatalError, match="more than one Echo"):
        identify.port_state()


def test_windows_reads_the_bus_reported_name(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = answered(
        monkeypatch=monkeypatch,
        stdout="USB\\VID_0E8D&PID_201C\\G090000000000000\tAEOBC\r\n"
        "USB\\VID_18D1&PID_D001\\6&2A1B3C&0&2\tEcho (2nd Gen)\n"
        "USB\\VID_ZZZZ&PID_0001\\X\tbad\n"
        "USB\\ROOT_HUB30\\4&1\t\n"
        "noise\n",
    )
    assert identify.windows_devices() == [
        identify.UsbDevice(
            manufacturer="",
            product="AEOBC",
            product_id=0x201C,
            serial="G090000000000000",
            vendor_id=0x0E8D,
        ),
        dataclasses.replace(AEORD, manufacturer=""),
    ]
    assert asked[0][:4] == ["powershell", "-NoLogo", "-NoProfile", "-NonInteractive"]
    query = base64.b64decode(asked[0][-1]).decode(encoding="utf-16-le")
    assert "-InstanceId 'USB\\VID_0BB4&PID_0C01\\*'," in query
    assert "'USB\\VID_0E8D&PID_*'" in query
    assert "PATTERNS" not in query
