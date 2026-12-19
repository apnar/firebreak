from __future__ import annotations

import contextlib
import re
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from firebreak.devices import DEVICES
from firebreak.formats.android.gpt import (
    ENTRIES_SIZE,
    SECTOR_SIZE,
    gpt_intact,
    partition_map,
)
from firebreak.formats.emmc import EmmcArea
from firebreak.mediatek import range_check
from firebreak.mediatek.payloads.amonet.biscuit_v2_0_0 import Client
from firebreak.mediatek.payloads.amonet.payload import (
    Command,
    NotReadyError,
    start_payload,
)
from firebreak.mediatek.usbdl import (
    BAUD_RATE,
    PORT_POLL_INTERVAL,
    READ_TIMEOUT,
    Bootrom,
    HandshakeTimeoutError,
    ProductId,
    UsbdlError,
    mediatek_ports,
)
from firebreak.plan import bootrom
from firebreak.plan.plan import TABLE_SECTORS, Action, resolve
from firebreak.plugin import BOOT0, Write
from firebreak.reach.host import MORE_THAN_ONE, getvar, in_fastboot, no_port_help
from firebreak.run.identify import DRIVER_MISSING, DriverWatch, short_gesture
from firebreak.ui import (
    MINUTE,
    PROGRESS,
    SESSION,
    ANSIColor,
    FatalError,
    Kind,
    again,
    asked_for,
    invocation,
    paint,
    show,
    status,
    title,
    warn,
)

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Callable

    import serial

    from firebreak.formats.emmc import Emmc
    from firebreak.plugin import Device, Unlock


BOOTROM_STEP_TIMEOUT = 30 * MINUTE
BOOTROM_WRITE_TIMEOUT = 30
LK_PRODUCT = re.compile(pattern=rb"\0product\0([A-Z0-9_]+)\0")
LK_PRODUCT_SECTORS = 1024
LK_SLOTS = ("lk_a", "lk_b")
OPEN_GRACE = 1
REPLUG_WAIT = 600
SHORT_WAIT = 5
STEPS_AFTER_THE_CHAIN = 2


class UnreadError(Exception):
    def __init__(self, *, error: BaseException | None = None, slot: str) -> None:
        super().__init__(slot)
        self.error = error
        self.slot = slot


def answering_payload() -> Client | None:
    failures: dict[str, float] = {}
    for name in bootrom_ports(found=mediatek_ports()):
        live = joined_payload(failures=failures, name=name)
        if live is not None:
            return live
    return None


def ask_for_short() -> None:
    warn(
        text=f"Short the {title()}'s test point and plug it in. The run waits for"
        " its bootrom, then says when the short may come off.\n\n"
        + short_gesture(device=SESSION.device),
    )
    status(text="Waiting for the bootrom.")


def await_amonet_fastboot(*, little_kernel: str) -> None:
    PROGRESS.begin(estimate=30, label="waiting for amonet's fastboot")
    watch = DriverWatch()
    for _ in range(30):
        if watch.confirmed():
            command = invocation(options=sys.argv[1:])
            raise FatalError(
                message=f"{DRIVER_MISSING} After that, run {command} again."
            )
        try:
            if in_fastboot() and (
                not little_kernel or getvar(name="lk_build_desc") == little_kernel
            ):
                PROGRESS.end()
                return
        except subprocess.TimeoutExpired:
            pass
        time.sleep(2)
    raise FatalError(message=f"the {title()} did not come back in amonet's fastboot")


def await_bootrom_port(
    *, deadline: float, erase: Callable[[], str] | None, preloaders: set[str]
) -> serial.Serial | None:
    failures: dict[str, float] = {}
    missed = 0
    while True:
        found = mediatek_ports()
        failures = {name: when for name, when in failures.items() if name in found}
        preloaders &= set(found)
        for name in bootrom_ports(found=found):
            port = open_bootrom(failures=failures, name=name)
            if port is not None:
                return port
        for name in sorted(found):
            if found[name] != ProductId.PRELOADER or name in preloaders:
                continue
            preloaders.add(name)
            if not erase and not SESSION.short:
                return None
            if SESSION.short:
                missed += 1
                say_missed_short(count=missed)
        if time.monotonic() >= deadline:
            raise FatalError(
                message=f"the {title()}'s bootrom did not show up as a serial port.\n"
                + no_port_help()
            )
        time.sleep(PORT_POLL_INTERVAL)


def await_port_gone(*, deadline: float, name: str) -> None:
    while name in mediatek_ports() and time.monotonic() < deadline:
        time.sleep(PORT_POLL_INTERVAL)


def bootloader_plan(
    *, amonet: pathlib.Path, live: Emmc, unlock: Unlock
) -> tuple[Action, ...]:
    check_emmc(live=live)
    try:
        raw = bootrom.read(count=TABLE_SECTORS, first=0, payload=live)
    except (OSError, UsbdlError) as error:
        raise FatalError(
            message=f"the {title()}'s partition table could not be read: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    entries = raw[2 * SECTOR_SIZE :][:ENTRIES_SIZE]
    if gpt_intact(entries=entries, header=raw[SECTOR_SIZE : 2 * SECTOR_SIZE]):
        check_bootloaders(entries=entries, live=live, unlock=unlock)
    try:
        resolved = resolve(raw=raw, source=amonet, unlock=unlock)
    except (FileNotFoundError, KeyError, ValueError) as error:
        raise FatalError(
            message=f"{unlock.name} does not fit this {title()}: {error.args[0]}."
            f" {unwritten()} " + again()
        ) from error
    kinds = [action.kind for action in resolved]
    if bootrom.REBOOT not in kinds:
        return resolved
    return resolved[: kinds.index(bootrom.REBOOT) + 1]


def bootrom_client(
    *, deadline: float, erase: Callable[[], str] | None
) -> tuple[Bootrom | None, Client | None]:
    overall = time.monotonic() + BOOTROM_STEP_TIMEOUT
    preloaders = {
        name
        for name, product in mediatek_ports().items()
        if product == ProductId.PRELOADER
    }
    while True:
        port = await_bootrom_port(deadline=deadline, erase=erase, preloaders=preloaders)
        if port is None:
            return None, None
        live = joined_client(port=port)
        if live is not None:
            return None, live
        client = Bootrom(port=port)
        try:
            client.handshake()
        except (HandshakeTimeoutError, OSError) as error:
            with contextlib.suppress(OSError):
                client.port.close()
            if SESSION.short:
                raise FatalError(
                    message=f"the {title()}'s bootrom did not answer ({error})."
                    f" {unwritten()} Unplug the {title()}. " + again()
                ) from error
            PROGRESS.note(
                message=f"The {title()}'s bootrom did not answer ({error}). Unplug"
                f" the {title()} and plug it back in; the run continues when its"
                " bootrom returns."
            )
            await_port_gone(deadline=overall, name=port.name)
            if time.monotonic() >= overall:
                raise FatalError(
                    message=f"the {title()}'s bootrom never answered a handshake."
                    f" {unwritten()} Unplug the {title()}. " + again()
                ) from error
            deadline = min(overall, time.monotonic() + REPLUG_WAIT)
        except UsbdlError as error:
            with contextlib.suppress(OSError):
                client.port.close()
            raise FatalError(
                message=f"the {title()}'s bootrom did not answer as one: {error}."
                f" {unwritten()} Unplug the {title()}. " + again()
            ) from error
        else:
            with contextlib.suppress(OSError, UsbdlError):
                SESSION.hardware_code = client.hardware_code()
            return client, None


def bootrom_ports(*, found: dict[str, int | None]) -> list[str]:
    named = sorted(
        name for name, product in found.items() if product == ProductId.BOOTROM
    )
    if len(named) > 1:
        raise FatalError(message=f"{MORE_THAN_ONE}. {unwritten()}")
    return named


def bootrom_step(  # ruff: ignore[too-many-arguments]
    *,
    amonet: pathlib.Path,
    erase: Callable[[], str] | None,
    little_kernel: str,
    payload: pathlib.Path,
    tail: int | None,
    unlock: Unlock,
) -> bool:
    live = None if erase else answering_payload()
    if live is None:
        live = started_payload(erase=erase, payload=payload)
    if live is None:
        return False
    actions = bootrom.check(
        actions=bootloader_plan(amonet=amonet, live=live, unlock=unlock)
    )
    counted = bootrom.counted(actions=actions)
    if tail is not None:
        PROGRESS.steps = PROGRESS.step + counted + STEPS_AFTER_THE_CHAIN + tail
    elif PROGRESS.steps:
        PROGRESS.steps += counted
    SESSION.boot0_erased = True
    bootrom.execute(actions=actions, payload=live)
    with contextlib.suppress(OSError):
        live.port.close()
    SESSION.boot0_erased = False
    await_amonet_fastboot(little_kernel=little_kernel)
    return True


def check_bootloaders(*, entries: bytes, live: Emmc, unlock: Unlock) -> None:
    if not unlock.device.named_by_bootloader:
        return
    want = unlock.device.product
    named = lk_products(entries=entries, live=live)
    other = sorted(named - {want})
    if other:
        raise FatalError(
            message=f"the {title()}'s bootloader names its product {', '.join(other)},"
            f" not {want}, so it is not an {unlock.device.title}."
            f" {unwritten()} Unplug it, then run `firebreak` again: it reads which"
            " Echo this is from the Echo itself."
        )
    if want not in named:
        raise FatalError(
            message="neither lk_a nor lk_b holds a bootloader that names its"
            f" product, so this run cannot tell that this is an"
            f" {unlock.device.title}. {unwritten()} Unplug the {title()}. "
            + asked_for()
        )


def check_emmc(*, live: Emmc) -> None:
    try:
        live.switch_partition(partition=EmmcArea.USER)
        block = live.read_block(index=0)
    except (OSError, UsbdlError) as error:
        said = str(error)
    else:
        if bootrom.switched(block=block, partition=EmmcArea.USER):
            return
        wanted = bootrom.USER_AREA_SIGNATURE
        said = (
            f"block 0 of its user area ends {block[-len(wanted) :]!r}, not {wanted!r}"
        )
    raise FatalError(
        message=f"the {title()}'s eMMC did not answer{short_hint()}: {said}."
        f" {unwritten()} Unplug the {title()}. " + again()
    )


def countdown() -> None:
    text = "The bootrom answered. The short may come off now; continuing{}."
    if not sys.stdout.isatty():
        warn(text=text.format(f" in {SHORT_WAIT} s"))
        time.sleep(SHORT_WAIT)
        return
    for left in range(SHORT_WAIT, 0, -1):
        status(text=text.format(f" in {left} s"))
        time.sleep(1)
    status(text=text.format(""))
    print()


def exploit(*, client: Bootrom, payload: pathlib.Path) -> Client:
    data = payload.read_bytes()
    try:
        client.disable_watchdog()
        if SESSION.short:
            countdown()
        range_check.defeat(bootrom=client)
        live = start_payload(bootrom=client, client=Client, payload=data)
    except NotReadyError as error:
        raise FatalError(
            message=f"the unlock did not start{short_hint()}: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    except (OSError, UsbdlError) as error:
        raise FatalError(
            message=f"the exploit did not go through the {title()}'s bootrom: {error}."
            f" {unwritten()} Unplug the {title()}. " + again()
        ) from error
    return live


def joined_client(*, port: serial.Serial) -> Client | None:
    live = Client(port=port, timeout=READ_TIMEOUT)
    try:
        answered = switched_payload(live=live)
    except (FatalError, OSError, UsbdlError):
        answered = False
    return live if answered else None


def joined_payload(*, failures: dict[str, float], name: str) -> Client | None:
    connection = open_bootrom(failures=failures, name=name)
    if connection is None:
        return None
    live = joined_client(port=connection)
    if live is not None:
        return live
    with contextlib.suppress(OSError):
        connection.close()
    return None


def keep_trying(*, message: str) -> None:
    said = message + ". The run keeps trying."
    if not SESSION.short:
        PROGRESS.note(message=said)
        return
    if sys.stdout.isatty():
        print()
    warn(text=said)
    status(text="Waiting for the bootrom.")


def lk_products(*, entries: bytes, live: Emmc) -> set[str]:
    try:
        return lk_reads(entries=entries, live=live)
    except UnreadError as unread:
        if unread.error is None:
            raise FatalError(
                message=f"the {title()}'s partition table has no {unread.slot}."
                f" {unwritten()} Unplug the {title()}. " + asked_for()
            ) from None
        raise FatalError(
            message=f"the {title()}'s {unread.slot} could not be read:"
            f" {unread.error}. {unwritten()} Unplug the {title()}. " + again()
        ) from unread.error


def lk_reads(*, entries: bytes, live: Emmc) -> set[str]:
    parts = partition_map(entries=entries)
    named: set[str] = set()
    for slot in LK_SLOTS:
        part = parts.get(slot)
        if part is None:
            raise UnreadError(slot=slot)
        try:
            held = bootrom.read(
                count=min(part.sectors, LK_PRODUCT_SECTORS),
                first=part.first,
                payload=live,
            )
        except (OSError, UsbdlError) as error:
            raise UnreadError(error=error, slot=slot) from error
        named.update(found.decode() for found in LK_PRODUCT.findall(held))
    return named


def open_bootrom(*, failures: dict[str, float], name: str) -> serial.Serial | None:
    try:
        return open_serial_port(name=name, write_timeout=BOOTROM_WRITE_TIMEOUT)
    except OSError as error:
        first = failures.setdefault(name, time.monotonic())
        if first and time.monotonic() - first >= OPEN_GRACE:
            failures[name] = 0
            keep_trying(message=f"Cannot open {name}: {error}")
        return None


def open_serial_port(*, name: str, write_timeout: float) -> serial.Serial:
    import serial  # ruff: ignore[import-outside-top-level]

    return serial.Serial(
        baudrate=BAUD_RATE,
        port=name,
        timeout=READ_TIMEOUT,
        write_timeout=write_timeout,
    )


def payload_device(*, live: Emmc) -> Device | None:
    PROGRESS.begin(estimate=5, label="reading which Echo this is")
    named, why = table_products(live=live)
    if named is None:
        PROGRESS.end(failed=True)
        warn(
            text=f"The bootloader in the {title()}'s flash was not read:"
            f" {why.rstrip('.')}."
        )
        return None
    PROGRESS.end()
    return next((each for each in DEVICES if each.product in named), None)


def said(*, error: BaseException) -> str:
    return str(error) or type(error).__name__


def say_missed_short(*, count: int) -> None:
    if sys.stdout.isatty():
        print()
    show(
        kind=Kind.WARN,
        text=paint(
            code=ANSIColor.RED,
            text=f"Short {count} missed: the {title()} started normally. Unplug, short,"
            " and plug it in again.",
        ),
    )
    status(text="Waiting for the bootrom.")


def short_hint() -> str:
    return ", most likely because the short was still on" if SESSION.short else ""


def started_payload(
    *, erase: Callable[[], str] | None, payload: pathlib.Path
) -> Client | None:
    if erase:
        SESSION.boot0_erased = True
        failure = erase()
        if failure:
            raise FatalError(message=failure)
    else:
        PROGRESS.begin(estimate=40, label="waiting for the bootrom")
    client, live = bootrom_client(
        deadline=time.monotonic() + (60 if erase else 600), erase=erase
    )
    if live is not None:
        return live
    if client is None:
        SESSION.boot0_erased = False
        PROGRESS.note(
            message=f"The {title()} started its preloader, so boot0 is intact and it"
            " needs no bootrom step."
        )
        return None
    return exploit(client=client, payload=payload)


def stock_preloader(*, build: str, payload: pathlib.Path, preloader: bytes) -> None:
    PROGRESS.begin(estimate=10, label="waiting for the bootrom")
    client, joined = bootrom_client(deadline=time.monotonic() + MINUTE, erase=None)
    if client is None and joined is None:
        raise FatalError(
            message=f"the {title()} started a preloader, so boot0 was not clear and the"
            " RPMB was not zeroed. " + again()
        )
    live = joined if joined is not None else exploit(client=client, payload=payload)
    check_emmc(live=live)
    PROGRESS.end()
    written = (
        Action(expect=b"AMZN", kind=bootrom.ZERO_RPMB, label="zero the RPMB"),
        Action(
            data=preloader,
            kind=Write.__name__,
            label=f"write the {build} preloader to boot0",
            length=len(preloader),
            offset=0,
            target=BOOT0,
        ),
    )
    started = (Action(kind=bootrom.REBOOT, label=f"restarting into stock {build}"),)
    bootrom.execute(
        actions=written if SESSION.fastboot else written + started, payload=live
    )
    with contextlib.suppress(OSError):
        live.port.close()
    if SESSION.fastboot:
        SESSION.held = True
    SESSION.boot0_erased = False


def switched_payload(*, live: Client) -> bool:
    if not live.probed_send(
        arguments=(EmmcArea.USER,), command=Command.SWITCH_PARTITION
    ):
        return False
    if not bootrom.switched(block=live.read_block(index=0), partition=EmmcArea.USER):
        return False
    live.timeout = READ_TIMEOUT
    bootrom.switch(partition=EmmcArea.USER, payload=live)
    return True


def table_products(*, live: Emmc) -> tuple[set[str] | None, str]:
    try:
        live.switch_partition(partition=EmmcArea.USER)
        block = live.read_block(index=0)
        if not bootrom.switched(block=block, partition=EmmcArea.USER):
            return None, "its user area did not read as itself"
        raw = bootrom.read(count=TABLE_SECTORS, first=0, payload=live)
    except (OSError, UsbdlError) as error:
        return None, f"its partition table could not be read: {said(error=error)}"
    entries = raw[2 * SECTOR_SIZE :][:ENTRIES_SIZE]
    if not gpt_intact(entries=entries, header=raw[SECTOR_SIZE : 2 * SECTOR_SIZE]):
        return None, "its partition table failed its checksums"
    try:
        return lk_reads(entries=entries, live=live), ""
    except UnreadError as unread:
        if unread.error is None:
            return None, f"its partition table has no {unread.slot}"
        return None, f"its {unread.slot} could not be read: {said(error=unread.error)}"


def unwritten() -> str:
    return "Only boot0 was erased." if SESSION.boot0_erased else "Nothing was written."
