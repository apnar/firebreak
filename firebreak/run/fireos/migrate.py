from __future__ import annotations

import contextlib
import pathlib
import shlex
import sqlite3
import sys
import tempfile
import time
import zipfile
from typing import TYPE_CHECKING

from firebreak.cache import (
    CACHE,
    digest,
    fetch,
)
from firebreak.devices import BUILDS, BY_NAME, biscuit
from firebreak.plan.recovery import MD5_DIGITS
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    adb_shell,
    md5_mismatch,
    push_checked,
    run,
)
from firebreak.reach.twrp import (
    restart_into_twrp,
    wait_for_twrp,
    write_system,
)
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    confirm,
    invocation,
    this_command,
    title,
    warn,
)

if TYPE_CHECKING:
    from collections.abc import Callable
from firebreak.run.fireos.common import (
    Shell,
    active_slot,
    adb_state,
    other_slot,
    polled,
)
from firebreak.run.fireos.root import key_type, root_slot
from firebreak.run.fireos.system import system_image, write_boot
from firebreak.run.fireos.wipe import offer_factory_reset

HIDE_WAIT = 60


INSTALL_STEPS = 5


LAST_FIREOS5 = "5.5.5.4"


MAP_DB = "/data/ace/kvstorage/map.db"


MIGRATED_OK = "migrated-ok"


MIGRATE_BUILD = "4315"


MIGRATE_STEPS = 8


MIGRATE_WAIT = 600


MIGRATION_FAILED = frozenset({
    "MIGRATION_PUFFIN_FAIL",
    "NO_MIGRATION_PUFFIN_FINISH",
    "ROLLBACK",
    "ROLLBACK_FINISH",
})


PRIVATE_KEY = "device_private_key"


SETUP_WAIT = 300


SIDE_FILES = ("-journal", "-wal")


SIGNATURE = "signature_algorithm"


SIGNED_OK = "signed-ok"


STAGED_OK = "staged-ok"


STAGE_WAIT = 300


STAGING_OK = "staging-ok"


UPDATER = "com.amazon.device.software.ota"


UPTIME_OK = "uptime-ok"


VERIFIED = "persist.puffin.verify_migration"


VERIFIED_OK = "verified-ok"


def check_fireos5(*, version: str) -> None:
    if ARGUMENTS.target.device != biscuit.BISCUIT:
        offer_factory_reset(
            why=f"this {title()} has Fire OS {version} installed. firebreak moves"
            " the Wi-Fi and Alexa registration to Fire OS 6 only on the Echo Dot"
            " (2nd Generation) so far"
        )
    elif version != LAST_FIREOS5:
        offer_factory_reset(
            why=f"this {title()} has Fire OS {version} installed. Only Fire OS"
            f" {LAST_FIREOS5} can move the Wi-Fi and Alexa registration to Fire"
            " OS 6"
        )


def check_staged(*, booted: bool) -> None:
    script = Shell.STAGED.value.format(ok=STAGED_OK)
    said = adb_shell(
        command=f"su -c {shlex.quote(script)}" if booted else script, timeout=60
    ).split(sep="\n")
    if said[-1:] != [STAGED_OK]:
        raise FatalError(
            message=f"the {title()} did not say whether Fire OS {LAST_FIREOS5}"
            " prepared its move to Fire OS 6, so Fire OS 6 was not written. " + again()
        )
    if "queue-clear" not in said:
        raise FatalError(
            message=f"the update Amazon queued for this {title()} could not be"
            " removed, and the restart would install it, so Fire OS 6 was not"
            " written. " + again()
        )
    reports = {
        name: value
        for name, _, value in (line.partition("=") for line in said)
        if name.endswith("Success")
    }
    failed = sorted(name for name, value in reports.items() if value != "1")
    if "staged" in said and "MapMigrationSuccess" in reports and not failed:
        return
    why = (
        f"{', '.join(failed)} did not succeed"
        if failed
        else "that copy is missing or incomplete"
    )
    retry = (
        " Restart it, wait for its ring to settle, then run again; or run"
        if booted
        else " Run"
    )
    raise FatalError(
        message=f"Fire OS {LAST_FIREOS5} copies this {title()}'s setup for Fire OS"
        f" 6 each time it starts, and here {why}, so Fire OS 6 was not"
        f" written.{retry}"
        " again with --factory-reset to erase it and install Fire OS 6"
        f" {ARGUMENTS.target.installs.build}."
    )


def confirm_migration() -> None:
    if SESSION.migration_confirmed:
        return
    confirm(
        force=SESSION.no_wait,
        question=f"Move the setup to Fire OS 6 {ARGUMENTS.target.installs.build}?",
        what=f"This {title()} runs Fire OS {LAST_FIREOS5}. To keep its setup,"
        f" firebreak installs Amazon's bridge build, Fire OS 6 {MIGRATE_BUILD},"
        " starts it once so it moves the setup over and reaches Alexa on its"
        " Wi-Fi, then installs Fire OS 6"
        f" {ARGUMENTS.target.installs.build}. That takes about 3 minutes more"
        f" than --factory-reset, which erases the {title()}",
    )
    SESSION.migration_confirmed = True


def finish_setup(*, since: float) -> None:
    PROGRESS.begin(estimate=60, label=f"waiting for {MIGRATE_BUILD} to reach Alexa")
    deadline = time.monotonic() + SETUP_WAIT
    try:
        while True:
            left_recovery(doing="finish its setup", since=since)
            said = polled(command=f"start otad; getprop {VERIFIED}; echo {VERIFIED_OK}")
            if said[-2:] == ["true", VERIFIED_OK]:
                return
            if time.monotonic() > deadline:
                raise FatalError(
                    message=f"Fire OS 6 {MIGRATE_BUILD} did not finish its setup"
                    f" within {SETUP_WAIT // 60} minutes of its restart. It finishes"
                    f" only once it reaches Alexa, so check the {title()}'s Wi-Fi."
                    f" Fire OS 6 {ARGUMENTS.target.installs.build} was not installed. "
                    + again()
                )
            time.sleep(5)
    finally:
        polled(command="stop otad")


def from_fireos5_twrp(*, install: Callable[[], object]) -> object:
    if not (ARGUMENTS.factory_reset or SESSION.migration_confirmed):
        raise FatalError(
            message=f"this {title()} is in the TWRP of its Fire OS 5 chain. Its"
            " setup moves to Fire OS 6 only after a check made from Fire OS 5"
            " itself, because the next write leaves Fire OS 5 unable to start,"
            f" so nothing was written. Start it with {invocation(options=['reboot'])},"
            f" wait for it to finish starting, then run {this_command()} again. If"
            " Fire OS 5 refuses this computer's adb key, or to erase it instead,"
            f" run {invocation(options=[*sys.argv[1:], '--factory-reset'])}, which"
            " installs Fire OS 6"
            f" {ARGUMENTS.target.installs.build}."
        )
    return install()


def install_steps() -> int:
    return INSTALL_STEPS + bool(ARGUMENTS.target.device.fastboot_command)


def leave_fireos5(*, reboot: Callable[[], object]) -> None:
    if not ARGUMENTS.factory_reset:
        name = adb_shell(command="getprop ro.build.version.name")
        check_fireos5(
            version=name.split()[2] if name.startswith("Fire OS 5.") else name
        )
    if not ARGUMENTS.factory_reset:
        confirm_migration()
        set_updater_hidden(hidden=True)
        wait_staged()
        check_staged(booted=True)
    reboot()


def left_recovery(*, doing: str, since: float) -> None:
    if adb_state() != "recovery":
        return
    elapsed = time.monotonic() - since
    said = polled(command=f"cat /proc/uptime; echo {UPTIME_OK}")
    up = said[-2].partition(" ")[0] if said[-2:-1] and said[-1] == UPTIME_OK else ""
    if up.replace(".", "", 1).isdigit() and float(up) < elapsed:
        raise FatalError(
            message=f"the {title()} restarted into TWRP while Fire OS 6"
            f" {MIGRATE_BUILD} was meant to {doing}, so the run stopped there. Its"
            f" data is as Fire OS 6 {MIGRATE_BUILD} left it. " + again()
        )


def move_setup(*, moved: bool, zip_path: pathlib.Path) -> None:
    PROGRESS.steps = PROGRESS.step + MIGRATE_STEPS - 2 - moved + install_steps() - 1
    since = time.monotonic()
    root_slot(build=MIGRATE_BUILD, wiped=False, zip_path=zip_path)
    if not moved:
        wait_migrated(since=since)
    finish_setup(since=since)
    restart_into_twrp(device=ARGUMENTS.target.device)
    wait_for_twrp()


def set_updater_hidden(*, hidden: bool) -> None:
    rooted = "uid=0" in adb_shell(command="id", timeout=30)

    def as_root(command: str) -> str:
        return command if rooted else "su -c " + shlex.quote(s=command)

    def placed() -> bool:
        output = adb_shell(command=as_root(f"dumpsys package {UPDATER}"), timeout=60)
        return any(
            line.strip().startswith("User 0:")
            and f"hidden={str(hidden).lower()}" in line
            for line in output.split(sep="\n")
        )

    if placed():
        return
    state = "hidden" if hidden else "shown"
    delay = 1
    deadline = time.monotonic() + HIDE_WAIT
    while True:
        adb_shell(
            command=as_root(f"pm {'hide' if hidden else 'unhide'} {UPDATER}"),
            timeout=60,
        )
        if placed():
            return
        left = deadline - time.monotonic()
        if left <= 0:
            raise FatalError(
                message=f"{UPDATER} is not {state}; "
                + (
                    "an update would replace the boot image and remove root"
                    if hidden
                    else f"the {title()}'s setup cannot finish without it"
                )
            )
        if delay == 1:
            warn(
                text=f"{UPDATER} is not {state} yet. The {title()} may still be"
                " starting, so this tries again for up to a minute."
            )
        time.sleep(min(delay, left))
        delay *= 2


def setup_state() -> list[str]:
    said = adb_shell(
        command="grep -q ' /data ' /proc/mounts || mount /data;"
        " grep -q ' /data ' /proc/mounts && echo mounted; c=/data/csm2puffin;"
        " [ -f $c/original/rollback_required.txt ] && echo pending;"
        " [ -f $c/original/rollback_required.txt ] || [ -f $c/migration_success.txt ]"
        f' && echo moving; [ "$(cat /data/property/{VERIFIED} 2>/dev/null)" = true ]'
        f" && echo verified; echo {STAGED_OK}",
        timeout=60,
    ).split(sep="\n")
    if said[-1:] != [STAGED_OK]:
        raise FatalError(
            message=f"the {title()} did not say whether Fire OS 6 {MIGRATE_BUILD}"
            " still has a setup to move, so its data was not touched. " + again()
        )
    if "mounted" not in said:
        raise FatalError(
            message=f"TWRP could not mount the {title()}'s data, so it cannot tell"
            f" whether Fire OS 6 {MIGRATE_BUILD} has a setup to move. "
            + again()
            + " Data that never mounts needs --factory-reset, which erases it and"
            f" installs Fire OS 6 {ARGUMENTS.target.installs.build}."
        )
    return said


def sign_setup() -> None:
    PROGRESS.begin(estimate=10, label="adding the moved setup's signing algorithm")
    sides = [f"{MAP_DB}{suffix}" for suffix in SIDE_FILES]
    said = adb_shell(
        command="grep -q ' /data ' /proc/mounts || mount /data;"
        f" grep -q ' /data ' /proc/mounts && md5sum {MAP_DB};"
        f" for f in {' '.join(sides)}; do [ -s $f ] && md5sum $f; done;"
        f" echo {SIGNED_OK}",
        timeout=60,
    ).split(sep="\n")
    held = {
        name.strip(): value
        for value, _, name in (line.partition(" ") for line in said)
        if name.strip() in {MAP_DB, *sides}
    }
    unread = FatalError(
        message=f"{MAP_DB}, the {title()}'s moved setup, could not be read in TWRP,"
        f" so Fire OS 6 {ARGUMENTS.target.installs.build} was not installed. " + again()
    )
    if (
        said[-1:] != [SIGNED_OK]
        or MAP_DB not in held
        or any(len(value) != MD5_DIGITS for value in held.values())
    ):
        raise unread
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        local = pathlib.Path(temporary) / "map.db"
        for remote, value in held.items():
            copy = local.with_name(pathlib.PurePosixPath(remote).name)
            pulled = run(arguments=["adb", "pull", remote, copy], timeout=60)
            if pulled.returncode or not copy.is_file():
                raise unread
            if digest(kind="md5", path=copy) != value:
                raise unread
        if not signature_added(path=local):
            return
        staged = DOT_TEMPORARY_DIRECTORY / "map.db"
        push_checked(local=local, remote=staged)
        wrong = md5_mismatch(
            command=f"cat {staged} > {MAP_DB} && rm -f {staged} {' '.join(sides)}"
            f" {MAP_DB}-shm;"
            f" md5sum {MAP_DB}",
            timeout=60,
            want=digest(kind="md5", path=local),
        )
    if wrong:
        raise FatalError(
            message=f"{MAP_DB} did not verify on the {title()}{wrong}. " + again()
        )


def signature_added(*, path: pathlib.Path) -> bool:
    unknown = FatalError(
        message=f"the {title()}'s moved setup holds no device key Fire OS 6 can sign"
        f" with, so Fire OS 6 {ARGUMENTS.target.installs.build} was not installed."
        f" Fire OS 6 {MIGRATE_BUILD} still runs with the setup. Run again with"
        " --factory-reset to erase it and install Fire OS 6"
        f" {ARGUMENTS.target.installs.build}."
    )
    try:
        with contextlib.closing(sqlite3.connect(str(path))) as database, database:
            rows = dict(
                database.execute(
                    "SELECT key, value FROM deviceData WHERE key IN (?, ?)",
                    (PRIVATE_KEY, SIGNATURE),
                )
            )
            kind = "" if SIGNATURE in rows else key_type(value=rows.get(PRIVATE_KEY))
            if kind:
                database.execute(
                    "INSERT INTO deviceData (key, value) VALUES (?, ?)",
                    (SIGNATURE, f"SHA256With{kind}:1.0".encode()),
                )
    except sqlite3.Error as error:
        raise unknown from error
    if not kind and SIGNATURE not in rows:
        raise unknown
    return bool(kind)


def wait_migrated(*, since: float) -> None:
    PROGRESS.begin(
        estimate=90,
        label=f"waiting for {MIGRATE_BUILD}'s migration",
    )
    deadline = time.monotonic() + MIGRATE_WAIT
    while True:
        left_recovery(doing="move the setup", since=since)
        said = polled(command=Shell.MIGRATED.value.format(ok=MIGRATED_OK))
        state = next(
            (
                line.partition(" init=")[2]
                for line in said
                if line.startswith("boot=1 init=")
            ),
            "",
        )
        if said[-1:] == [MIGRATED_OK] and state:
            if state == "MIGRATION_PUFFIN_FINISH" and "map-ok" in said:
                return
            if state in MIGRATION_FAILED or state == "MIGRATION_PUFFIN_FINISH":
                raise FatalError(
                    message=f"Fire OS 6 {MIGRATE_BUILD} did not move this"
                    f" {title()}'s setup: Amazon's migration ended {state}"
                    f"{'' if state in MIGRATION_FAILED else ' with no registration'}."
                    " Its data is still there. Run again with --factory-reset to"
                    " erase it and install Fire OS 6"
                    f" {ARGUMENTS.target.installs.build}."
                )
        if time.monotonic() > deadline:
            raise FatalError(
                message=f"Fire OS 6 {MIGRATE_BUILD} did not finish moving this"
                f" {title()}'s setup within {MIGRATE_WAIT // 60} minutes of its"
                f" restart. Leave the {title()} powered. " + again()
            )
        time.sleep(5)


def wait_staged() -> None:
    deadline = time.monotonic() + STAGE_WAIT
    noted = False
    while True:
        said = polled(command=Shell.STAGING.value.format(ok=STAGING_OK))
        if said[-2:] == ["init=MIGRATION_CSM_FINISH service=stopped", STAGING_OK]:
            return
        if time.monotonic() > deadline:
            raise FatalError(
                message=f"Fire OS {LAST_FIREOS5} did not finish copying this"
                f" {title()}'s setup for Fire OS 6 within {STAGE_WAIT // 60}"
                " minutes, so Fire OS 6 was not written. Restart it, wait for its"
                " ring to settle, then run again."
            )
        if not noted:
            PROGRESS.note(
                message=f"waiting for Fire OS {LAST_FIREOS5} to finish copying this"
                f" {title()}'s setup for Fire OS 6."
            )
            noted = True
        time.sleep(5)


def write_bridge() -> None:
    confirm_migration()
    check_staged(booted=False)
    PROGRESS.steps = PROGRESS.step + MIGRATE_STEPS + install_steps() - 1
    active = active_slot()
    write_bridge_to(slots=(active, other_slot(slot=active)))


def write_bridge_to(*, slots: tuple[str, ...]) -> None:
    package = BUILDS[ARGUMENTS.target.device][MIGRATE_BUILD]
    named = " and ".join(slots)
    PROGRESS.begin(
        estimate=10 * len(slots),
        label=f"writing {MIGRATE_BUILD}'s boot to slot {named}",
    )
    with zipfile.ZipFile(file=fetch(download=package)) as archive:
        data = archive.read(name="boot.img")
    for slot in slots:
        wrong = write_boot(data=data, target=f"{BY_NAME}/boot_{slot}")
        if wrong:
            raise FatalError(
                message=f"Fire OS 6 {MIGRATE_BUILD}'s boot image did not verify in"
                f" the {title()}'s slot {slot}{wrong}. " + again()
            )
    PROGRESS.begin(
        estimate=120 * len(slots),
        label=f"writing {MIGRATE_BUILD}'s /system to slot {named}",
    )
    slices, want, blocks = system_image(package=package)
    for slot in slots:
        write_system(
            blocks=blocks, slices=slices, system=f"{BY_NAME}/system_{slot}", want=want
        )
