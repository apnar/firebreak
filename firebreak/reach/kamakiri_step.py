from __future__ import annotations

import contextlib
import hashlib
import subprocess
import time
from typing import TYPE_CHECKING

from firebreak.formats.emmc import EmmcArea
from firebreak.mediatek import kamakiri
from firebreak.mediatek.libusb import (
    NoAccessError,
    NoLibusbError,
    NoPyusbError,
    NotPermittedError,
    NotThereError,
    SeveralBootromsError,
    authorize,
    authorized_already,
    open_bootrom,
)
from firebreak.mediatek.payloads.kamakiri import cupcake_v1_0_0, donut_v1_0_0
from firebreak.mediatek.payloads.kamakiri.donut_v1_0_0 import Client, start_stage2
from firebreak.mediatek.usbdl import (
    PORT_POLL_INTERVAL,
    Bootrom,
    HandshakeTimeoutError,
    ShortReadError,
    UsbdlError,
)
from firebreak.plan import bootrom
from firebreak.plugin import ClearBoot0Header
from firebreak.reach.bootrom_step import bootloader_plan, unwritten
from firebreak.reach.host import MORE_THAN_ONE, NO_ACCESS, getvar, in_fastboot, rerun
from firebreak.ui import (
    MINUTE,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    asked_for,
    say,
    show,
    title,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Callable

    from firebreak.plugin import Unlock

BOOTROM_WAIT = 10 * MINUTE
CLIENTS: dict[str, type[Client]] = {
    cupcake_v1_0_0.STAGE1_SHA256: cupcake_v1_0_0.Client,
    donut_v1_0_0.STAGE1_SHA256: donut_v1_0_0.Client,
}
FASTBOOT_TRIES = 30
IDME_BLOCKS = 64
IDME_MAGIC = b"beefdeed"
LET_GO_WAIT = 5
STAGE1 = "brom-payload/stage1/stage1.bin"
STAGE2 = "brom-payload/stage2/stage2.bin"


def answered(*, device_code: int | None) -> Bootrom | None:
    try:
        return checked_bootrom(device_code=device_code)
    except NotThereError:
        SESSION.hardware_code = None
        return None


def authorized(
    *, cancel: Callable[[], bool] | None = None, explained: bool = False
) -> bool:
    if authorized_already():
        return True
    if not explained:
        say(
            text=why_sudo()
            + " now. Nothing is written yet."
            + (
                f" If the {title()} is only booting, press Ctrl+C to skip the"
                " password. The prompt also goes away by itself once adb answers."
                if cancel
                else ""
            )
        )
    show(text="")
    granted = authorize(cancel=cancel)
    show(text="")
    if granted is None:
        say(text="The password was skipped, and nothing needs it yet.")
        return False
    if not granted:
        raise FatalError(
            message="this run needs one privileged USB call to start the unlock's"
            " payload, and sudo refused. Nothing was written."
        )
    return True


def await_fastboot() -> None:
    PROGRESS.begin(estimate=30, label="waiting for kamakiri's fastboot")
    for _ in range(FASTBOOT_TRIES):
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            if in_fastboot() and getvar(name="unlock_status").lower() == "true":
                PROGRESS.end()
                return
        time.sleep(2)
    raise FatalError(
        message=f"the {title()} did not come back in kamakiri's fastboot. " + again()
    )


def check_device_type(*, live: Client, unlock: Unlock) -> None:
    want = unlock.device.device_type_id
    if not want:
        return
    try:
        live.switch_partition(partition=EmmcArea.BOOT1)
        held = live.read_blocks(count=IDME_BLOCKS, index=0)
        live.switch_partition(partition=EmmcArea.USER)
    except (OSError, UsbdlError) as error:
        close(client=live)
        if isinstance(error, ShortReadError) and not error.received:
            raise FatalError(
                message=f"the {title()} returned nothing from its flash: {error}."
                " This is most likely an Echo Dot (3rd Generation) Refresh,"
                " model C78MP8 (crumpet). Its bootrom answers as a donut's does,"
                " but it keeps its firmware on NAND rather than eMMC, and"
                f" firebreak does not unlock it yet. {unwritten()} Unplug it. If"
                " its label says D9N29T, it is a donut. " + again()
            ) from error
        raise FatalError(
            message=f"the {title()}'s IDME could not be read: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    if not held.startswith(IDME_MAGIC):
        close(client=live)
        raise FatalError(
            message=f"the second boot area does not begin {IDME_MAGIC.decode()},"
            f" so this run cannot tell that this is an {unlock.device.title}."
            f" {unwritten()} Unplug it. " + asked_for()
        )
    if want.encode() not in held:
        close(client=live)
        raise FatalError(
            message=f"IDME does not name this an {unlock.device.title}:"
            f" {want} is not among its values. {unwritten()} Unplug it."
        )


def checked_bootrom(*, device_code: int | None) -> Bootrom:
    try:
        port = open_bootrom()
    except NoAccessError as error:
        raise FatalError(
            message=f"{NO_ACCESS}{rerun()}\n\n{error} {unwritten()}"
        ) from error
    except SeveralBootromsError as error:
        raise FatalError(message=f"{MORE_THAN_ONE}. {unwritten()}") from error
    except (NoLibusbError, NoPyusbError, NotPermittedError) as error:
        raise FatalError(message=f"{error} {unwritten()}") from error
    SESSION.raw_usb = True
    client = Bootrom(port=port)
    try:
        if SESSION.hardware_code is None:
            client.handshake()
        found = client.hardware_code()
        SESSION.hardware_code = found
    except (HandshakeTimeoutError, OSError, UsbdlError) as error:
        close(client=client)
        raise FatalError(
            message=f"the {title()}'s bootrom did not answer as one: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    if device_code is not None and found != device_code:
        close(client=client)
        raise FatalError(
            message=f"the bootrom reports hardware {found:#06x}, not"
            f" {device_code:#06x}, so this is not the Echo {title()} unlocks."
            f" {unwritten()} Unplug it."
        )
    return client


def close(*, client: Bootrom | Client) -> None:
    with contextlib.suppress(OSError, UsbdlError):
        client.port.close()


def exploited(*, client: Bootrom, source: pathlib.Path) -> Client:
    stage1 = (source / STAGE1).read_bytes()
    found = hashlib.sha256(stage1).hexdigest()
    if found not in CLIENTS:
        close(client=client)
        raise FatalError(
            message="the kit's payload is not one this run speaks: stage1.bin has"
            f" SHA-256 {found}. {unwritten()} Unplug the {title()}."
        )
    try:
        client.disable_watchdog()
        kamakiri.start_stage1(bootrom=client, stage1=stage1)
        return start_stage2(
            client=CLIENTS[found], stage1=client, stage2=(source / STAGE2).read_bytes()
        )
    except (OSError, UsbdlError) as error:
        close(client=client)
        raise FatalError(
            message=f"the exploit did not go through the {title()}'s bootrom:"
            f" {error}. {unwritten()} Unplug the {title()}. " + again()
        ) from error


def kamakiri_step(
    *, ask: Callable[[], None] | None = None, source: pathlib.Path, unlock: Unlock
) -> bool:
    authorized()
    PROGRESS.begin(estimate=40, label="waiting for the bootrom")
    client = waited(device_code=unlock.device.hardware_code)
    PROGRESS.end()
    say(text="The bootrom answered. If the action button is still held, let it go now.")
    authorized(explained=True)
    try:
        client.disable_watchdog()
    except (OSError, UsbdlError) as error:
        close(client=client)
        raise FatalError(
            message=f"the {title()}'s bootrom stopped answering: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    time.sleep(LET_GO_WAIT)
    if ask is not None:
        try:
            ask()
        except FatalError as error:
            close(client=client)
            raise FatalError(
                message=f"{error.message} The {title()} waits in its bootrom:"
                " unplug it and plug it back in to start it.",
                prefix=error.prefix,
            ) from error
    PROGRESS.begin(estimate=5, label="starting kamakiri's payload")
    live = exploited(client=client, source=source)
    check_device_type(live=live, unlock=unlock)
    actions = bootrom.check(
        actions=bootloader_plan(amonet=source, live=live, unlock=unlock)
    )
    if PROGRESS.steps:
        PROGRESS.steps += 1 + bootrom.counted(actions=actions)
    SESSION.boot0_erased = any(
        isinstance(step, ClearBoot0Header) for step in unlock.plan
    )
    bootrom.execute(actions=actions, payload=live)
    SESSION.boot0_erased = False
    await_fastboot()
    return True


def waited(*, device_code: int | None) -> Bootrom:
    deadline = time.monotonic() + BOOTROM_WAIT
    while True:
        client = answered(device_code=device_code)
        if client is not None:
            return client
        if time.monotonic() >= deadline:
            raise FatalError(
                message=f"no bootrom answered in {BOOTROM_WAIT // MINUTE} minutes."
                f" Unplug the {title()}, hold its action button, and plug it back"
                " in. " + again()
            )
        time.sleep(PORT_POLL_INTERVAL)


def why_sudo() -> str:
    return (
        f"Unlocking this {title()} sends one USB request to its bootrom, the one"
        " that starts the unlock. The bootrom takes it on the part of the USB"
        " device that macOS's serial driver holds, and macOS lets only root send"
        " a request there. So sudo asks for your password"
    )
