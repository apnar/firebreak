from __future__ import annotations

import functools
import hashlib
import itertools
import pathlib
import subprocess
import tempfile
from typing import TYPE_CHECKING

from firebreak.cache import CACHE, unpack
from firebreak.formats.android.gpt import ENTRIES_SIZE, partition_map
from firebreak.plan.plan import (
    SECTOR_SIZE,
    TABLE_SECTORS,
    Action,
    resolve,
    whole_sectors,
)
from firebreak.plugin import BOOT0, ClearBoot0Header, Repartition
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    PUSH_TRIES,
    adb_shell,
    command,
    last_line,
    push_checked,
    reconnect,
    run,
)
from firebreak.reach.twrp import CLEAR_BOOT0, DISK, check_nodes, read_sectors, reboot
from firebreak.ui import PROGRESS, SESSION, FatalError, again, title

if TYPE_CHECKING:
    from collections.abc import Callable

    from firebreak.plugin import Unlock

BOOT0_NODE = "/dev/block/mmcblk0boot0"
DD = (
    "d=dd; n=; toybox dd --help >/dev/null 2>&1 && d='toybox dd' && n=' conv=notrunc'; "
)
DD_LOG = "/tmp/firebreak-dd.log"  # ruff: ignore[hardcoded-temp-file]
FORCE_RO = "echo {lock} > /sys/block/mmcblk0boot0/force_ro; "
HASH = (
    DD + "[ -b {node} ] && $d if={node} bs=512 skip={first} count={count}"
    f" 2>{DD_LOG} | md5sum; grep -q '^{{count}}+0 records in' {DD_LOG}"
    " && echo whole"
)
MD5_DIGITS = 32
NODE = "[ -b {node} ] && echo block $(blockdev --getsize64 {node})"
REACH = (
    DD + "[ -b {node} ] && $d if={node} bs=512 skip={first} count=1"
    f" 2>{DD_LOG} >/dev/null; grep -q '^1+0 records in' {DD_LOG} && echo reaches"
)
READ = (
    DD + "[ -b {node} ] && $d if={node} bs=512 skip={first} count={count} 2>/dev/null"
)
TWRP_SKIPS = frozenset({"ForceFastboot", "Reboot", "ZeroRpmb"})
WRITE = (
    DD + "[ -b {node} ] || exit 1; {unlock}$d if={source} of={node} bs=512"
    f" seek={{first}}$n 2>{DD_LOG}; s=$?; {{relock}}rm -f {{source}}; sync;"
    " echo 3 > /proc/sys/vm/drop_caches; [ $s = 0 ]"
    f" && grep -q '^{{count}}+0 records out' {DD_LOG} && echo written"
)


def apply(*, actions: tuple[Action, ...]) -> bool:
    skipped = True
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        for index, action in enumerate(actions):
            node, offset = place(action=action)
            first, data, held = whole_sectors(
                action=action,
                offset=offset,
                read=functools.partial(read_raw, node=node),
            )
            same = (
                held == data
                if held is not None
                else read(count=len(data) // SECTOR_SIZE, first=first, node=node)
                == md5(data=data)
            )
            if same:
                continue
            skipped = False
            staged = pathlib.Path(temporary) / f"{index}.img"
            staged.write_bytes(data=data)
            write(first=first, node=node, staged=staged)
    return skipped


def carry_out(
    *,
    after: Callable[[], None],
    before_preloader: Callable[[], None] = lambda: None,
    guard: Callable[[], None],
    unlock: Unlock,
    zero: tuple[str, ...] = (),
) -> bool:
    guard()
    raw = read_sectors(count=TABLE_SECTORS, start=0)
    try:
        resolved = resolve(
            raw=raw, source=unpack(download=unlock.source), unlock=unlock
        )
    except (FileNotFoundError, KeyError, ValueError) as error:
        raise FatalError(
            message=f"{unlock.name} does not fit this {title()}: {error.args[0]}."
            " Nothing was written. " + again()
        ) from error
    live = partition_map(entries=raw[2 * SECTOR_SIZE :][:ENTRIES_SIZE])
    table = tuple(
        sorted(
            (
                action
                for action in resolved
                if action.kind == Repartition.__name__ and action.partition is None
            ),
            key=lambda action: -action.offset,
        )
    )
    writes = (
        *(
            action
            for action in resolved
            if action.kind
            not in {*TWRP_SKIPS, ClearBoot0Header.__name__, Repartition.__name__}
        ),
        *(
            Action(
                data=bytes(live[name].size),
                kind="Write",
                label=f"zero {name}",
                length=live[name].size,
                offset=live[name].first * SECTOR_SIZE,
                partition=live[name],
                target=name,
            )
            for name in zero
        ),
    )
    if table and not reaches(first=table[0].offset // SECTOR_SIZE):
        raise FatalError(
            message=f"this TWRP's dd cannot read sector"
            f" {table[0].offset // SECTOR_SIZE}, where {unlock.name}'s backup"
            " partition table goes. Nothing was written. " + again()
        )
    if table and any(
        action.partition is not None and live.get(action.target) != action.partition
        for action in writes
    ):
        execute(actions=table)
        reboot(label="restarting into TWRP to reread the table")
        return False
    wrong = check_nodes(
        want={
            f"{DISK}p{action.partition.number}": action.partition.size
            for action in writes
            if action.partition is not None
        }
    )
    if wrong:
        run(arguments=["adb", "reboot", "recovery"], check=False, timeout=60)
        raise FatalError(
            message="the kernel does not hold the table that is on the disk:"
            f" {wrong}. A write by that name could land in RAM and verify"
            f" against itself, so the {title()} is restarting into TWRP. " + again()
        )
    checked = check(actions=(*table, *writes))
    PROGRESS.begin(estimate=10, label=f"write {unlock.family} v{unlock.version}")
    SESSION.boot0_erased = True
    answer = adb_shell(command=CLEAR_BOOT0, timeout=60).split()
    if answer[-2:] != ["4096", "0"]:
        if answer[-2:-1] == ["4096"]:
            SESSION.boot0_erased = False
        raise FatalError(
            message=f"boot0's header did not read back as cleared, so {unlock.name}"
            " was not written. " + again()
        )
    apply(
        actions=tuple(
            action
            for action in checked
            if not action.unrecoverable and action.target != "recovery"
        )
    )
    PROGRESS.end()
    execute(actions=tuple(action for action in writes if action.target == "recovery"))
    before_preloader()
    execute(actions=tuple(action for action in writes if action.unrecoverable))
    SESSION.boot0_erased = False
    after()
    return True


def check(*, actions: tuple[Action, ...]) -> tuple[Action, ...]:
    refused = sorted({
        action.kind
        for action in actions
        if action.length != 0
        and (action.offset is None or (action.data is None and action.image is None))
    })
    if refused:
        raise FatalError(
            message=f"recovery cannot carry out {', '.join(refused)}. Nothing was"
            " written. " + again()
        )
    writes = tuple(action for action in actions if action.length != 0)
    for node, partition in {
        place(action=action)[0]: action.partition for action in writes
    }.items():
        said = last_line(said=adb_shell(command=NODE.format(node=node))).split()
        if said[:1] != ["block"] or (
            partition is not None and said[1:] != [str(partition.sectors * SECTOR_SIZE)]
        ):
            raise FatalError(
                message=f"{node} is not the block device the partition table"
                f" describes: {' '.join(said) or 'nothing'}. Nothing was written. "
                + again()
            )
    return writes


def execute(*, actions: tuple[Action, ...]) -> None:
    writes = check(actions=actions)
    for label, group in itertools.groupby(writes, key=lambda action: action.label):
        PROGRESS.begin(label=label)
        PROGRESS.end(skipped=apply(actions=tuple(group)))


def md5(*, data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


def place(*, action: Action) -> tuple[str, int]:
    if action.target == BOOT0:
        return BOOT0_NODE, action.offset
    if action.partition is None:
        return DISK, action.offset
    return (
        f"{DISK}p{action.partition.number}",
        action.offset - action.partition.first * SECTOR_SIZE,
    )


def reaches(*, first: int) -> bool:
    said = adb_shell(command=REACH.format(first=first, node=DISK), timeout=60)
    return last_line(said=said) == "reaches"


def read(*, count: int, first: int, node: str) -> str:
    script = HASH.format(count=count, first=first, node=node)
    for attempt in range(PUSH_TRIES):
        if attempt:
            reconnect(read=True, remote=node)
        said = [*adb_shell(command=script, timeout=600).split(sep="\n")[-2:], "", ""]
        digest = said[0].split(sep=" ")[0]
        if said[1] == "whole" and len(digest) == MD5_DIGITS:
            break
    else:
        raise FatalError(
            message=f"{node} did not answer with an md5 of {count} sectors at"
            f" {first}. Do not restart the {title()}. " + again()
        )
    return digest


def read_raw(*, count: int, first: int, node: str) -> bytes:
    try:
        block = command(
            arguments=[
                "adb",
                "exec-out",
                READ.format(count=count, first=first, node=node),
            ],
            standard_input=subprocess.DEVNULL,
            standard_output=subprocess.PIPE,
            timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise FatalError(
            message=f"{node} could not be read at sector {first}: {error}. " + again()
        ) from error
    if len(block) != count * SECTOR_SIZE:
        raise FatalError(
            message=f"read {len(block)} bytes at sector {first} of {node}. " + again()
        )
    return block


def write(*, first: int, node: str, staged: pathlib.Path) -> None:
    remote = DOT_TEMPORARY_DIRECTORY / staged.name
    push_checked(local=staged, remote=remote)
    unlock = relock = ""
    if node == BOOT0_NODE:
        unlock, relock = FORCE_RO.format(lock=0), FORCE_RO.format(lock=1)
    data = staged.read_bytes()
    count = len(data) // SECTOR_SIZE
    said = adb_shell(
        command=WRITE.format(
            count=count,
            first=first,
            node=node,
            relock=relock,
            source=remote,
            unlock=unlock,
        ),
        timeout=600,
    )
    if last_line(said=said) != "written" or read(
        count=count, first=first, node=node
    ) != md5(data=data):
        raise FatalError(
            message=f"{len(data)} bytes at sector {first} of {node} did not read"
            f" back. Do not restart the {title()}. " + again()
        )
