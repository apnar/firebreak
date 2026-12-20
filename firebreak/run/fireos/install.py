from __future__ import annotations

import hashlib
import shlex
import time

from firebreak import updates
from firebreak.cache import (
    Download,
    digest,
    fetch,
)
from firebreak.devices import BUILDS, BY_NAME, KAMAKIRI_UNLOCKS, biscuit
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    adb_shell,
    in_fastboot,
    md5_mismatch,
    push_checked,
    run,
)
from firebreak.reach.twrp import (
    ask_fastboot,
    partition_table,
    wait_for_twrp,
)
from firebreak.run.fireos.common import Shell, active_slot, other_slot
from firebreak.run.fireos.migrate import (
    MIGRATE_BUILD,
    check_fireos5,
    install_steps,
    move_setup,
    setup_state,
    sign_setup,
    write_bridge,
    write_bridge_to,
)
from firebreak.run.fireos.root import root_slot
from firebreak.run.fireos.system import installed_build, outdated
from firebreak.run.fireos.wipe import erased, wipe_userdata
from firebreak.run.probe import read_recovery
from firebreak.run.unlock import amonet_chain, kaeru_chain, restart_refusals
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    confirm,
    title,
)

BOOT_ROOT = Download(
    browser=True,
    mirror=True,
    name="boot-root.zip",
    sha256="de49cc88b27a8e77cf97cf0156bee50e4ddc0e116c41aaede06b494e38397be0",
    size=473633,
    url="https://xdaforums.com/attachments/boot-root-zip.6388001/",
)


FASTBOOT_WAIT = 120


TWRP = biscuit.BBOE_RECOVERY


def confirm_upgrade(*, build: str, moved: bool = False) -> None:
    if (
        moved
        or SESSION.migration_confirmed
        or SESSION.stock_seen
        or SESSION.upgrade_confirmed
        or not outdated(build=build)
    ):
        return
    confirm(
        force=SESSION.no_wait,
        question=f"Install Fire OS 6 {ARGUMENTS.target.installs.build}?",
        what=f"This {title()} holds Fire OS 6 {build}. firebreak installs"
        f" Fire OS 6 {ARGUMENTS.target.installs.build} over it in both slots."
        " That keeps its setup and the rest of /data, but replaces /system, so"
        " anything added there has to be installed again",
    )
    SESSION.upgrade_confirmed = True


def install_and_root() -> None:
    zip_path = fetch(download=BOOT_ROOT)
    if "boot_a_x" in partition_table():
        raise FatalError(
            message="this TWRP runs on a boot moved partition table. " + again()
        )
    reset = ARGUMENTS.factory_reset
    active = "" if reset else active_slot()
    build = "" if reset else installed_build(slot=active)
    bridged = "." in build
    if bridged:
        check_fireos5(version=build)
    if ARGUMENTS.factory_reset:
        build = ""
    elif bridged:
        write_bridge()
        build = MIGRATE_BUILD
    said = (
        setup_state()
        if build == MIGRATE_BUILD
        and not ARGUMENTS.factory_reset
        and ARGUMENTS.target.device == biscuit.BISCUIT
        else []
    )
    moving = "moving" in said
    moved = moving and ("pending" in said or "verified" not in said)
    if moved:
        if "pending" in said and not bridged:
            write_bridge_to(slots=(other_slot(slot=active),))
        move_setup(moved="pending" not in said, zip_path=zip_path)
    wiped = not build
    upgraded = not wiped and outdated(build=build)
    confirm_upgrade(build=build, moved=moved)
    if not reset or not PROGRESS.steps:
        PROGRESS.steps = (
            PROGRESS.step
            + moving
            + (install_steps() - upgraded if wiped or upgraded else 2)
        )
    if moving:
        sign_setup()
    if wiped or upgraded:
        install_fireos6(wipe=wiped)
        build = ARGUMENTS.target.installs.build
    root_slot(build=build, wiped=wiped, zip_path=zip_path)


def install_fireos6(*, wipe: bool) -> None:
    build = ARGUMENTS.target.installs.build
    update_file = updates.download(build=build, builds=BUILDS[ARGUMENTS.target.device])
    if wipe:
        wipe_userdata()
    update = "/sdcard/update.zip"
    device = ARGUMENTS.target.device
    command = device.fastboot_command
    for index, slot in enumerate(iterable=("first", "second")):
        if index and device.keeps_recovery_command:
            twrp_by_recovery(command=device.recovery_command)
        elif index and command:
            twrp_by_fastboot(command=command)
        PROGRESS.begin(
            estimate=135,
            label=f"installing Fire OS 6 {build}, {slot} slot",
        )
        if index and not command:
            run(arguments=["adb", "reboot", "recovery"], check=True, timeout=60)
            wait_for_twrp()
        if not index or md5_mismatch(
            command=f"md5sum {update}", want=digest(kind="md5", path=update_file)
        ):
            push_checked(local=update_file, remote=update)
        before = active_slot()
        adb_shell(command="twrp install " + update, timeout=600)
        after = active_slot()
        if index:
            erased(path=update, wiped=True)
        if {before, after} != {"a", "b"}:
            raise FatalError(
                message=f"installing Fire OS 6 {build} left the"
                f" active slot {after!r}, where it was {before!r}. " + again()
            )


def stage_install_fireos6() -> None:
    amonet_chain()
    install_and_root()


def stage_install_kamakiri() -> None:
    kaeru_chain(unlock=KAMAKIRI_UNLOCKS[ARGUMENTS.target.device])
    install_and_root()


def stage_replace_twrp() -> None:
    twrp = fetch(download=TWRP)
    PROGRESS.begin(
        estimate=40,
        label=f"waiting for TWRP {biscuit.BBOE_TWRP_VERSION}",
    )
    remote = DOT_TEMPORARY_DIRECTORY / TWRP.name
    push_checked(local=twrp, remote=remote)
    recovery = f"{BY_NAME}/recovery"
    adb_shell(
        command=Shell.WRITE.value.format(source=remote, target=recovery),
        timeout=120,
    )
    sectors = twrp.stat().st_size // 512
    read_back = (
        f"[ -b {recovery} ] && dd if={recovery} bs=512 count={sectors} 2>/dev/null"
        " | md5sum"
    )
    if md5_mismatch(command=read_back, timeout=120, want=digest(kind="md5", path=twrp)):
        raise FatalError(
            message=f"TWRP {biscuit.BBOE_TWRP_VERSION} did not verify in"
            f" recovery. Leave the {title()} running. " + again()
        )
    run(arguments=["adb", "reboot", "recovery"], check=True, timeout=60)


def stage_swap_twrp() -> None:
    image = fetch(download=TWRP)
    PROGRESS.begin(
        estimate=10, label=f"writing TWRP {biscuit.BBOE_TWRP_VERSION} to recovery"
    )
    remote = "/data/local/tmp/recovery.img"
    run(arguments=["adb", "push", image, remote], check=True, timeout=120)
    write = Shell.WRITE.value.format(source=remote, target=f"{BY_NAME}/recovery")
    adb_shell(command="su -c " + shlex.quote(s=f"{write}; rm -f {remote}"), timeout=120)
    size = image.stat().st_size
    if hashlib.md5(
        read_recovery(size=size), usedforsecurity=False
    ).hexdigest() != digest(kind="md5", path=image):
        raise FatalError(
            message=f"TWRP {biscuit.BBOE_TWRP_VERSION} did not verify in"
            f" recovery. Leave the {title()} running. " + again()
        )


def twrp_by_fastboot(*, command: bytes) -> None:
    ask_fastboot(command=command)
    run(arguments=["adb", "reboot"], check=True, timeout=60)
    deadline = time.monotonic() + FASTBOOT_WAIT
    while not in_fastboot():
        if time.monotonic() > deadline:
            raise FatalError(
                message=f"the {title()} did not reach fastboot within"
                f" {FASTBOOT_WAIT} seconds of asking for it, between the two"
                " slot installs. " + again()
            )
        time.sleep(2)
    refused = restart_refusals()
    if refused:
        raise FatalError(
            message=f"the {title()}'s fastboot took neither command that starts"
            " its TWRP between the two slot installs: "
            + "; ".join(f"{words}: {said}" for words, said in refused)
            + ". "
            + again()
        )
    wait_for_twrp()


def twrp_by_recovery(*, command: bytes) -> None:
    ask_fastboot(command=command, what="TWRP")
    run(arguments=["adb", "reboot"], check=True, timeout=60)
    wait_for_twrp()
