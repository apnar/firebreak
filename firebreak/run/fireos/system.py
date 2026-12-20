from __future__ import annotations

import hashlib
import os
import pathlib
import shutil
import tempfile
import zipfile
from typing import IO, TYPE_CHECKING

from firebreak.cache import (
    CACHE,
    Download,
    fetch,
    hold,
    slice_path,
    system_sliced,
    write_slices,
)
from firebreak.devices import BUILDS, BY_NAME
from firebreak.formats.android.ota import transfer_list
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    adb_shell,
    md5_mismatch,
    push_checked,
)
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    title,
)

if TYPE_CHECKING:
    from collections.abc import Iterator
from firebreak.run.fireos.common import Shell

BUILD_NAME = "ro.build.version.name="


BUILD_OK = "build-ok"


MOUNT_OK = "mount-ok"


ROOTED_SLOT = "rooted-slot"


def build_number(*, name: str) -> str:
    return name.rpartition("/")[2].rstrip(")")


def build_system(*, package: Download, target: pathlib.Path) -> None:
    part = CACHE / "system.part"
    shutil.rmtree(ignore_errors=True, path=part)
    part.mkdir()
    fireos = fetch(download=package)
    with zipfile.ZipFile(file=fireos) as archive:
        unread = FatalError(
            message=f"{package.name} has a transfer list this does not read"
        )
        try:
            transfers = transfer_list(
                text=archive.read(name="system.transfer.list").decode()
            )
        except FatalError as error:
            raise unread from error
        ranges = [
            (block_range.start // 4096, block_range.end // 4096)
            for command in transfers.commands
            if command.verb == "new"
            for block_range in command.ranges
        ]
        if not ranges or ranges != sorted(ranges):
            raise unread
        blocks = transfers.size // 4096
        ranges.append((blocks, blocks))
        with archive.open(name="system.new.dat") as new_data:
            want, slices = write_slices(
                chunks=system_chunks(
                    name=package.name, new_data=new_data, ranges=ranges
                ),
                directory=part,
            )
    (part / "md5").write_text(data=f"{want} {blocks} {slices}\n")
    for path in part.iterdir():
        with path.open(mode="rb+") as file:
            os.fsync(fd=file.fileno())
    part.replace(target=target)


def installed_build(*, slot: str) -> str:
    PROGRESS.begin(estimate=5, label="reading the installed Fire OS 6 build")
    said = adb_shell(
        command=f"m=/tmp/installed-system; mkdir -p $m; umount $m 2>/dev/null;"
        f" mount -o ro {BY_NAME}/system_{slot} $m && echo {MOUNT_OK};"
        " cat $m/system/build.prop $m/build.prop 2>/dev/null"
        " | grep -m 1 '^ro.build.version.name=';"
        " { [ -f $m/adb_keys ] ||"
        " grep -qs ' softwareupdates.amazon.com$' $m/system/etc/hosts $m/etc/hosts;"
        " }"
        f" && echo {ROOTED_SLOT}; umount $m; echo {BUILD_OK}",
        timeout=60,
    ).split(sep="\n")
    if said[-1:] != [BUILD_OK]:
        raise FatalError(
            message=f"the {title()} did not say which Fire OS slot {slot} holds;"
            " its Fire OS and data are as they were. " + again()
        )
    if MOUNT_OK not in said:
        raise FatalError(
            message=f"the {title()} did not mount slot {slot}'s system, so this run"
            " cannot tell what it holds; its Fire OS and data are as they were. "
            + again()
            + " A slot that never mounts needs --factory-reset, which installs Fire"
            f" OS 6 {ARGUMENTS.target.installs.build} without reading it."
        )
    if ROOTED_SLOT not in said:
        SESSION.stock_seen = True
    name = next(
        (line.partition("=")[2] for line in said if line.startswith(BUILD_NAME)), ""
    )
    if name.startswith("Fire OS 5."):
        return name.split()[2]
    if not name.startswith("Fire OS 6"):
        return ""
    build = build_number(name=name)
    if build not in BUILDS[ARGUMENTS.target.device] and not outdated(build=build):
        raise FatalError(
            message=f"slot {slot} holds {name}, a Fire OS 6 build firebreak does not"
            " know, so it does not patch it; its Fire OS and data are as they were."
            f" Run again with --factory-reset to erase it and install Fire OS 6"
            f" {ARGUMENTS.target.installs.build}."
        )
    return build


def outdated(*, build: str) -> bool:
    return build.isdigit() and int(build) < int(ARGUMENTS.target.installs.build)


def system_build(*, system: str) -> str:
    PROGRESS.begin(estimate=5, label="reading the installed Fire OS build")
    said = adb_shell(
        command="m=/tmp/installed-system; mkdir -p $m; umount $m 2>/dev/null;"
        f" mount -o ro {system} $m && echo {MOUNT_OK};"
        " grep -m 1 '^ro.build.version.number=' $m/build.prop 2>/dev/null;"
        f" umount $m; echo {BUILD_OK}",
        timeout=60,
    ).split(sep="\n")
    if said[-1:] != [BUILD_OK]:
        raise FatalError(
            message=f"the {title()} did not say which Fire OS build it holds;"
            " its Fire OS and data are as they were. " + again()
        )
    if MOUNT_OK not in said:
        raise FatalError(
            message=f"the {title()} did not mount its system, so this run cannot"
            " tell which build it holds; its Fire OS and data are as they were. "
            + again()
            + " A system that never mounts needs --factory-reset, which installs"
            f" build {ARGUMENTS.target.installs.build}'s /system without reading it."
        )
    return next(
        (
            line.partition("=")[2].strip()
            for line in said
            if line.startswith("ro.build.version.number=")
        ),
        "",
    )


def system_chunks(
    *, name: str, new_data: IO[bytes], ranges: list[tuple[int, int]]
) -> Iterator[bytes]:
    position = 0
    for start, end in ranges:
        for offset in range(position * 4096, start * 4096, 1 << 20):
            yield bytes(min(1 << 20, start * 4096 - offset))
        for offset in range(start * 4096, end * 4096, 1 << 20):
            length = min(1 << 20, end * 4096 - offset)
            chunk = new_data.read(length)
            if len(chunk) != length:
                raise FatalError(message=f"{name}'s system.new.dat is short")
            yield chunk
        position = end


def system_image(*, package: Download) -> tuple[list[pathlib.Path], str, int]:
    target = CACHE / f"system-{package.sha256[:12]}"
    with hold(lock=SESSION.system_lock):
        if not system_sliced(directory=target):
            shutil.rmtree(ignore_errors=True, path=target)
            build_system(package=package, target=target)
    want, blocks, slices = (target / "md5").read_text().split()
    return (
        [slice_path(directory=target, index=index) for index in range(int(slices))],
        want,
        int(blocks),
    )


def write_boot(*, data: bytes, target: str) -> str:
    padded = data.ljust(-(-len(data) // 4096) * 4096, b"\0")
    final = DOT_TEMPORARY_DIRECTORY / "boot.img"
    read_back = (
        f"[ -b {target} ] && dd if={target} bs=4096 count={len(padded) // 4096}"
        " 2>/dev/null | md5sum"
    )
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        image = pathlib.Path(temporary) / "boot.img"
        image.write_bytes(data=padded)
        push_checked(local=image, remote=final)
        adb_shell(
            command=Shell.WRITE.value.format(source=final, target=target),
            timeout=120,
        )
        return md5_mismatch(
            command=read_back,
            timeout=120,
            want=hashlib.md5(padded, usedforsecurity=False).hexdigest(),
        )
