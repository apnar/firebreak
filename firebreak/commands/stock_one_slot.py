from __future__ import annotations

import contextlib
import hashlib
import pathlib
import subprocess
import tempfile
import zipfile

from firebreak import updates
from firebreak.cache import CACHE
from firebreak.commands.stock import (
    check_twrp,
    confirm,
    ends_in_fastboot,
    made_for,
    reboot_into_fastboot,
    work_folder,
)
from firebreak.devices import BUILDS
from firebreak.formats.android.ota import extract
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    adb_shell,
    last_line,
    push_checked,
    run,
)
from firebreak.reach.twrp import (
    DISK,
    hashed,
    no_truncate,
    partitions,
    unmount,
    write,
    write_system,
)
from firebreak.run import screen
from firebreak.run.fireos.system import system_image
from firebreak.run.fireos.wipe import wipe_userdata
from firebreak.ui import ARGUMENTS, PROGRESS, SESSION, FatalError, again, title

BOOT0 = "/dev/block/mmcblk0boot0"
BOOT0_SECONDS = 5
COPY_BYTES = 0x40000
HEADER_BYTES = 0x800
HEADER_MAGIC = b"EMMC_BOOT"
LAYOUT_MAGIC = b"BRLYT"
LAYOUT_OFFSET = 0x200
PAIRS = (
    ("second", "preloader.hdr1", 0x800, 0x41000),
    ("first", "preloader.hdr0", 0x0, 0x1000),
)
SIZE_OK = "size-ok"
STEPS = 10
SYSTEM_SECONDS = 120
WHOLE_BOOT0 = "images/preloader.img"
WRITES = (
    ("boot", "boot.img", "write the stock boot image"),
    ("tee2", "tee.img", "write the stock TEE (tee2)"),
    ("lk", "lk.img", "write the stock LK"),
    ("tee1", "tee.img", "write the stock TEE over the payload (tee1)"),
    ("expdb", "expdb.zero", "zero expdb (amonet kaeru payload)"),
)
WRITE_BOOT0 = (
    "echo 0 > /sys/block/mmcblk0boot0/force_ro;"
    " {dd} if={source} of={node} bs=512 seek={seek}{no_truncate} 2>/dev/null;"
    " echo 1 > /sys/block/mmcblk0boot0/force_ro; sync;"
    " echo 3 > /proc/sys/vm/drop_caches"
)
WRITE_SECONDS = 10


def archived_parts(*, archive: zipfile.ZipFile) -> tuple[bytes, dict[str, bytes]]:
    if WHOLE_BOOT0 in archive.namelist():
        return boot0_parts(image=archive.read(name=WHOLE_BOOT0))
    return archive.read(name="images/preloader.bin"), {
        name: archive.read(name=f"images/{name}") for _, name, _, _ in PAIRS
    }


def boot0_parts(*, image: bytes) -> tuple[bytes, dict[str, bytes]]:
    headers = {name: image[at : at + HEADER_BYTES] for _, name, at, _ in PAIRS}
    copies = {
        image[copy : region_end(header=headers[name])] for _, name, _, copy in PAIRS
    }
    return (copies.pop() if len(copies) == 1 else b""), headers


def boot0_written(*, data: bytes, label: str, offset: int) -> None:
    read = (
        f"{SESSION.dd} if={BOOT0} bs=512 skip={offset // 512}"
        f" count={len(data) // 512} 2>/dev/null | md5sum"
    )
    want = hashlib.md5(data, usedforsecurity=False).hexdigest()
    if hashed(command=read, remote=BOOT0, size=len(data)) == want:
        return
    staged = DOT_TEMPORARY_DIRECTORY / "boot0-part.img"
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        image = pathlib.Path(temporary) / "boot0-part.img"
        image.write_bytes(data=data)
        push_checked(local=image, remote=staged)
    adb_shell(
        command=WRITE_BOOT0.format(
            dd=SESSION.dd,
            no_truncate=no_truncate(),
            node=BOOT0,
            seek=offset // 512,
            source=staged,
        )
    )
    got = hashed(command=read, remote=BOOT0, size=len(data))
    if got != want:
        raise FatalError(
            message=f"{label} did not verify: read {got or 'nothing'}, expected"
            f" {want}; do not reboot"
        )


def check_boot0(*, preloader: bytes) -> None:
    node = adb_shell(command=f"[ -b {BOOT0} ] && echo block")
    if last_line(said=node) != "block":
        raise FatalError(
            message=f"{BOOT0} is not a block device, so the preloader would be"
            " written to a file and read back from it"
        )
    said = adb_shell(command=f"cat /sys/block/mmcblk0boot0/size; echo {SIZE_OK}")
    lines = said.split(sep="\n")
    sectors = lines[-2].strip() if lines[-1:] == [SIZE_OK] and len(lines) > 1 else ""
    last = max(copy for *_, copy in PAIRS) + len(preloader)
    if not sectors.isdigit() or last > int(sectors) * 512:
        raise FatalError(
            message=f"the preloader's two copies do not fit boot0 ({sectors} sectors)"
        )


def check_fit(*, part: dict[str, tuple[int, int, int]], work: pathlib.Path) -> None:
    for name, image, _ in WRITES:
        if name not in part:
            raise FatalError(
                message=f"the {title()}'s partition table has no {name}, so nothing"
                " was written"
            )
        number, first, last = part[name]
        if (
            image != "expdb.zero"
            and (work / image).stat().st_size > (last - first + 1) * 512
        ):
            raise FatalError(
                message=f"{image} does not fit {name} (p{number}), so nothing was"
                " written"
            )


def laid_out(*, header: bytes, offset: int, size: int) -> bool:
    layout = header[LAYOUT_OFFSET : LAYOUT_OFFSET + 0x14]
    start = int.from_bytes(layout[0xC:0x10], byteorder="little")
    end = region_end(header=header)
    return (
        len(header) == HEADER_BYTES
        and header.startswith(HEADER_MAGIC)
        and layout.startswith(LAYOUT_MAGIC)
        and start == offset
        and offset + size <= end <= offset + COPY_BYTES
    )


def preloader_parts(*, update: pathlib.Path) -> tuple[bytes, dict[str, bytes]]:
    try:
        with zipfile.ZipFile(file=update) as archive:
            preloader, headers = archived_parts(archive=archive)
    except KeyError as error:
        missing = str(error.args[0]).split(sep="'")[1]
        raise FatalError(
            message=f"{update.name} has no {missing}, so nothing was written"
        ) from None
    if not preloader or not all(
        laid_out(header=headers[name], offset=copy, size=len(preloader))
        for _, name, _, copy in PAIRS
    ):
        raise FatalError(
            message=f"{update.name}'s preloader is not laid out as two boot0"
            " copies, so nothing was written"
        )
    return preloader.ljust(-(-len(preloader) // 512) * 512, b"\xff"), headers


def region_end(*, header: bytes) -> int:
    return int.from_bytes(
        header[LAYOUT_OFFSET + 0x10 : LAYOUT_OFFSET + 0x14], byteorder="little"
    )


def restore(
    *,
    headers: dict[str, bytes],
    part: dict[str, tuple[int, int, int]],
    preloader: bytes,
    work: pathlib.Path,
) -> None:
    unmount()
    wipe_userdata()
    screen.weigh(
        seconds=SYSTEM_SECONDS
        + WRITE_SECONDS * len(WRITES)
        + BOOT0_SECONDS * len(PAIRS),
        steps=1 + len(WRITES) + len(PAIRS),
    )
    written(headers=headers, part=part, preloader=preloader, work=work)
    if ends_in_fastboot():
        reboot_into_fastboot()
        return
    PROGRESS.begin(estimate=5, label=f"restarting into stock {ARGUMENTS.build}")
    with contextlib.suppress(subprocess.TimeoutExpired):
        run(arguments=["adb", "shell", "-n", "reboot"], timeout=60)


def stage_restore() -> None:
    with work_folder() as work:
        stage_restore_in(work=work)


def stage_restore_in(*, work: pathlib.Path) -> None:
    build = ARGUMENTS.build
    device = ARGUMENTS.target.device
    update = updates.download(build=build, builds=BUILDS[device])
    made = made_for(update=update)
    if made != device.name:
        raise FatalError(
            message=f"OTA {build} is for {made!r}, not {device.name}, so nothing"
            " was written"
        )
    extract(update=update, wanted=("lk", "tee", "boot"), work=work)
    preloader, headers = preloader_parts(update=update)
    check_twrp(device=device)
    check_boot0(preloader=preloader)
    part = partitions()
    check_fit(part=part, work=work)
    confirm(build=build, table=False)
    try:
        restore(headers=headers, part=part, preloader=preloader, work=work)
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


def written(
    *,
    headers: dict[str, bytes],
    part: dict[str, tuple[int, int, int]],
    preloader: bytes,
    work: pathlib.Path,
) -> None:
    PROGRESS.begin(
        estimate=SYSTEM_SECONDS, label=f"writing stock {ARGUMENTS.build}'s /system"
    )
    slices, want, blocks = system_image(
        package=BUILDS[ARGUMENTS.target.device][ARGUMENTS.build]
    )
    write_system(
        blocks=blocks, slices=slices, system=f"{DISK}p{part['system'][0]}", want=want
    )
    expdb = work / "expdb.zero"
    number, first, last = part["expdb"]
    expdb.write_bytes(data=bytes((last - first + 1) * 512))
    for name, image, label in WRITES:
        number, first, _ = part[name]
        write(
            estimate=WRITE_SECONDS,
            label=label,
            number=number,
            path=work / image,
            sector=first,
        )
    for which, header, header_offset, copy_offset in PAIRS:
        label = f"write the stock preloader's {which} copy"
        PROGRESS.begin(estimate=BOOT0_SECONDS, label=label)
        boot0_written(data=preloader, label=label, offset=copy_offset)
        boot0_written(
            data=headers[header],
            label=f"write the stock preloader's {which} header",
            offset=header_offset,
        )
        PROGRESS.end()
