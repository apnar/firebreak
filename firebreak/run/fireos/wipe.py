from __future__ import annotations

import sys

from firebreak.devices import BY_NAME
from firebreak.reach.host import (
    adb_shell,
    last_line,
)
from firebreak.reach.twrp import (
    detect_dd,
    no_truncate,
)
from firebreak.run.fireos.common import Shell
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    invocation,
    title,
    warn,
)

DISCARD_KEPT = "discard-kept"


ERASED_OK = "erased-ok"


WIPED_OK = "wiped-ok"


def discard_note(*, said: str) -> None:
    kept = next(
        (line for line in said.split(sep="\n") if line.startswith(DISCARD_KEPT)),
        "",
    )
    if kept:
        PROGRESS.note(
            message=f"The {title()}'s userdata did not read back as erased, so"
            " its old data may still be readable. Continuing. Run"
            f" {invocation(options=['report'])} afterwards and paste this"
            " message and what the report prints in #firebreak-support in the"
            " 0x7E Labs Discord, https://discord.gg/huE5XhWbsz: the report names"
            " the eMMC. TWRP and its kernel:"
            f" {kept.removeprefix(DISCARD_KEPT).strip()}."
        )


def erased(*, path: str, wiped: bool) -> None:
    shell = Shell.ZEROED if wiped else Shell.DELETED
    said = adb_shell(command=shell.value.format(ok=ERASED_OK, path=path))
    if last_line(said=said).strip() != ERASED_OK:
        warn(
            text=f"{path} may still be in userdata: its"
            f" {'zeroing and ' if wiped else ''}delete did not report back."
        )


def offer_factory_reset(*, why: str) -> None:
    build = ARGUMENTS.target.installs.build
    if sys.stdin.isatty() and sys.stdout.isatty():
        PROGRESS.end()
        warn(
            text=f"{why}. firebreak can erase it now and install Fire OS 6 {build},"
            " as --factory-reset does."
        )
        try:
            answer = input(f"Erase it and install Fire OS 6 {build}? Type yes or no: ")
        except EOFError:
            print()
            answer = ""
        if answer.strip().lower() == "yes":
            print()
            SESSION.shown = None
            ARGUMENTS.factory_reset = True
            return
    command = invocation(options=[*sys.argv[1:], "--factory-reset"])
    raise FatalError(
        message=f"{why}, so Fire OS 6 was not written. To erase it and install"
        f" Fire OS 6 {build}, run {command}"
    )


def wipe_userdata() -> None:
    PROGRESS.begin(estimate=10, label="wiping cache and data")
    if SESSION.screen is None:
        adb_shell(command="twrp wipe cache", timeout=120)
    detect_dd(asked=adb_shell)
    said = adb_shell(
        command=Shell.WIPED.value.format(
            dd=SESSION.dd,
            format="twrp format data"
            if SESSION.screen is None
            else Shell.FORMATTED.value.format(by_name=BY_NAME),
            kept=DISCARD_KEPT,
            no_truncate=no_truncate(),
            ok=WIPED_OK,
            userdata=f"{BY_NAME}/userdata",
        ),
        timeout=300,
    )
    if last_line(said=said).strip() != WIPED_OK:
        raise FatalError(
            message=f"wiping the {title()}'s userdata did not finish, so nothing"
            " was installed, and its data may already be gone. " + again()
        )
    discard_note(said=said)
