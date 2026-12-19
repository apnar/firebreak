from __future__ import annotations

import os
import pathlib
import platform
import shutil
import subprocess
import sys
import time
from typing import TYPE_CHECKING

from firebreak import __version__
from firebreak.cache import CACHE
from firebreak.commands.bootrom_write_test import bootrom_write_test
from firebreak.commands.write_test import (
    EMMC_TARGET,
    MEBIBYTE,
    TIMED_OUT,
    USB_TEST,
    emmc_leg,
    usb_leg,
)
from firebreak.devices import BISCUIT, BY_NAME, TARGETS
from firebreak.plugin import FireOs5Magisk, OneSlot
from firebreak.reach.host import (
    adb_shell,
    adb_state,
    getvar,
    in_fastboot,
    run,
)
from firebreak.reach.twrp import DISK, TABLE_OK, detect_dd
from firebreak.run.identify import identify, identity_lines
from firebreak.run.probe import probed, state
from firebreak.run.report import (
    LISTING_OK,
    PARTITIONS_OK,
    dot_details,
    labeled,
    left_in_recovery,
    masked,
    mmc_said,
    node_held,
    node_names,
    node_sizes,
    partition_rows,
    system_a_rows,
    system_record,
    whole,
)
from firebreak.run.unlock import amonet_payload, one_line, restart_refusals
from firebreak.states import State
from firebreak.targets import FIREOS5
from firebreak.ui import (
    ON_CLIPBOARD,
    PROGRESS,
    SESSION,
    SUPPORT,
    WAIT,
    FatalError,
    amonet_has_no_fastboot,
    explained,
    filled,
    invocation,
    program,
    show,
    status,
    this_command,
    title,
    warn,
)

if TYPE_CHECKING:
    from collections.abc import Callable


def about_host() -> None:
    line("firebreak", " ".join(pathlib.Path(word).name for word in program()[1:]))
    line("firebreak version", __version__)
    line("host", f"{sys.platform} ({os.name}), {platform.platform()}")
    line("python", sys.version.split()[0])
    line("adb", tool_version(arguments=["adb", "version"]))
    line("fastboot", tool_version(arguments=["fastboot", "--version"]))


def clipboard_tool() -> list[str] | None:
    if os.environ.get("SSH_CONNECTION"):
        return None
    if sys.platform == "darwin":
        tools = [["pbcopy"]]
    elif sys.platform == "win32":
        tools = [["clip"]]
    else:
        tools = [
            *([["wl-copy"]] if os.environ.get("WAYLAND_DISPLAY") else []),
            *(
                [
                    ["xclip", "-selection", "clipboard"],
                    ["xsel", "--clipboard", "--input"],
                ]
                if os.environ.get("DISPLAY")
                else []
            ),
        ]
    return next((tool for tool in tools if shutil.which(cmd=tool[0])), None)


def copied(*, text: str) -> bool:
    tool = clipboard_tool()
    if tool is None:
        return False
    encoding = "utf-16-le" if sys.platform == "win32" else "utf-8"
    try:
        result = subprocess.run(
            args=tool,
            check=False,
            input=text.encode(encoding=encoding),
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def end_status(*, waiting: str) -> None:
    if waiting:
        print()


def finish(*, asked: Callable[..., str]) -> None:
    show(text="\nwhat the kernel says about the eMMC")
    for text in mmc_said(asked=asked):
        show(text=text)
    show(text="\n" + left_in_recovery())


def into_recovery(*, line: Callable[[str, object], None]) -> bool:  # ruff: ignore[complex-structure, too-many-return-statements, too-many-branches]
    asked = False
    waiting = ""
    deadline = time.monotonic() + WAIT
    while time.monotonic() < deadline:
        if in_fastboot():
            unlocked = getvar(name="unlock_status")
            for name, value in (
                ("product", getvar(name="product")),
                ("unlock_status", unlocked),
                ("lk_build_desc", getvar(name="lk_build_desc")),
                *(
                    (name, getvar(name=name))
                    for name in (
                        "antirback_pl_version",
                        "antirback_tee_version",
                        "antirback_lk_version",
                    )
                ),
            ):
                line("fastboot " + name, value or "<nothing>")
            if not unlocked:
                warn(
                    text=f"This {title()}'s fastboot did not say whether it is"
                    " unlocked, so this stops rather than guess. Check the cable,"
                    f" and that no other program holds the {title()}, then run"
                    f" {this_command()} again."
                )
                return False
            if unlocked.lower() != "true":
                warn(
                    text=f"This {title()}'s bootloader is locked, so it holds no"
                    " recovery to collect from and nothing here can give it one."
                    f" Unlock it first: run {invocation(options=['unlock'])}, and"
                    " follow what it asks."
                )
                return False
            if not restart_in_recovery(line=line):
                return False
        else:
            connected = adb_state()
            if connected == "recovery":
                if not adb_shell(command="getprop ro.twrp.version", timeout=30)[
                    :1
                ].isdigit():
                    end_status(waiting=waiting)
                    warn(
                        text=f"This {title()} is in a recovery that is not TWRP, so it"
                        " holds nothing to collect from. It is left as it is."
                    )
                    return False
                if "mtp" in adb_shell(command="getprop sys.usb.config", timeout=30):
                    PROGRESS.end()
                    return True
                if waiting != "twrp":
                    waiting = "twrp"
                    status(text="Waiting for TWRP to finish starting.")
                time.sleep(2)
                continue
            if connected == "device":
                if "uid=0" not in adb_shell(command="id; su -c id", timeout=30):
                    end_status(waiting=waiting)
                    warn(
                        text=f"This {title()} runs Fire OS without root, so its"
                        " recovery is Amazon's, which holds nothing to collect from."
                        " Root it"
                        f" first: run {invocation(options=['unlock'])}, and follow"
                        " what it asks."
                    )
                    return False
                PROGRESS.begin(estimate=40, label="restarting into recovery")
                restarting = run(arguments=["adb", "reboot", "recovery"], timeout=60)
                if restarting.returncode != 0:
                    line(
                        "adb reboot recovery",
                        one_line(said=restarting.stdout)
                        or f"exit {restarting.returncode}",
                    )
            else:
                if not asked:
                    asked = True
                    show(
                        text="\n"
                        + filled(
                            text=f"The rest of this report comes from the {title()}'s"
                            f" recovery. Start the {title()} in fastboot mode and this"
                            " continues by itself.\n\n"
                            + BISCUIT.fastboot_mode
                            + "\n\n"
                            + amonet_has_no_fastboot()
                            + " One that shows nothing on USB is in its bootrom, and"
                            " only a root run brings it back.\n\nCtrl-C stops this."
                        )
                    )
                if waiting != "fastboot":
                    waiting = "fastboot"
                    status(text=f"Waiting for the {title()} in fastboot mode.")
                time.sleep(2)
                continue
        try:
            run(arguments=["adb", "wait-for-recovery"], timeout=180)
        except subprocess.TimeoutExpired:
            PROGRESS.halt()
            warn(
                text=f"The {title()} did not come back in a recovery that answers adb"
                " within 3 minutes. It is most likely in Amazon's recovery, which a"
                f" root run replaces: run {invocation(options=['unlock'])}."
            )
            return False
        time.sleep(5)
    PROGRESS.halt()
    return False


def line(label: str, value: object) -> None:
    show(text=labeled(label=label, value=value))


def reachable() -> State | None:
    try:
        return state()
    except FatalError:
        return None


def report() -> None:
    PROGRESS.steps = None
    show(text=SUPPORT + "\n")
    SESSION.record = []
    try:
        reported()
    except FatalError as error:
        SESSION.record.append(explained(error=error))
        raise
    finally:
        record, SESSION.record = SESSION.record, None
        if record and copied(text="\n".join(record) + "\n"):
            show(text="\n" + ON_CLIPBOARD)


def reported() -> None:
    def asked(*, command: str, timeout: float = 60) -> str:
        try:
            said = adb_shell(command=command, timeout=timeout)
        except subprocess.TimeoutExpired:
            return TIMED_OUT
        return masked(text=said) or "<nothing>"

    about_host()
    line("state", probed())
    show(text="\n".join(identity_lines()))
    if not into_recovery(line=line):
        show(text="The report stops with what is above.")
        return
    if SESSION.device is None:
        identity = identify()
        SESSION.device = identity.device
        if identity.device is not None:
            line(
                "device in recovery", f"{identity.device.title}, by its {identity.how}"
            )
    line("state in recovery", probed())
    for text in dot_details(asked=asked):
        show(text=text)
    said, needs = system_image()
    line("system image", said)
    partitions = whole(
        marker=PARTITIONS_OK,
        said=asked(command=f"cat /proc/partitions; echo {PARTITIONS_OK}"),
    )
    listing = whole(
        marker=LISTING_OK, said=asked(command=f"ls -l {BY_NAME}/; echo {LISTING_OK}")
    )
    names = None if listing is None else node_names(listing=listing)
    for label, value in system_a_rows(names=names, needs=needs, partitions=partitions):
        line(label, value)
    show(text="\npartition table, with each name's node and any other name for it")
    printed = asked(command=f"sgdisk --print {DISK}; echo {TABLE_OK}", timeout=120)
    for row in partition_rows(names=names, printed=printed):
        show(text=row)
    finish(asked=asked)


def restart_in_recovery(*, line: Callable[[str, object], None]) -> bool:
    PROGRESS.begin(estimate=40, label="restarting into recovery")
    refused = restart_refusals()
    if not refused:
        return True
    if PROGRESS.halt():
        show(text="")
    for label, said in refused:
        line(label, said)
    warn(
        text=f"This {title()}'s fastboot refused to restart it in its recovery, so"
        " this cannot reach the recovery from here."
        f"\n\nAn {title()} unlocked with amonet answers the + button instead:"
        " unplug it, hold + while you plug it back in, which starts its TWRP, then"
        f" run {this_command()} again."
    )
    return False


def system_image() -> tuple[str, int]:
    device = SESSION.device
    if device is None:
        return "not read: this run cannot tell which Echo this is", 0
    target = (TARGETS.get(device) or {}).get(FIREOS5)
    installs = target.installs if target else None
    if not isinstance(installs, FireOs5Magisk | OneSlot):
        return f"no Fire OS 5 build for the {device.title}, so none is read", 0
    held = CACHE / f"system-{installs.package.sha256[:12]}" / "md5"
    want, needs = system_record(text=held.read_text() if held.is_file() else "")
    if not needs:
        return "not built yet, so its size is unknown", 0
    return f"{needs} bytes, md5 {want}", needs


def tool_version(*, arguments: list[str]) -> str:
    said = run(arguments=arguments, timeout=30).stdout.split(sep="\n")
    return ", ".join(part.strip() for part in said[:2] if part.strip())


def write_test() -> None:
    def asked(*, command: str, timeout: float = 60) -> str:
        try:
            return masked(text=adb_shell(command=command, timeout=timeout))
        except subprocess.TimeoutExpired:
            return TIMED_OUT

    PROGRESS.steps = None
    show(text=SUPPORT + "\n")
    about_host()
    current = reachable()
    if current == State.BOOTROM:
        bootrom_write_test(line=line, payload=amonet_payload())
        return
    line("state", probed() if current is None else current.value)
    show(text="\n".join(identity_lines()))
    if not into_recovery(line=line):
        show(text="The test needs a recovery, so it stops here.")
        return
    detect_dd(asked=asked)
    line("dd in recovery", SESSION.dd)
    listing = whole(
        marker=LISTING_OK, said=asked(command=f"ls -l {BY_NAME}/; echo {LISTING_OK}")
    )
    partitions = whole(
        marker=PARTITIONS_OK,
        said=asked(command=f"cat /proc/partitions; echo {PARTITIONS_OK}"),
    )
    try:
        chunk = usb_leg(asked=asked, line=line)
        if listing is None or partitions is None:
            line(
                "over the eMMC",
                f"skipped: the {title()}'s partition lists did not arrive whole",
            )
        else:
            node = node_names(listing=listing).get(EMMC_TARGET, "")
            sizes = node_sizes(partitions=partitions)
            emmc_leg(
                asked=asked,
                blocks=sizes.get(node_held(target=node), 0) // MEBIBYTE,
                chunk=chunk,
                line=line,
                node=node,
            )
    finally:
        asked(command=f"rm -f {USB_TEST}")
    finish(asked=asked)
