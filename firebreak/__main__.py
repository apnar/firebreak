"""Change the firmware on an Echo Dot (2nd Generation), an Echo (2nd
Generation), an Echo Dot (3rd Generation), an Echo Spot (1st Generation), an
Echo Show 5 (2nd Generation), an Echo Input or an Echo Link over USB: unlock
it, or return it to stock. It discovers what state the Echo is in and moves it
toward the target.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import os
import pathlib
import re
import shutil
import subprocess
import sys
import textwrap
from typing import TYPE_CHECKING

from firebreak import __version__
from firebreak.cache import make_cache
from firebreak.commands.backup import backup
from firebreak.commands.restore import restore
from firebreak.commands.support import report, write_test
from firebreak.commands.survey import survey_all
from firebreak.commands.write_test import EMMC_TARGET
from firebreak.devices import (
    BUILDS,
    DEFAULT_BUILDS,
    DEFAULTS,
    FIREOS5_BUILDS,
    KAMAKIRI_UNLOCKS,
    TARGETS,
    biscuit,
)
from firebreak.plugin import FireOs6, OneSlot
from firebreak.reach.host import check_adb, check_python, check_root, check_user
from firebreak.run import screen
from firebreak.run.emos import child_emos
from firebreak.run.entry import (
    BOOTROM,
    FASTBOOT,
    HARDWARE_CODES,
    REBOOT,
    SHORT,
    TWRP,
    bootrom_device,
    bootrom_entry,
    entries,
    fastboot_entry,
    reboot_entry,
    short_entry,
    twrp_entry,
)
from firebreak.run.identify import choices, choose_target
from firebreak.run.route import root
from firebreak.targets import STOCK
from firebreak.ui import (
    ARGUMENTS,
    SESSION,
    ANSIColor,
    FatalError,
    Kind,
    confirm,
    conjoined,
    paint,
    show,
    stop,
    upgrade,
    warn,
)

if TYPE_CHECKING:
    from collections.abc import Iterable

    from firebreak.plugin import Device

BACKUP = "backup"
BUILDS_COMMAND = "builds"
CREDITS = """firebreak automates work that other people did first.

xyz wrote amonet, a MediaTek bootrom exploit. firebreak's bootrom and payload
clients follow its protocol.
  https://github.com/xyzz/amonet
k4y0z made the first port of amonet to the Echo Dot (2nd Generation).
  https://github.com/chaosmaster
Rortiz2 continued that port, released it with TWRP, and keeps its XDA thread.
The bboe TWRP is a fork of their TWRP tree.
  https://github.com/R0rt1z2
  https://github.com/R0rt1z2/amonet/tree/mt8163-biscuit
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-dot-2nd-gen-2016-biscuit.4761416/
  https://github.com/R0rt1z2/twrp_device_amazon_echo-mt8163
Rortiz2 also wrote amonet-radar, kamakiri-donut, amonet-rook, amonet-cronos
and kamakiri-sapphire, the unlocks for the Echo (2nd Generation), the Echo Dot
(3rd Generation), the Echo Spot (1st Generation), the Echo Show 5 (2nd
Generation) and the Echo Link.
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-2nd-gen-2017-radar.4801290/
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-dot-3rd-gen-2018-donut.4801400/
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-spot-2017-rook.4754878/
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-show-5-2nd-gen-2021-cronos.4772596/
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-link-2018-sapphire.4813682/
Rortiz2 takes support for that work.
  https://www.paypal.com/paypalme/R0rt1z2/
  https://ko-fi.com/r0rt1z2
  https://github.com/sponsors/R0rt1z2
Ben Grisdale (bengris32) made kamakiri-cupcake, the unlock for the Echo
Input, with the help of Rortiz2. He also helped Rortiz2 with amonet-koboreru,
a preloader exploit.
  https://github.com/bengris32
  https://paypal.me/bengris32
  https://github.com/R0rt1z2/kamakiri/tree/mt8516-cupcake
  https://xdaforums.com/t/unlock-root-twrp-unbrick-amazon-echo-input-2018-cupcake.4797603/
Josh Lukens (apnar) maintains firebreak's support for the Echo Link.
  https://github.com/apnar
AntiEngineer helped find the pins and bring up UART on a Dot.
topjohnwu wrote Magisk, which roots Fire OS 5.
  https://github.com/topjohnwu/Magisk
Andy Goetz described how to short the eMMC bus at the passives beside R60.
  https://andygoetz.org/blog/2022/05/echo-dot-v2-dumping-emmc/
mtkclient, by bkerler, agrees with two of firebreak's bootrom addresses.
  https://github.com/bkerler/mtkclient
ftvdb keeps an archive of Fire OS builds.
  https://ftvdb.com/"""
DEVICES = {device.name: device for device in (*TARGETS, *KAMAKIRI_UNLOCKS)}
NO_WAIT = "--no-wait"
NS_VERSION = re.compile(pattern=r"-NS(\d{4})(\d*)_")
REPORT = "report"
RESTORE = "restore"
SURVEY = "survey"
UNLOCK = "unlock"
WRITE_TEST = "write-test"


def build_parser() -> argparse.ArgumentParser:
    about = {
        BACKUP: "copy every partition of the Echo's eMMC, its boot areas and"
        " both copies of its partition table into DIRECTORY, and write"
        " backup.json, which says how to put each byte back. A partition that"
        " begins with an image from an OTA firebreak can download names that"
        " image instead of copying it, and one changed from such an image keeps"
        " only the blocks that differ, when that OTA is in firebreak's cache. It"
        " starts the Echo's TWRP to read them,"
        " which unlocks a locked Echo first and asks before that.",
        BUILDS_COMMAND: "list every build `stock` takes for each Echo, newest"
        " first, with its Fire OS version. It needs no Echo.",
        BOOTROM: "hold the Echo in its bootrom, where amonet's payload can reach"
        " the eMMC with no firmware running. It asks before it clears boot0,"
        " which is what leaves an Echo startable from its bootrom alone. An"
        " Echo that shows no light cannot be reached this way: `firebreak"
        " short` is for that one.",
        FASTBOOT: "start the Echo's fastboot, whichever bootloader it holds. It"
        " reboots an Echo that answers adb, and asks for the button gesture"
        " where it cannot. It writes nothing.",
        REBOOT: "start the Echo's firmware, as an ordinary power-on does. It"
        " reboots an Echo in its TWRP or its fastboot, and leaves one that"
        " already runs its firmware alone. An Echo held in its bootrom needs a"
        " power cycle, and it says so. It writes nothing.",
        REPORT: "print what the Echo and this computer are, and the Echo's"
        " partition table, for a support request. It starts the Echo's recovery"
        " to read them and writes no partition.",
        RESTORE: "put back every byte a backup read, from DIRECTORY, onto the"
        " Echo it was read from. It rebuilds each partition first, downloading"
        " the OTAs the backup names, and checks each against the backup before"
        " it writes anything. It asks before it writes, and leaves the Echo in"
        " its TWRP.",
        SHORT: "hold the bootrom of an Echo that shows no light, by shorting its"
        " test point. It says where to short, waits for the bootrom, says when"
        " the short may come off, and leaves amonet's payload holding it. It"
        " writes nothing, and --device picks whose test point to describe.",
        SURVEY: "read each Amazon OTA zip for the tables in docs/devices.md. It"
        " needs no Echo.",
        TWRP: "start the Echo's TWRP. On an unlocked Echo it restarts into the"
        " recovery already there and writes nothing, and says what to do where"
        " that is not a TWRP. A locked Echo has to be unlocked first, which"
        " erases it, so that one is asked about.",
        UNLOCK: "unlock the Echo and root it, to TARGET or to the newest Fire OS"
        " firebreak supports when TARGET is left out.",
        WRITE_TEST: f"write a known pattern over the Echo's {EMMC_TARGET}"
        " partition and read it back, which tells a failing eMMC from a failing"
        " USB cable because nothing crosses USB. It leaves a fresh empty"
        " filesystem there, or says it could not.",
    }
    labels = {
        BACKUP: " [DIRECTORY]",
        RESTORE: " DIRECTORY",
        SURVEY: " OTA [OTA ...]",
        UNLOCK: " [TARGET]",
    }
    parents = option_parents()
    quiet = option_parents(hidden=True)
    navigating = ["--force", "--no-update-check", "--verbose"]
    restoring = [
        "--end-in-fireos",
        "--force",
        "--no-update-check",
        "--no-wait",
        "--verbose",
    ]
    rooting = [
        "--factory-reset",
        "--force",
        "--insecure-adb",
        "--no-update-check",
        "--verbose",
    ]
    every = sorted({"--credits", "--device", *navigating, *restoring, *rooting})
    uses = {
        BACKUP: navigating,
        BOOTROM: navigating,
        BUILDS_COMMAND: [],
        FASTBOOT: ["--no-update-check", "--verbose"],
        REBOOT: ["--no-update-check", "--verbose"],
        REPORT: ["--no-update-check", "--verbose"],
        RESTORE: navigating,
        SHORT: ["--device", "--no-update-check", "--verbose"],
        STOCK: restoring,
        SURVEY: ["--no-update-check", "--verbose"],
        TWRP: navigating,
        UNLOCK: rooting,
        WRITE_TEST: ["--no-update-check", "--verbose"],
    }
    described = dict(about)
    summaries: dict[str, dict[Device, str]] = {}
    for device, targets in TARGETS.items():
        for name, target in targets.items():
            summaries.setdefault(name, {})[device] = target.summary
    described.update({
        name: " ".join(
            f"For the {device.title}: {summary}"
            for device, summary in by_device.items()
        )
        if len(by_device) > 1
        else next(iter(by_device.values()))
        for name, by_device in summaries.items()
    })
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=f"""{target_help()}

Run it again with another of these to move the Echo there.

commands that reach one entry point and stop there:
"""
        + "\n".join(
            line
            for name in entries()
            for line in listed(label=name + labels.get(name, ""), summary=about[name])
        )
        + """

other commands:
"""
        + "\n".join(
            line
            for name in sorted(about)
            if name not in {UNLOCK, *entries()}
            for line in listed(label=name + labels.get(name, ""), summary=about[name])
        )
        + "\n\nRun `firebreak COMMAND --help` for what that command takes.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        parents=[
            (
                quiet
                if name
                in {
                    "--device",
                    "--end-in-fireos",
                    "--factory-reset",
                    "--force",
                    "--insecure-adb",
                    "--no-wait",
                }
                else parents
            )[name]
            for name in every
        ],
        prog="firebreak",
    )
    parser.add_argument(
        "--version", action="version", version=f"firebreak {__version__}"
    )
    commands = parser.add_subparsers(
        dest="command",
        help="the command to run, one of those listed below",
        metavar="COMMAND",
    )
    for name in sorted(uses):
        made = commands.add_parser(
            name,
            description="\n".join(textwrap.wrap(described[name], width=74))
            if name == STOCK
            else described[name],
            epilog=stock_builds_help() if name == STOCK else None,
            formatter_class=argparse.RawDescriptionHelpFormatter
            if name == STOCK
            else argparse.HelpFormatter,
            parents=[
                (parents if each in uses[name] and each != NO_WAIT else quiet)[each]
                for each in sorted({*uses[name], "--device"})
            ],
        )
        if name == STOCK:
            made.add_argument(
                "build",
                default=None,
                help="the build to install; `firebreak builds` lists them",
                metavar="BUILD",
                nargs="?",
            )
        elif name == BACKUP:
            made.add_argument(
                "directory",
                help="where to write the backup, a new or empty directory;"
                " DEVICE-SERIAL-DATE in this directory when left out",
                metavar="DIRECTORY",
                nargs="?",
            )
        elif name == RESTORE:
            made.add_argument(
                "directory",
                help="a directory that backup wrote",
                metavar="DIRECTORY",
            )
            made.add_argument(
                "--only-userdata",
                action="store_true",
                help="write only the userdata partition, which holds the Echo's"
                " setup, over the partition table it already has",
            )
        elif name == SURVEY:
            made.add_argument(
                "otas", help="an Amazon OTA zip", metavar="OTA", nargs="+"
            )
        elif name == UNLOCK:
            made.add_argument(
                "target",
                choices=unlock_targets(),
                help="the target to unlock to, one of "
                + ", ".join(unlock_targets())
                + "; the newest Fire OS when left out",
                metavar="TARGET",
                nargs="?",
            )
    return parser


def builds_list() -> str:
    lines: list[str] = []
    for device, each in BUILDS.items():
        if STOCK not in TARGETS.get(device, {}):
            continue
        if lines:
            lines.append("")
        lines.append(f"{device.title}, {DEFAULT_BUILDS[device]} when left out:")
        lines.extend(
            f"  {build:<14}Fire OS {fireos_version(build=build, name=each[build].name)}"
            + ("" if each[build].verified else ", not yet verified on hardware")
            for build in ordered(builds=each)
        )
    return "\n".join(lines)


def check_for_update() -> None:
    with contextlib.suppress(Exception):
        import update_checker  # ruff: ignore[import-outside-top-level]

        result = update_checker.UpdateChecker().check(
            package_name="firebreak", package_version=__version__
        )
        if result:
            how, line = upgrade()
            warn(text=f"{result} To use it, {how}:")
            show(kind=Kind.WARN, text=paint(code=ANSIColor.YELLOW, text=f"  {line}"))


def child_main(*, arguments: list[str], name: str) -> int:
    if sys.path[0] == str(pathlib.Path.cwd()):
        del sys.path[0]
    return {"emos": child_emos}[name](action=arguments[0])


def chosen_device(*, name: str | None) -> Device | None:
    if len(choices(device=None, name=name)) <= 1:
        return None
    return bootrom_device()


def cli() -> None:
    options = parsed()
    if options.command == BUILDS_COMMAND:
        print(builds_list())
        return
    if options.command == SURVEY:
        check_root()
        make_cache()
        survey_all(paths=[pathlib.Path(path) for path in options.otas])
        return
    ARGUMENTS.build = options.build
    ARGUMENTS.verbose = options.verbose
    if os.environ.pop("ANDROID_SERIAL", None):
        warn(
            text="ANDROID_SERIAL is ignored: firebreak works on the one Echo on USB,"
            " in any mode, and a bootrom or a preloader has no serial to match."
        )
    check_python()
    for tool in ("adb", "fastboot"):
        if not shutil.which(cmd=tool):
            raise FatalError(
                message=tool + " not found: install Android platform-tools"
            )
    check_user()
    if not options.no_update_check:
        check_for_update()
    check_adb()
    make_cache()
    SESSION.fastboot = not options.end_in_fireos
    SESSION.no_wait = options.force
    SESSION.short = options.command == SHORT
    given_device(command=options.command, name=options.device)
    command = {
        BACKUP: functools.partial(
            backup, directory=options.directory, force=options.force
        ),
        BOOTROM: functools.partial(bootrom_entry, force=options.force),
        FASTBOOT: fastboot_entry,
        REBOOT: reboot_entry,
        REPORT: report,
        RESTORE: functools.partial(
            restore,
            directory=options.directory,
            force=options.force,
            only_userdata=options.only_userdata,
        ),
        SHORT: short_entry,
        TWRP: functools.partial(
            twrp_entry, finishes_moved_table=True, force=options.force
        ),
        WRITE_TEST: write_test,
    }.get(options.command)
    if command:
        command()
        return
    name = options.target if options.command == UNLOCK else options.command
    ARGUMENTS.target = choose_target(
        device=chosen_device(name=name), name=name, reader=bootrom_device
    )
    ARGUMENTS.factory_reset = options.factory_reset
    ARGUMENTS.insecure_adb = options.insecure_adb
    if ARGUMENTS.factory_reset and not (
        isinstance(ARGUMENTS.target.installs, FireOs6 | OneSlot)
        and ARGUMENTS.target.unlock
    ):
        raise FatalError(
            message=f"{ARGUMENTS.target.name} takes no --factory-reset for the"
            f" {ARGUMENTS.target.device.title}: it erases userdata anyway."
        )
    device = ARGUMENTS.target.device
    if ARGUMENTS.target.name == STOCK:
        stock_build(device=device, force=options.force, wanted=options.build)
    root()


def fireos_version(*, build: str, name: str) -> str:
    found = NS_VERSION.search(name)
    if found is None:
        return build.partition("-")[0]
    base, patch = found.groups()
    # Amazon dots out a four-digit codename, NS6575 as 6.5.7.5, but names a
    # fifth digit as a patch on the undotted base, NS65751 as 6575.1.
    return f"{base}.{patch}" if patch else ".".join(base)


def given_device(*, command: str, name: str | None) -> None:
    if command == SHORT:
        SESSION.device = DEVICES.get(name)
    else:
        SESSION.bootrom_answer = DEVICES.get(name)


def leave(*, status: object) -> None:
    if not SESSION.raw_usb:
        if status:
            sys.exit(status)
        return
    if isinstance(status, str):
        print(status, file=sys.stderr)
        status = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status or 0)


def listed(*, label: str, summary: str) -> list[str]:
    return [
        f"  {label}",
        *textwrap.wrap(
            break_on_hyphens=False,
            initial_indent=" " * 6,
            subsequent_indent=" " * 6,
            text=summary,
            width=74,
        ),
    ]


def main() -> None:
    if sys.argv[1:2] == ["_child"]:
        sys.exit(child_main(arguments=sys.argv[3:], name=sys.argv[2]))
    try:
        reported()
    except SystemExit as error:
        leave(status=error.code)
    leave(status=0)


def option_parents(*, hidden: bool = False) -> dict[str, argparse.ArgumentParser]:
    made: dict[str, argparse.ArgumentParser] = {}
    for name, summary in (
        (
            "--end-in-fireos",
            (
                "let the Echo start the firmware it now holds at the end, where"
                " the run otherwise leaves it in fastboot, which the next run"
                " reaches with no button held"
            ),
        ),
        (
            "--factory-reset",
            (
                "erase userdata before the target's install, and on Fire OS 6"
                " install the target's build in both slots, where the target"
                " otherwise keeps the Echo's Wi-Fi and Alexa setup"
            ),
        ),
        (
            "--insecure-adb",
            (
                "let any computer use the rooted Echo's root adb, over USB and"
                " Wi-Fi port 5555, with no key; anyone on its network gets a"
                " root shell. Without it, adb takes only this computer's key"
            ),
        ),
        ("--no-update-check", "do not ask PyPI whether a newer firebreak exists"),
        (
            "--no-wait",
            ("start the writes at once, without the 10 seconds that Ctrl-C cancels in"),
        ),
        (
            "--force",
            (
                "do not ask before a write that a command needs to reach the"
                " state it is named for, and start stock's writes without the 10"
                " seconds that Ctrl-C cancels in"
            ),
        ),
        (
            "--verbose",
            (
                "print each adb and fastboot command, its exit status and the"
                " time, and each state the Echo reaches"
            ),
        ),
    ):
        made[name] = argparse.ArgumentParser(
            add_help=False, argument_default=argparse.SUPPRESS
        )
        made[name].add_argument(
            name,
            action="store_true",
            help=argparse.SUPPRESS if hidden else summary,
        )
    made["--credits"] = argparse.ArgumentParser(
        add_help=False, argument_default=argparse.SUPPRESS
    )
    made["--credits"].add_argument(
        "--credits",
        action="version",
        help=(
            "show acknowledgement of those whose work firebreak is built upon and exit"
        ),
        version=CREDITS,
    )
    made["--device"] = argparse.ArgumentParser(
        add_help=False, argument_default=argparse.SUPPRESS
    )
    made["--device"].add_argument(
        "--device",
        choices=DEVICES,
        help=argparse.SUPPRESS
        if hidden
        else "whose test point to describe, which an Echo that shows no light"
        " cannot say itself. Every other command reads the device from the"
        " Echo, and takes it only where the Echo's bootrom is one that several"
        " devices share: "
        + ", ".join(sorted(shared_bootroms()))
        + ". One of: "
        + ", ".join(f"{device.name} for the {device.title}" for device in TARGETS),
    )
    return made


def ordered(*, builds: Iterable[str]) -> list[str]:
    fireos5 = frozenset().union(*FIREOS5_BUILDS.values())
    return sorted(
        builds,
        key=lambda build: (
            build not in fireos5,
            tuple(map(int, build.replace("-", ".").split("."))),
        ),
        reverse=True,
    )


def parsed() -> argparse.Namespace:
    parser = build_parser()
    options = parser.parse_args()
    for option, default in (
        ("build", ""),
        ("device", None),
        ("directory", ""),
        ("end_in_fireos", False),
        ("factory_reset", False),
        ("force", False),
        ("insecure_adb", False),
        ("no_update_check", False),
        ("no_wait", False),
        ("only_userdata", False),
        ("target", None),
        ("verbose", False),
    ):
        setattr(options, option, getattr(options, option, None) or default)
    if options.command is None:
        parser.print_help()
        sys.exit(1)
    takes = {
        BACKUP: {"force"},
        BOOTROM: {"force"},
        BUILDS_COMMAND: set(),
        FASTBOOT: set(),
        REPORT: set(),
        RESTORE: {"force"},
        SHORT: {"device"},
        STOCK: {"end_in_fireos", "force", "no_wait"},
        SURVEY: set(),
        TWRP: {"force"},
        WRITE_TEST: set(),
    }.get(options.command, {"factory_reset", "force", "insecure_adb"})
    for option in sorted(
        {
            "device",
            "end_in_fireos",
            "factory_reset",
            "force",
            "insecure_adb",
            "no_wait",
        }
        - takes
    ):
        if option == "device" and options.device in shared_bootroms():
            continue
        if getattr(options, option):
            dashed = option.replace("_", "-")
            parser.error(message=f"{options.command} takes no --{dashed}")
    if options.command == STOCK and options.build not in {
        "",
        *(build for each in BUILDS.values() for build in each),
    }:
        parser.error(
            message=f"argument BUILD: no Echo has a stock build {options.build}."
            f" `firebreak builds` lists the builds {STOCK} takes."
        )
    if options.no_wait:
        warn(
            text=f"{NO_WAIT} is deprecated and goes away in firebreak 2.0. It is"
            " --force now, which this run takes in its place."
        )
        options.force = True
    return options


def reported() -> None:
    try:
        cli()
    except FatalError as error:
        stop(error=error)
    except KeyboardInterrupt:
        stop(error=FatalError(message="stopped", prefix=""))
    except subprocess.TimeoutExpired as error:
        stop(
            error=FatalError(
                message=f"{' '.join(map(str, error.cmd))} did not finish in"
                f" {error.timeout:.0f} seconds"
            )
        )
    finally:
        screen.release()


def shared_bootroms() -> set[str]:
    return {
        device.name
        for sharing in HARDWARE_CODES.values()
        if len(sharing) > 1
        for device in sharing
    }


def stock_build(*, device: Device, force: bool, wanted: str) -> None:
    ARGUMENTS.build = wanted or DEFAULT_BUILDS[device]
    if ARGUMENTS.build not in BUILDS[device]:
        raise FatalError(
            message=f"the {device.title} has no stock build {ARGUMENTS.build}."
            f" `firebreak builds` lists the builds {STOCK} takes for each Echo."
        )
    if not BUILDS[device][ARGUMENTS.build].verified:
        confirm(
            force=force,
            question=f"Restore stock {ARGUMENTS.build} anyway?",
            what=f"stock {ARGUMENTS.build} has not been restored to and unlocked"
            f" from on an {device.title}, so this run would be its first",
        )
    if ARGUMENTS.build in biscuit.BOOTROM_BUILDS and SESSION.fastboot:
        warn(
            text=f"Stock {ARGUMENTS.build} ends in its bootrom over a serial port,"
            f" which cannot leave the {device.title} in fastboot. firebreak holds"
            " it in its bootrom instead, where the next run picks it up with no"
            " button held."
        )


def stock_builds_help() -> str:
    defaults = [
        f"{DEFAULT_BUILDS[device]} on the {device.title}"
        for device in BUILDS
        if STOCK in TARGETS.get(device, {})
    ]
    return "\n".join(
        textwrap.wrap(
            "BUILD is the stock build to install. Left out, it is "
            + conjoined(conjunction="and", items=defaults)
            + ". `firebreak builds` lists every build it"
            " takes, with its Fire OS version.",
            width=74,
        )
    )


def target_help() -> str:
    lines = []
    for device, targets in TARGETS.items():
        if lines:
            lines.append("")
        lines.append(f"commands for the {device.title}:")
        default = DEFAULTS.get(device)
        if STOCK in targets:
            lines.extend(
                listed(label=STOCK + " [BUILD]", summary=targets[STOCK].summary)
            )
        unlocks = sorted(
            (target for target in targets.values() if target.unlock),
            key=lambda target: (target.name != default, target.name),
        )
        if not unlocks:
            continue
        lines.append(f"  {UNLOCK} [TARGET], where TARGET is one of:")
        for target in unlocks:
            label = target.name + (", the default" if target.name == default else "")
            lines.extend(
                "  " + line for line in listed(label=label, summary=target.summary)
            )
    return "\n".join(lines)


def unlock_targets() -> list[str]:
    return sorted({
        name
        for targets in TARGETS.values()
        for name, target in targets.items()
        if target.unlock
    })


if __name__ == "__main__":
    main()
