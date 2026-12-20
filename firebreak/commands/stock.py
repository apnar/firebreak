from __future__ import annotations

import contextlib
import dataclasses
import enum
import os
import shutil
import subprocess
import time
import zipfile
from typing import TYPE_CHECKING

from firebreak import updates
from firebreak.cache import CACHE, digest
from firebreak.commands.survey import build_properties
from firebreak.devices import ADB_OFF_BUILDS, BUILDS, FIREOS5_BUILDS, biscuit
from firebreak.formats.android.gpt import SECTOR_SIZE, gpt_intact, stock_gpt
from firebreak.formats.android.ota import extract
from firebreak.plan.plan import (
    BOOTLOADER_CONTROL_BLOCK,
    BOOTLOADER_CONTROL_BLOCK_OFFSET,
    TABLE_SECTORS,
)
from firebreak.reach.bootrom_step import stock_preloader
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    adb_shell,
    in_fastboot,
    last_line,
    md5_mismatch,
    run,
)
from firebreak.reach.twrp import (
    DISK,
    clear_boot0,
    detect_dd,
    no_truncate,
    read_sectors,
    unmount,
    wait_for_twrp_start,
    write,
)
from firebreak.run import screen
from firebreak.run.fireos.common import DISCARD_READ_BACK, DISCARD_SEED, DISCARD_TARGET
from firebreak.run.fireos.wipe import DISCARD_KEPT, discard_note
from firebreak.run.report import whole
from firebreak.run.unlock import amonet_payload
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    ANSIColor,
    FatalError,
    Kind,
    again,
    overwriting,
    paint,
    passed,
    show,
    title,
    warn,
)

if TYPE_CHECKING:
    import pathlib
    import threading
    from collections.abc import Generator

    from firebreak.formats.android.gpt import Partition, Table
    from firebreak.plugin import Device


CHAIN_TEE = ("tee2", "tee1")
COUNTDOWN = 10
DISCARD_UNCHECKED = "discard-unchecked"
FORMATTED_OK = "formatted"
MISC = "misc"
NAMED = "device-named"
STOCK_STEPS = 16
TICKS = 10
TWRP_VERSIONS = ("3.2.", "3.7.")


class Shell(enum.Enum):
    BOOT_AREA = (
        "d=dd; toybox dd --help >/dev/null 2>&1 && d='toybox dd'; "
        "echo 0 > /sys/block/mmcblk0{area}/force_ro; "
        "$d if={source} of=/dev/block/mmcblk0{area} bs=1048576 2>/dev/null; "
        "echo 1 > /sys/block/mmcblk0{area}/force_ro; sync; "
        "echo 3 > /proc/sys/vm/drop_caches"
    )
    FORMATTED = (
        "c=0\n(\n"
        + DISCARD_TARGET
        + DISCARD_SEED
        + ") && c=1\n"
        + "mke2fs -q -t ext4 {cache} && mke2fs -q -t ext4 {userdata} || exit 1\n"
        + '[ "$c" = 1 ] && (\n'
        + DISCARD_TARGET
        + DISCARD_READ_BACK
        + ") || echo {unchecked}\n"
        + "echo {ok}\n"
    )
    TOOLS = (
        "m=; for t in sgdisk mke2fs blockdev md5sum; do"
        ' command -v "$t" >/dev/null 2>&1 || which "$t" >/dev/null 2>&1'
        ' || m="$m $t"; done; echo "tools:$m"'
    )


@dataclasses.dataclass(frozen=True)
class Step:
    estimate: int
    image: str
    label: str
    partition: str


WRITES = (
    Step(
        estimate=240,
        image="system",
        label="write the system image to system_a",
        partition="system_a",
    ),
    Step(
        estimate=240,
        image="system",
        label="write the system image to system_b",
        partition="system_b",
    ),
    Step(
        estimate=10,
        image="boot",
        label="write boot image to boot_a",
        partition="boot_a",
    ),
    Step(
        estimate=10,
        image="boot",
        label="write boot image to boot_b",
        partition="boot_b",
    ),
    Step(
        estimate=5,
        image="misc",
        label="write misc, slot a marked good",
        partition="misc",
    ),
)


def boot0_image(*, work: pathlib.Path) -> None:
    node = adb_shell(command="[ -b /dev/block/mmcblk0boot0 ] && echo block")
    if last_line(said=node) != "block":
        raise FatalError(
            message="/dev/block/mmcblk0boot0 is not a block device, so the"
            " preloader would be written to a file and read back from it"
        )
    boot0 = adb_shell(command="cat /sys/block/mmcblk0boot0/size")
    preloader = (work / "preloader.img").read_bytes()
    if not boot0.isdigit() or len(preloader) > int(boot0) * 512:
        raise FatalError(message=f"preloader.img does not fit boot0 ({boot0} sectors)")
    (work / "boot0.img").write_bytes(data=preloader.ljust(int(boot0) * 512, b"\0"))


def built_images(*, table: Table, work: pathlib.Path) -> dict[str, pathlib.Path]:
    files = {}
    for name, data in (
        ("gpt-primary.bin", table.primary),
        ("gpt-backup.bin", table.backup),
    ):
        files[name] = work / name
        files[name].write_bytes(data=data)
    boot = work / "boot.img"
    boot_size = table.partitions["boot_a"].size
    files["boot"] = work / "boot16.img"
    files["boot"].write_bytes(data=boot.read_bytes().ljust(boot_size, b"\0"))
    files["expdb"] = work / "expdb.zero"
    files["expdb"].write_bytes(data=b"\0" * table.partitions["expdb"].size)
    misc = bytearray(table.partitions["misc"].size)
    misc[
        BOOTLOADER_CONTROL_BLOCK_OFFSET : BOOTLOADER_CONTROL_BLOCK_OFFSET
        + len(BOOTLOADER_CONTROL_BLOCK)
    ] = BOOTLOADER_CONTROL_BLOCK
    files["misc"] = work / "misc.img"
    files["misc"].write_bytes(data=misc)
    for image in ("system", "tee", "lk"):
        files[image] = work / (image + ".img")
    return files


def chain_writes() -> tuple[Step, ...]:
    live = (
        "lk_b" if adb_shell(command="getprop ro.boot.slot_suffix") == "_b" else "lk_a"
    )
    spare = "lk_a" if live == "lk_b" else "lk_b"
    first, last = CHAIN_TEE
    return (
        Step(
            estimate=5,
            image="lk",
            label=f"write LK image to {spare} (spare slot)",
            partition=spare,
        ),
        Step(
            estimate=5,
            image="tee",
            label=f"write TEE image to {first} (backup)",
            partition=first,
        ),
        Step(
            estimate=5,
            image="expdb",
            label="zero expdb (amonet kaeru payload)",
            partition="expdb",
        ),
        Step(
            estimate=5,
            image="lk",
            label=f"write LK image to {live} (live slot)",
            partition=live,
        ),
        Step(
            estimate=5,
            image="tee",
            label=f"write TEE image to {last} (primary)",
            partition=last,
        ),
    )


def check_images_fit(*, files: dict[str, pathlib.Path], table: Table) -> None:
    for step in (*writes(), *chain_writes()):
        if files[step.image].stat().st_size > table.partitions[step.partition].size:
            raise FatalError(
                message=f"{files[step.image].name} does not fit {step.partition}"
            )


def check_twrp(*, device: Device) -> None:
    wait_for_twrp_start(accept=known_twrp)
    detect_dd(asked=adb_shell)
    tools = last_line(said=adb_shell(command=Shell.TOOLS.value))
    if not tools.startswith("tools:"):
        raise FatalError(
            message=f"the {title()} did not answer which tools it has: " + tools
        )
    if tools != "tools:":
        raise FatalError(message="this TWRP has no" + tools[len("tools:") :])
    named = whole(
        marker=NAMED,
        said=adb_shell(command=f"getprop ro.product.device; echo {NAMED}"),
    )
    if named is None:
        raise FatalError(
            message="TWRP's answer for which device this is came back cut, so"
            " nothing was written"
        )
    if named != device.name:
        raise FatalError(
            message=f"this is not an {device.title}: TWRP reports the device {named!r}"
        )


def confirm(*, build: str, table: bool = True) -> None:
    if table:
        passed(message=f"stock partition table built from this {title()}'s own table")
    warn(
        text=f"About to overwrite this {title()}'s bootloaders, system and data with"
        f" stock {build}."
    )
    warn(text="Root is gone afterwards; firebreak puts it back.")
    seconds = 0 if SESSION.no_wait else COUNTDOWN
    try:
        touched = screen.countdown(seconds=seconds)
        stopped = (
            any(counted(left=left, touched=touched) for left in range(seconds, 0, -1))
            or screen.tapped()
        )
    except KeyboardInterrupt:
        stopped = True
    finally:
        screen.resume()
    if stopped:
        print()
        raise FatalError(message="stopped; nothing was written", prefix="")
    starting = "Starting now."
    show(
        kind=Kind.WARN,
        text=f"\r{paint(code=ANSIColor.YELLOW, text=starting)}"
        if SESSION.no_wait
        else overwriting(text=starting, width=33),
    )


def counted(*, left: int, touched: threading.Event) -> bool:
    show(
        end="",
        flush=True,
        kind=Kind.WARN,
        text="\r"
        + paint(
            code=ANSIColor.YELLOW, text=f"Starting in {left:2d} s. Ctrl-C cancels."
        ),
    )
    for _ in range(TICKS):
        if touched.is_set():
            return True
        time.sleep(1 / TICKS)
    return touched.is_set()


def ends_in_fastboot() -> bool:
    return SESSION.fastboot and not ARGUMENTS.target.device.fastboot_command


def formatted(*, cache: Partition, userdata: Partition) -> None:
    output = adb_shell(
        command=Shell.FORMATTED.value.format(
            cache=f"{DISK}p{cache.number}",
            dd=SESSION.dd,
            kept=DISCARD_KEPT,
            no_truncate=no_truncate(),
            ok=FORMATTED_OK,
            unchecked=DISCARD_UNCHECKED,
            userdata=f"{DISK}p{userdata.number}",
        ),
    )
    if last_line(said=output) != FORMATTED_OK:
        raise FatalError(message="cache and userdata did not format; do not reboot")
    discard_note(said=output)
    if DISCARD_UNCHECKED in output.split(sep="\n"):
        PROGRESS.note(
            message=f"firebreak could not check that the {title()}'s userdata"
            " reads back as erased, so its old data may still be readable."
            " Continuing."
        )


def known_twrp(*, version: str) -> None:
    if not version.startswith(TWRP_VERSIONS):
        raise FatalError(
            message=f"this needs a TWRP for this {title()}: a 3.2 or a 3.7,"
            f" the {biscuit.BBOE_TWRP_VERSION} that firebreak installs"
            " included"
        )


def made_for(*, update: pathlib.Path) -> str:
    with zipfile.ZipFile(file=update) as archive:
        named = build_properties(archive=archive).get("ro.product.device", "")
    return named.removesuffix("_puffin")


def ota_images(*, build: str, device: Device, work: pathlib.Path) -> None:
    update = updates.download(build=build, builds=BUILDS[device])
    made = made_for(update=update)
    if made != device.name:
        raise FatalError(
            message=f"OTA {build} is for {made!r}, not {device.name}, so nothing"
            " was written"
        )
    extract(update=update, work=work)


def reboot_into_fastboot() -> None:
    PROGRESS.begin(estimate=20, label="restarting into fastboot")
    with contextlib.suppress(subprocess.TimeoutExpired):
        run(arguments=["adb", "reboot", "bootloader"], timeout=60)
    wait_for_fastboot()


def restore(  # ruff: ignore[complex-structure]
    *,
    backup_sector: int,
    build: str,
    files: dict[str, pathlib.Path],
    parts: dict[str, Partition],
    work: pathlib.Path,
) -> None:
    unmount()

    PROGRESS.begin(estimate=5, label="clear the preloader header (boot0)")
    SESSION.boot0_erased = True
    clear_boot0()
    PROGRESS.end()

    for step in writes():
        write(
            estimate=step.estimate,
            label=step.label,
            number=parts[step.partition].number,
            path=files[step.image],
            sector=parts[step.partition].first,
        )
    write(
        estimate=5,
        label="write the stock table (backup)",
        path=files["gpt-backup.bin"],
        sector=backup_sector,
    )
    write(
        estimate=5,
        label="write the stock table (primary)",
        path=files["gpt-primary.bin"],
        sector=0,
    )

    PROGRESS.begin(estimate=30, label="format cache and userdata")
    if "No problems found" not in adb_shell(command="sgdisk --verify " + DISK):
        raise FatalError(message="sgdisk does not accept the new table; do not reboot")
    unmount(started=True)
    adb_shell(command="blockdev --rereadpt " + DISK)
    if adb_shell(command='grep -c "mmcblk0p1[78]$" /proc/partitions') != "0":
        raise FatalError(
            message="the kernel still sees amonet's partitions; do not reboot,"
            " reread the table first"
        )
    userdata, cache = parts["userdata"], parts["cache"]
    kibibytes = userdata.size // 1024
    if not adb_shell(
        command=f'grep " {kibibytes} mmcblk0p{userdata.number}$" /proc/partitions'
    ):
        raise FatalError(message="userdata is not its stock size; do not reboot")
    formatted(cache=cache, userdata=userdata)
    PROGRESS.end()

    for step in chain_writes():
        write(
            estimate=step.estimate,
            label=step.label,
            number=parts[step.partition].number,
            path=files[step.image],
            sector=parts[step.partition].first,
        )

    if build in biscuit.BOOTROM_BUILDS:
        PROGRESS.begin(estimate=5, label="restarting into the bootrom")
        with contextlib.suppress(subprocess.TimeoutExpired):
            run(arguments=["adb", "shell", "-n", "reboot"], timeout=60)
        stock_preloader(
            build=build,
            payload=amonet_payload(),
            preloader=(work / "preloader.img").read_bytes(),
        )
        return

    PROGRESS.begin(estimate=5, label="write preloader to boot0")
    preloader = work / "boot0.img"
    staged = DOT_TEMPORARY_DIRECTORY / "pl.img"
    if run(arguments=["adb", "push", preloader, staged], timeout=120).returncode != 0:
        raise FatalError(
            message=f"the preloader did not reach the {title()}; do not reboot"
        )
    adb_shell(command=Shell.BOOT_AREA.value.format(area="boot0", source=staged))
    wrong = md5_mismatch(
        command="md5sum /dev/block/mmcblk0boot0",
        want=digest(kind="md5", path=preloader),
    )
    if wrong:
        raise FatalError(
            message=f"boot0 does not match the {build} preloader{wrong}; do not reboot"
        )
    SESSION.boot0_erased = False
    PROGRESS.end()

    if ends_in_fastboot():
        reboot_into_fastboot()
        return
    device = ARGUMENTS.target.device
    if build in FIREOS5_BUILDS[device] | ADB_OFF_BUILDS[device]:
        PROGRESS.begin(estimate=5, label=f"restarting into stock {build}")
    else:
        PROGRESS.begin(estimate=90, label=f"waiting for stock {build}")
    with contextlib.suppress(subprocess.TimeoutExpired):
        run(arguments=["adb", "shell", "-n", "reboot"], timeout=60)


@contextlib.contextmanager
def restoring(*, build: str) -> Generator[None]:
    try:
        yield
    except subprocess.TimeoutExpired as error:
        raise FatalError(
            message=f"{' '.join(map(str, error.cmd))} did not finish in"
            f" {error.timeout:.0f} seconds. Do not reboot. " + again()
        ) from error
    except KeyboardInterrupt:
        if PROGRESS.step == PROGRESS.steps:
            raise FatalError(
                message=f"stopped; stock {build} is in place", prefix=""
            ) from None
        raise FatalError(
            message=f"stopped part way. Do not reboot the {title()}. " + again()
        ) from None


def stage_restore() -> None:
    with work_folder() as work:
        stage_restore_in(work=work)


def stage_restore_in(*, work: pathlib.Path) -> None:
    build = ARGUMENTS.build
    device = ARGUMENTS.target.device
    ota_images(build=build, device=device, work=work)
    check_twrp(device=device)
    table = stock_table()
    files = built_images(table=table, work=work)
    check_images_fit(files=files, table=table)
    boot0_image(work=work)
    confirm(build=build)
    with restoring(build=build):
        restore(
            backup_sector=table.backup_sector,
            build=build,
            files=files,
            parts=table.partitions,
            work=work,
        )


def stock_steps() -> int:
    return STOCK_STEPS - len(WRITES) + len(writes())


def stock_table() -> Table:
    raw = read_sectors(count=TABLE_SECTORS, start=0)
    if not gpt_intact(
        entries=raw[2 * SECTOR_SIZE :], header=raw[SECTOR_SIZE : 2 * SECTOR_SIZE]
    ):
        size = adb_shell(command=f"blockdev --getsize64 {DISK}")
        if not size.isdigit():
            raise FatalError(message=f"could not read the {title()}'s disk size")
        tail = read_sectors(count=33, start=int(size) // 512 - 33)
        raw = raw[:512] + tail[-512:] + tail[:-512]
        show(text="the primary partition table is damaged; using the backup")
    saved = CACHE / f"current-gpt-{os.environ['ANDROID_SERIAL']}.bin"
    if not saved.exists():
        earlier = sorted(
            CACHE.glob(f"stock-*/{saved.name}"), key=lambda path: path.stat().st_mtime
        )
        if earlier:
            shutil.copy2(dst=saved, src=earlier[0])
        else:
            saved.write_bytes(data=raw)
    return stock_gpt(raw=raw)


def wait_for_fastboot() -> None:
    deadline = time.monotonic() + 120
    while True:
        with contextlib.suppress(subprocess.TimeoutExpired):
            if in_fastboot():
                break
        if time.monotonic() > deadline:
            raise FatalError(
                message=f"the {title()} did not reach fastboot within 2 minutes. "
                + again()
            )
        time.sleep(2)
    PROGRESS.end()


@contextlib.contextmanager
def work_folder() -> Generator[pathlib.Path]:
    work = CACHE / f"stock-{os.environ.get('ANDROID_SERIAL') or 'unknown'}"
    shutil.rmtree(ignore_errors=True, path=work)
    work.mkdir(parents=True)
    try:
        yield work
    finally:
        shutil.rmtree(ignore_errors=True, path=work)


def writes() -> tuple[Step, ...]:
    if not ARGUMENTS.target.device.unlock_keeps_misc:
        return WRITES
    return tuple(step for step in WRITES if step.partition != MISC)
