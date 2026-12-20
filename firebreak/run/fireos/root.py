from __future__ import annotations

import base64
import binascii
import contextlib
import hashlib
import pathlib
import stat
import tempfile
import time

from firebreak.cache import (
    CACHE,
    MAGISK,
    fetch,
)
from firebreak.devices import BY_NAME, FASTBRICKS
from firebreak.formats.android.adbkey import public_key
from firebreak.formats.android.bootimg import (
    boot_image,
    cpio,
    magisk_db,
    magisk_files,
    ramdisk_fosflags,
    root_adb_boot,
)
from firebreak.reach.host import (
    DOT_TEMPORARY_DIRECTORY,
    PUSH_TRIES,
    adb_script,
    adb_shell,
    md5_mismatch,
    push_checked,
    run,
)
from firebreak.reach.twrp import (
    DISK,
    partitions,
    write_system,
)
from firebreak.run.fireos.common import Shell, active_slot, adb_state, polled
from firebreak.run.fireos.system import system_build, system_image, write_boot
from firebreak.run.fireos.wipe import erased, wipe_userdata
from firebreak.run.unlock import kaeru_chain
from firebreak.ui import (
    ARGUMENTS,
    PROGRESS,
    SESSION,
    FatalError,
    again,
    confirm,
    title,
)

ADB_KEY = DOT_TEMPORARY_DIRECTORY / "adbkey.pub"


BOOT_ROOT_INSTALL = "Installing zip file '/sdcard/boot-root.zip'"


HOSTS_OK = "hosts-ok"


HOST_KEY = pathlib.Path.home() / ".android" / "adbkey"


KEY_TYPES = {
    bytes.fromhex("2a8648ce3d0201"): "ECDSA",
    bytes.fromhex("2a864886f70d010101"): "RSA",
}


UPDATES_OK = "updates-ok"


UPDATE_HOSTS = (
    "amzdigitaldownloads.edgesuite.net",
    "d1s31zyz7dcc2d.cloudfront.net",
    "d1s31zyz7dcc2d.cloudfront.prod.ota-cloudfront.net",
    "prod.ota-cloudfront.net",
    "softwareupdates.amazon.com",
    "updates.amazon.com",
)


ZIP_OK = "zip-ok"


def adb_key() -> bytes:
    path = HOST_KEY
    if not path.is_file():
        run(arguments=["adb", "start-server"], timeout=30)
    try:
        key = public_key(pem=path.read_bytes())
    except OSError as error:
        raise FatalError(
            message=f"{path} cannot be read. The unlock lets only the adb key in"
            f" it into the {title()}, so nothing was written."
        ) from error
    if not key:
        raise FatalError(
            message=f"{path} does not hold the 2048-bit RSA key adb makes. The"
            f" unlock lets only the adb key in it into the {title()}, so nothing"
            " was written."
        )
    with contextlib.suppress(OSError):
        named = path.with_suffix(".pub").read_bytes().splitlines()[:1]
        if named and named[0].split()[:1] == [key.strip()]:
            return named[0].rstrip() + b"\n"
    return key


def boot_root_ended() -> str:
    deadline = time.monotonic() + 300
    while True:
        said = polled(
            command="grep -E '^Installing zip file|Updater process ended'"
            f" /tmp/recovery.log | tail -2; echo {ZIP_OK}"
        )
        if (
            said[-1:] == [ZIP_OK]
            and said[-3:-2] == [BOOT_ROOT_INSTALL]
            and "Updater process ended" in said[-2]
        ):
            return said[-2]
        if time.monotonic() > deadline:
            raise FatalError(
                message="TWRP did not finish installing boot-root.zip within 5"
                f" minutes. Leave the {title()} powered. " + again()
            )
        time.sleep(5)


def install_magisk(*, magisk: pathlib.Path, work: pathlib.Path) -> None:
    database = work / "magisk.db"
    magisk_db(path=database)
    files = magisk_files(database=database.read_bytes(), magisk=magisk)
    archive = work / "magisk.cpio"
    archive.write_bytes(data=cpio(files=files))
    push_checked(local=archive, remote=DOT_TEMPORARY_DIRECTORY / "magisk.cpio")
    if not adb_script(body=Shell.MAGISK.value, name="magisk.sh", work=work):
        raise FatalError(message="Magisk 17.3 did not install")
    names = sorted(name for name, (mode, _) in files.items() if stat.S_ISREG(mode))
    want = hashlib.md5(
        b"".join(files[name][1] for name in names), usedforsecurity=False
    ).hexdigest()
    paths = " ".join(name.decode() for name in names)
    if md5_mismatch(command=f"cd /; cat {paths} | md5sum", want=want):
        raise FatalError(message=f"Magisk 17.3's files did not verify on the {title()}")


def key_type(*, value: bytes | str | None) -> str:
    text = value.encode() if isinstance(value, str) else value or b""
    try:
        der = base64.b64decode(
            b"".join(
                line
                for line in text.splitlines()
                if not line.strip().startswith(b"-----")
            )
        )
    except binascii.Error:
        return ""
    return next((name for oid, name in KEY_TYPES.items() if oid in der), "")


def lock_key() -> bytes | None:
    return None if ARGUMENTS.insecure_adb else adb_key()


def reboot_rooted() -> None:
    for attempt in range(PUSH_TRIES):
        if attempt and not still_in_recovery():
            return
        if run(arguments=["adb", "reboot"], timeout=60).returncode == 0:
            return
    raise FatalError(
        message=f"the {title()} did not take `adb reboot`. boot-root.zip is installed,"
        f" so unplug the {title()}'s power and plug it back in without holding"
        " any button to start rooted Fire OS 6."
    )


def root_slot(*, build: str, wiped: bool, zip_path: pathlib.Path) -> None:
    PROGRESS.begin(estimate=10, label="installing boot-root")
    push_checked(local=zip_path, remote="/sdcard/boot-root.zip")
    output = adb_shell(command="twrp install /sdcard/boot-root.zip", timeout=300)
    errors = [line for line in output.split(sep="\n") if "(!) Error" in line]
    if errors:
        raise FatalError(message="boot-root.zip failed: " + errors[0])
    ended = boot_root_ended()
    erased(path="/sdcard/boot-root.zip", wiped=wiped)
    if not ended.endswith("RC=0"):
        raise FatalError(message="boot-root.zip failed: " + ended)
    slot = active_slot()
    patched = adb_shell(
        command=f"grep -c 'slot _{slot}: neutering ota updates' /tmp/recovery.log;"
        f" echo {ZIP_OK}",
        timeout=30,
    ).split(sep="\n")
    counted = "".join(patched[-2:-1]).strip()
    if patched[-1:] != [ZIP_OK] or not counted.isdigit() or not int(counted):
        raise FatalError(
            message=f"boot-root.zip ended without patching slot {slot}, which holds"
            f" Fire OS 6 {build}. " + again()
        )
    key = lock_key()
    if key:
        with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
            local = pathlib.Path(temporary) / ADB_KEY.name
            local.write_bytes(data=key)
            push_checked(local=local, remote=ADB_KEY)
    off = adb_shell(
        command=Shell.UPDATES.value.format(
            by_name=BY_NAME,
            hosts=" ".join(UPDATE_HOSTS),
            key=ADB_KEY,
            ok=UPDATES_OK,
            secure=int(bool(key)),
        ),
        timeout=60,
    ).split(sep="\n")
    found = {line[len("fos6-") :] for line in off if line.startswith("fos6-")}
    missed = sorted(name for name in found | {slot} if f"off-{name}" not in off)
    if off[-1:] != [UPDATES_OK] or missed:
        raise FatalError(
            message="Amazon's updates were not blocked in Fire OS 6's"
            f" slot {' and '.join(missed or [slot])}. " + again()
        )
    unset = sorted(name for name in found | {slot} if f"adb-{name}" not in off)
    if unset:
        wanted = "locked to this computer's key" if key else "opened to any computer"
        raise FatalError(
            message=f"adb was not {wanted} in Fire OS 6's"
            f" slot {' and '.join(unset)}. " + again()
        )
    PROGRESS.begin(estimate=60, label=f"waiting for rooted Fire OS 6 {build}")
    reboot_rooted()


def stage_install_fireos(*, reboot: bool = True, slot: str = "") -> None:
    fireos = fetch(download=ARGUMENTS.target.installs.package)
    magisk = fetch(download=MAGISK)
    slot = slot or adb_shell(command="getprop ro.boot.slot_suffix", timeout=30)
    if slot not in {"_a", "_b"}:
        raise FatalError(message=f"TWRP reports the boot slot {slot!r}, not _a or _b")
    boot, system = f"{BY_NAME}/boot{slot}_x", f"{BY_NAME}/system{slot}"
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        work = pathlib.Path(temporary)
        PROGRESS.begin(estimate=5, label="formatting userdata")
        if not adb_script(body=Shell.DATA.value, name="data.sh", work=work):
            raise FatalError(message="userdata did not format and mount")
        PROGRESS.begin(estimate=120, label="writing Fire OS 5.5.5.4's /system")
        slices, want, blocks = system_image(package=ARGUMENTS.target.installs.package)
        write_system(blocks=blocks, slices=slices, system=system, want=want)
        body = Shell.SYSTEM.value.format(
            fosflags=1, hosts=" ".join(UPDATE_HOSTS), system=system
        )
        if not adb_script(body=body, name="system.sh", work=work):
            raise FatalError(message="patching /system failed")

        PROGRESS.begin(estimate=10, label="writing the boot image and Magisk")
        data = boot_image(fireos=fireos, key=lock_key(), magisk=magisk)
        wrong = write_boot(data=data, target=boot)
        if wrong:
            raise FatalError(
                message=f"the patched boot image did not verify on the {title()}"
                + wrong
            )

        install_magisk(magisk=magisk, work=work)
    if reboot:
        PROGRESS.begin(estimate=345, label="waiting for rooted Fire OS 5")
        run(arguments=["adb", "reboot"])


def stage_install_root_adb() -> None:
    installs = ARGUMENTS.target.installs
    kaeru_chain(unlock=FASTBRICKS[ARGUMENTS.target.device])
    part = partitions()
    boot, system = (f"{DISK}p{part[name][0]}" for name in ("boot", "system"))
    build = "" if ARGUMENTS.factory_reset else system_build(system=system)
    if build.isdigit() and int(build) > int(installs.build):
        raise FatalError(
            message=f"the {title()} holds Fire OS build {build}, newer than"
            f" {installs.build}, the one firebreak roots, so nothing was written."
        )
    upgrade = build != installs.build
    if upgrade and not (
        ARGUMENTS.factory_reset or SESSION.stock_seen or SESSION.upgrade_confirmed
    ):
        held = f"Fire OS build {build}" if build else "a /system with no build"
        confirm(
            force=SESSION.no_wait,
            question=f"Write build {installs.build}'s /system?",
            what=f"This {title()} holds {held}. firebreak writes"
            f" build {installs.build}'s /system over it. That keeps its setup and"
            " the rest of /data, but anything added to /system has to be installed"
            " again",
        )
        SESSION.upgrade_confirmed = True
    PROGRESS.steps = PROGRESS.step + ARGUMENTS.factory_reset + upgrade + 3
    fireos = fetch(download=installs.package)
    image = root_adb_boot(fireos=fireos, key=lock_key())
    if ARGUMENTS.factory_reset:
        wipe_userdata()
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        work = pathlib.Path(temporary)
        if upgrade:
            PROGRESS.begin(
                estimate=120, label=f"writing build {installs.build}'s /system"
            )
            slices, want, blocks = system_image(package=installs.package)
            write_system(blocks=blocks, slices=slices, system=system, want=want)
        PROGRESS.begin(estimate=5, label="keeping adb on and blocking updates")
        body = Shell.SYSTEM.value.format(
            fosflags=int(not ramdisk_fosflags(fireos=fireos)),
            hosts=" ".join(UPDATE_HOSTS),
            system=system,
        )
        if not adb_script(body=body, name="system.sh", work=work):
            raise FatalError(message="patching /system failed")
    PROGRESS.begin(estimate=10, label="writing the root adb boot image")
    wrong = write_boot(data=image, target=boot)
    if wrong:
        raise FatalError(
            message=f"the root adb boot image did not verify on the {title()}" + wrong
        )
    PROGRESS.begin(
        estimate=390 if upgrade else 40,
        label=f"waiting for root adb on build {installs.build}",
    )
    run(arguments=["adb", "reboot"])


def still_in_recovery() -> bool:
    deadline = time.monotonic() + 120
    while True:
        state = adb_state()
        if state in {"device", "recovery"}:
            return state == "recovery"
        if time.monotonic() > deadline:
            return True
        time.sleep(5)


def update_hosts_blocked() -> bool:
    said = adb_shell(
        command=f"cat /system/etc/hosts; echo {HOSTS_OK}", timeout=30
    ).split(sep="\n")
    if said[-1:] != [HOSTS_OK]:
        return False
    blocked = {
        words[1]
        for words in (line.split() for line in said)
        if len(words) > 1 and words[0] == "127.0.0.1"
    }
    return blocked >= set(UPDATE_HOSTS)
