from __future__ import annotations

import contextlib
import os
import pathlib
import shlex
import subprocess
import sys
import threading
import time
from typing import BinaryIO

from firebreak.cache import digest
from firebreak.devices import DEVICES
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    asked_for,
    clock,
    program,
    replug,
    show,
    title,
)

AS_ROOT = (
    "run this as your own user, not as root or with sudo: the downloads would"
    " belong to root, and on Linux udev rules let a user open the Echo"
)
DOT_TEMPORARY_DIRECTORY = pathlib.PurePosixPath("/tmp")  # ruff: ignore[hardcoded-temp-file]
FEED_CHUNK = 1 << 20
MORE_THAN_ONE = (
    "more than one Echo is on USB, and firebreak works on one at a time: unplug"
    " all but the one to work on"
)
NEW_GROUP = """this shell predates its user joining plugdev. Log in again, or run:

adb kill-server
"""
NO_ACCESS = """this user cannot open the Echo over USB. These commands let it:

sudo groupadd -f plugdev
sudo tee /etc/udev/rules.d/51-echo-dot.rules >/dev/null <<'EOF'
SUBSYSTEM=="usb", ATTR{idVendor}=="1949", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="4ee2", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", ATTR{idProduct}=="d001", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="0bb4", ATTR{idProduct}=="0c01", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="0e8d", ATTR{idProduct}=="0003", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="usb", ATTR{idVendor}=="0e8d", ATTR{idProduct}=="201c", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="tty", ATTRS{idVendor}=="0e8d", ATTRS{idProduct}=="0003", MODE="0660", GROUP="plugdev", TAG+="uaccess"
SUBSYSTEM=="tty", ATTRS{idVendor}=="1949", ATTRS{idProduct}=="2007", MODE="0660", GROUP="plugdev", TAG+="uaccess"
EOF
sudo udevadm control --reload
sudo udevadm trigger
sudo usermod -aG plugdev "$USER"
adb kill-server

Then run it again with the new group, which a new login also has:

"""  # ruff: ignore[line-too-long]
PUSH_TRIES = 3
RECONNECT_WAIT = 120
SCRIPT_OK = "script-ok"
STORE_PYTHON = (
    "this Python is the Microsoft Store's. Windows keeps the files it writes"
    " under AppData in a private folder that adb and fastboot cannot see, so"
    " the unlock cannot load its image. "
)


def adb_script(*, body: str, name: str, work: pathlib.Path) -> bool:
    local = work / name
    with local.open(mode="w", newline="\n") as file:
        file.write(body)
    remote = DOT_TEMPORARY_DIRECTORY / "root-step.sh"
    push_checked(local=local, remote=remote)
    command = f"sh {remote}; s=$?; rm -f {remote}; [ $s = 0 ] && echo {SCRIPT_OK}"
    output = run(arguments=["adb", "shell", command], timeout=300).stdout
    return output.strip().split(sep="\n")[-1:] == [SCRIPT_OK]


def adb_shell(*, command: str, timeout: float = 300) -> str:
    output = run(arguments=["adb", "shell", "-n", command], timeout=timeout).stdout
    return "\n".join(
        line
        for line in output.split(sep="\n")
        if not line.startswith("__bionic_open_tzdata")
    ).strip()


def adb_state(*, timeout: float = 30) -> str:
    if not usb_serial():
        return ""
    return run(arguments=["adb", "get-state"], timeout=timeout).stdout.strip()


def an_echo(*, line: str) -> bool:
    fields = dict(
        part.split(maxsplit=1, sep=":") for part in line.split()[2:] if ":" in part
    )
    if "device" not in fields:
        return True
    model = fields.get("model", "").replace("_", " ")
    return any(
        fields["device"].removesuffix("_puffin") == device.name
        or model in device.models
        for device in DEVICES
    )


def check_adb() -> None:
    words = run(arguments=["adb", "version"], timeout=30).stdout.split()
    version = (
        words[4] if words[:4] == ["Android", "Debug", "Bridge", "version"] else "?"
    )
    parts = version.split(sep=".")
    if not all(part.isdigit() for part in parts) or tuple(map(int, parts)) < (1, 0, 36):
        raise FatalError(
            message=f"adb reports version {version}; this needs 1.0.36"
            " (platform-tools r24) or newer"
        )


def check_python() -> None:
    base = pathlib.Path(getattr(sys, "_base_executable", "") or sys.executable)
    if "windowsapps" in (part.lower() for part in base.parts):
        raise FatalError(
            message=STORE_PYTHON
            + "Run `uvx --managed-python firebreak@latest`, which uses uv's"
            " own Python, or install Python from python.org"
        )


def check_root() -> None:
    if os.name != "nt" and os.geteuid() == 0:
        raise FatalError(message=AS_ROOT)


def check_user() -> None:
    check_root()
    if not sys.platform.startswith("linux"):
        return
    import grp  # ruff: ignore[import-outside-top-level]
    import pwd  # ruff: ignore[import-outside-top-level]

    try:
        plugdev = grp.getgrnam(name="plugdev")
    except KeyError:
        raise FatalError(message=NO_ACCESS + rerun()) from None
    if plugdev.gr_gid in {*os.getgroups(), os.getegid()}:
        return
    if pwd.getpwuid(os.getuid()).pw_name in plugdev.gr_mem:
        raise FatalError(message=NEW_GROUP + rerun())
    raise FatalError(message=NO_ACCESS + rerun())


def child(*, arguments: list[str] | None = None, name: str) -> list[str]:
    return [
        sys.executable,
        "-m",
        "firebreak",
        "_child",
        name,
        *(arguments or []),
    ]


def child_path() -> str:
    return str(pathlib.Path(__file__).resolve().parents[1])


def command(  # ruff: ignore[too-many-arguments]
    *,
    arguments: list[str | pathlib.PurePath],
    directory: pathlib.Path | None = None,
    environment: dict[str, str] | None = None,
    standard_error: int | None = None,
    standard_input: int | BinaryIO | None = None,
    standard_output: int | None = None,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[bytes]:
    loud = ARGUMENTS.verbose and not SESSION.probing
    if loud:
        show(text=f"{clock()} $ {' '.join(map(str, arguments))}")
    result = subprocess.run(
        args=arguments,
        check=False,
        cwd=directory,
        env=environment,
        stderr=standard_error,
        stdin=standard_input,
        stdout=standard_output,
        timeout=timeout,
    )
    if loud:
        show(text=f"{clock()}   exit {result.returncode}")
    return result


def devices(*, arguments: list[str]) -> str:
    for _ in range(5):
        output = run(arguments=arguments, timeout=30).stdout
        lines = output.splitlines()
        if not any("no permissions" in line for line in lines) or any(
            line.split()[1:2] in (["device"], ["recovery"], ["fastboot"])
            for line in lines
        ):
            return output
        time.sleep(1)
    raise FatalError(message=NO_ACCESS + rerun())


def fed(*, piece: pathlib.Path, target: BinaryIO) -> None:
    with piece.open(mode="rb") as source:
        while chunk := source.read(FEED_CHUNK):
            target.write(chunk)


def getvar(*, name: str, strict: bool = False) -> str:
    try:
        output = run(arguments=["fastboot", "getvar", name], timeout=30).stdout
    except subprocess.TimeoutExpired:
        if strict:
            raise FatalError(
                message=f"fastboot did not answer what {name} is within 30"
                " seconds, so nothing was written. " + again()
            ) from None
        return ""
    for line in output.splitlines():
        if line.startswith(name + ":"):
            return line[len(name) + 1 :].strip()
    return ""


def in_fastboot() -> bool:
    output = devices(arguments=["fastboot", "devices"])
    serials = [
        line.split()[0]
        for line in output.splitlines()
        if line.split()[1:2] == ["fastboot"]
    ]
    if len(serials) > 1:
        raise FatalError(message=MORE_THAN_ONE)
    return bool(serials)


def last_line(*, said: str) -> str:
    return said.rsplit(maxsplit=1, sep="\n")[-1]


def md5_mismatch(*, command: str, timeout: float = 300, want: str) -> str:
    got = [
        *last_line(said=adb_shell(command=command, timeout=timeout)).split(sep=" "),
        "",
    ][0]
    return "" if got == want else f": read {got or 'nothing'}, expected {want}"


def no_port_help() -> str:
    if sys.platform.startswith("linux"):
        return (
            "No new /dev/ttyACM* port could be opened. Stop ModemManager if it runs,\n"
            "and check that /etc/udev/rules.d/51-echo-dot.rules has this line:\n\n"
            'SUBSYSTEM=="tty", ATTRS{idVendor}=="0e8d", ATTRS{idProduct}=="0003",'
            ' MODE="0660", GROUP="plugdev", TAG+="uaccess"'
        )
    if sys.platform == "darwin":
        return "No new /dev/cu.usbmodem* port appeared."
    return "No new COM port appeared. Windows may need a driver for USB ID 0e8d:0003."


def on_usb(*, line: str) -> bool:
    if os.name != "nt":
        return " usb:" in line
    parts = line.split()
    return (
        parts[1:2] in (["device"], ["recovery"], ["unauthorized"])
        and ":" not in parts[0]
        and not parts[0].startswith("emulator-")
    )


def push_checked(
    *, advice: str = "", local: pathlib.Path, remote: str | pathlib.PurePosixPath
) -> None:
    for attempt in range(PUSH_TRIES):
        if attempt:
            reconnect(remote=remote)
        try:  # ruff: ignore[too-many-statements-in-try-clause]
            result = run(arguments=["adb", "push", local, remote], timeout=600)
            if result.returncode != 0:
                said = result.stdout
                continue
            if not md5_mismatch(
                command=f"md5sum {remote}", want=digest(kind="md5", path=local)
            ):
                return
            said = "its md5 read back did not match"
        except subprocess.TimeoutExpired as error:
            said = (
                f"{' '.join(map(str, error.cmd))} did not finish in"
                f" {error.timeout:.0f} seconds"
            )
    raise FatalError(
        message=f"{remote} did not arrive intact after {PUSH_TRIES} tries;"
        f" the last: {said}. {advice}" + asked_for()
    )


def reconnect(*, read: bool = False, remote: str | pathlib.PurePosixPath) -> None:
    PROGRESS.note(
        message=f"{remote} did not {'answer' if read else 'arrive'}; waiting for"
        f" the {title()} to reconnect to try again."
    )
    try:
        run(arguments=["adb", "wait-for-recovery"], timeout=RECONNECT_WAIT)
    except subprocess.TimeoutExpired:
        raise FatalError(
            message=f"the {title()} did not reconnect over USB in recovery within"
            f" {RECONNECT_WAIT} seconds. A USB port that cannot power the"
            f" {title()} can cause this. To retry, {replug()} " + asked_for()
        ) from None
    time.sleep(5)


def rerun() -> str:
    command = shlex.join(split_command=[*program(), *sys.argv[1:]])
    return "sg plugdev -c " + shlex.quote(s=command)


def run(
    *,
    arguments: list[str | pathlib.PurePath],
    check: bool = False,
    directory: pathlib.Path | None = None,
    standard_input: BinaryIO | int = subprocess.DEVNULL,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    result = command(
        arguments=arguments,
        directory=directory,
        standard_error=subprocess.STDOUT,
        standard_input=standard_input,
        standard_output=subprocess.PIPE,
        timeout=timeout,
    )
    result.stdout = result.stdout.decode(encoding="utf-8", errors="replace").replace(
        "\r", ""
    )
    if check and result.returncode != 0:
        raise FatalError(
            message=f"{' '.join(map(str, arguments))} failed:\n{result.stdout}"
        )
    return result


def stream(
    *, arguments: list[str], pieces: list[pathlib.Path], timeout: float
) -> subprocess.CompletedProcess[str]:
    loud = ARGUMENTS.verbose and not SESSION.probing
    if loud:
        show(text=f"{clock()} $ {' '.join(arguments)} < {len(pieces)} pieces")
    with subprocess.Popen(
        args=arguments,
        stderr=subprocess.STDOUT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as process:
        said = bytearray()

        def feed() -> None:
            try:
                for piece in pieces:
                    fed(piece=piece, target=process.stdin)
            except (OSError, ValueError):
                pass
            finally:
                with contextlib.suppress(OSError, ValueError):
                    process.stdin.close()

        def drain() -> None:
            said.extend(process.stdout.read())

        threads = [threading.Thread(daemon=True, target=work) for work in (feed, drain)]
        for thread in threads:
            thread.start()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
        for thread in threads:
            thread.join()
    if loud:
        show(text=f"{clock()}   exit {process.returncode}")
    return subprocess.CompletedProcess(
        args=arguments,
        returncode=process.returncode,
        stdout=said.decode(encoding="utf-8", errors="replace").replace("\r", ""),
    )


def usb_serial() -> str | None:
    output = devices(arguments=["adb", "devices", "-l"])
    connected_serials = [
        line.split()[0]
        for line in output.splitlines()[1:]
        if on_usb(line=line) and "no permissions" not in line and an_echo(line=line)
    ]
    if len(connected_serials) > 1:
        raise FatalError(message=MORE_THAN_ONE)
    if connected_serials:
        os.environ["ANDROID_SERIAL"] = connected_serials[0]
        return connected_serials[0]
    os.environ.pop("ANDROID_SERIAL", None)
    return None
