from __future__ import annotations

import csv
import dataclasses
import datetime
import hashlib
import io
import lzma
import pathlib
import re
import struct
import tempfile
import zipfile
import zlib

from firebreak.cache import CACHE, digest
from firebreak.formats import vega
from firebreak.formats.android import ota
from firebreak.run.report import labeled
from firebreak.ui import FatalError, show, warn

BL_FIRST = 0xF000
BL_FIRST_MASK = 0xF800
BL_SECOND = 0xD000
BOOT0 = "brhgptpl_"
BOOT0_LK = "brhgptlk_"
BOOT0_PRELOADER = 0x8000
BUILD_TIME = re.compile(rb"\d{8}_\d{6}")
BX_LR = 0x4770
COMMIT = re.compile(rb"[0-9a-fA-F]{7}")
CSV_HEADER = "device,model,build,partition,bytes,sha256"
CSV_LABEL = re.compile(r"Fire OS (\S+) \((?:\w+/)?(\d+)M?\)")
CSV_ORDER = (
    "boot",
    "system",
    "vendor",
    "odm",
    "product",
    "bootloader",
    "bootloader_prod",
    "lk",
    "uboot",
    "uboot_signed",
    "scp",
    "mcupm",
    "spmfw",
    "sspm",
    "cam_vpu1",
    "cam_vpu2",
    "cam_vpu3",
    "logo",
    "vbmeta",
    "tee",
    "tee1",
    "tee2",
    "preloader",
)
DESCRIPTION = re.compile(rb"[0-9a-f]{7}-\d{8}_\d{6}")
DEVICE_SUFFIXES = ("_ftv", "_puffin")
EXTRA_PARTS = ("vendor", "odm", "product")
FIT_END_NODE = 2
FIT_HEADER = struct.Struct(">10I")
FIT_MAGIC = 0xD00DFEED
FIT_PROPERTY = 3
FIT_STAMPED = ("uboot", "tee", "scp", "mcupm")
FIT_STAMP_SIZE = 4
FIT_START = 1
FIT_STOP = 9
INSTRUCTIONS_SEARCHED = 16
LDR_LITERAL = 0x4800
LDR_LITERAL_MASK = 0xF800
LITERAL_SEARCHED = 8
LK_TRAILER = 0x2000
MOVS_R0 = 0x2000
MOVS_R0_MASK = 0xFF00
NEARBY_STRINGS = 3
PC_ADD = 0x4478
PC_ADD_MASK = 0xFFF8
PL_CALL = 1
PL_UPDATE = b"[ANTI-ROLLBACK] Updating PL version"
PROPERTIES = "META-INF/com/amazon/android/target.build.prop"
SPARE = "reserve_"
STRING = re.compile(rb"[\x20-\x7e]{6,}")
SYSTEM_PROPERTIES = "system/build.prop"
TEE_HEADER = b"EET KTM"
TEE_VERSION = slice(0xF, 0x11)
VEGA_MODEL = "<unknown>"
WIDE_PREFIXES = frozenset({0b11101, 0b11110, 0b11111})


@dataclasses.dataclass(frozen=True)
class Image:
    sha256: str
    size: int
    data: bytes = b""


def boot0_names(*, names: frozenset[str]) -> tuple[str, ...]:
    return tuple(sorted(name for name in names if name.startswith((BOOT0, BOOT0_LK))))


def branch_target(*, at: int, first: int, second: int) -> int:
    sign = (first >> 10) & 1
    high = (~((second >> 13) ^ sign) & 1) << 23
    low = (~((second >> 11) ^ sign) & 1) << 22
    offset = high | low | (first & 0x3FF) << 12 | (second & 0x7FF) << 1
    return at + 4 + offset - (sign << 24)


def build_description(*, data: bytes) -> str:
    joined = sorted({found.decode() for found in DESCRIPTION.findall(data)})
    if joined:
        return ", ".join(joined)
    words = STRING.findall(data)
    found = set()
    for index, word in enumerate(words):
        if not BUILD_TIME.fullmatch(word):
            continue
        near = words[max(0, index - NEARBY_STRINGS) : index + NEARBY_STRINGS + 1]
        commits = [each for each in near if COMMIT.fullmatch(each)]
        if commits:
            found.add(f"{commits[0].decode().lower()}-{word.decode()}")
    if found:
        return ", ".join(sorted(found))
    bare = {word.decode() for word in words if BUILD_TIME.fullmatch(word)}
    return ", ".join(sorted(bare)) or "<none>"


def build_properties(*, archive: zipfile.ZipFile) -> dict[str, str]:
    names = frozenset(archive.namelist())
    held = [name for name in (PROPERTIES, SYSTEM_PROPERTIES) if name in names]
    if not held:
        return {}
    text = archive.read(name=held[0]).decode(errors="replace")
    found = {}
    for line in text.splitlines():
        key, equals, value = line.partition("=")
        if equals and not key.lstrip().startswith("#"):
            found[key.strip()] = value.strip()
    return found


def calls(*, data: bytes, start: int) -> list[int]:
    found = []
    at = start
    for _ in range(INSTRUCTIONS_SEARCHED):
        first = halfword(at=at, data=data)
        if first >> 11 not in WIDE_PREFIXES:
            at += 2
            continue
        second = halfword(at=at + 2, data=data)
        if first & BL_FIRST_MASK == BL_FIRST and second & BL_SECOND == BL_SECOND:
            found.append(branch_target(at=at, first=first, second=second))
        at += 4
    return found


def codename(*, name: str) -> str:
    for suffix in DEVICE_SUFFIXES:
        name = name.removesuffix(suffix)
    return name


def csv_label(*, name: str) -> str:
    found = CSV_LABEL.fullmatch(name)
    if found is None:
        return name
    version, build = found.groups()
    if version.startswith("5."):
        return f"Fire OS {version}"
    return f"Fire OS {version[0]} {build}"


def csv_partitions(*, names: frozenset[str]) -> tuple[str, ...]:
    copies = boot0_names(names=names)
    spare = tuple(sorted(name for name in names if name.startswith(SPARE)))
    inside = copies and copies[0].startswith(BOOT0)
    return (
        tuple(
            name
            for name in CSV_ORDER
            if name in names and not (inside and name == "preloader")
        )
        + copies
        + spare
    )


def csv_row(*fields: object) -> str:
    text = io.StringIO()
    csv.writer(text, lineterminator="").writerow(fields)
    return text.getvalue()


def fit_build_time(*, data: bytes) -> str:
    return stamp_time(stamp=fit_stamp(data=data))


def fit_stamp(*, data: bytes) -> int | None:
    if len(data) < FIT_HEADER.size:
        return None
    magic, _, structs, strings, _, _, _, _, size_strings, size_structs = (
        FIT_HEADER.unpack_from(data)
    )
    if magic != FIT_MAGIC:
        return None
    names = data[strings : strings + size_strings]
    at, deep, end = structs, 0, structs + size_structs
    while at < min(end, len(data) - 4):
        tag = int.from_bytes(data[at : at + 4], "big")
        at += 4
        if tag == FIT_START:
            stop = data.find(b"\0", at)
            if stop < 0:
                return None
            at, deep = (stop + 4) & ~3, deep + 1
        elif tag == FIT_END_NODE:
            deep -= 1
        elif tag == FIT_PROPERTY:
            length = int.from_bytes(data[at : at + 4], "big")
            where = int.from_bytes(data[at + 4 : at + 8], "big")
            at += 8
            key = names[where : names.find(b"\0", where)]
            if deep == 1 and key == b"timestamp" and length == FIT_STAMP_SIZE:
                return int.from_bytes(data[at : at + 4], "big")
            at = (at + length + 3) & ~3
        elif tag == FIT_STOP:
            break
    return None


def halfword(*, at: int, data: bytes) -> int:
    return int.from_bytes(data[at : at + 2], "little")


def images(*, archive: zipfile.ZipFile) -> dict[str, Image]:
    names = frozenset(archive.namelist())
    if "payload.bin" in names:
        return payload_images(archive=archive)
    wanted = ota.block_images(names=names)
    members = {
        name: ota.block_member(images=wanted, name=name, names=names) for name in wanted
    }
    missing = sorted(
        [wanted[name][0] for name, member in members.items() if member is None]
        + ["system.transfer.list"] * ("system.transfer.list" not in names)
        + [
            f"{part}.new.dat"
            for part in parts(names=names)
            if not {f"{part}.new.dat", f"{part}.new.dat.br"} & names
        ]
    )
    if missing:
        raise FatalError(message="the OTA has no " + ", ".join(missing))
    found = {}
    spare = {
        name: ota.block_member(images=ota.OPTIONAL_IMAGES, name=name, names=names)
        for name in ota.OPTIONAL_IMAGES
    }
    for name, member in {**members, **spare}.items():
        if member is None:
            continue
        data = archive.read(name=member)
        found[name] = Image(
            data=data, sha256=hashlib.sha256(data).hexdigest(), size=len(data)
        )
    with tempfile.TemporaryDirectory(dir=CACHE) as temporary:
        for part in parts(names=names):
            path = pathlib.Path(temporary) / f"{part}.img"
            ota.write_part(archive=archive, name=part, path=path)
            found[part] = Image(
                sha256=digest(kind="sha256", path=path), size=path.stat().st_size
            )
            path.unlink()
    return found


def literal(*, at: int, data: bytes, register: int) -> int | None:
    for back in range(1, LITERAL_SEARCHED + 1):
        where = at - 2 * back
        if where < 0:
            return None
        half = halfword(at=where, data=data)
        if half & LDR_LITERAL_MASK == LDR_LITERAL and (half >> 8) & 7 == register:
            pool = ((where + 4) & ~3) + (half & 0xFF) * 4
            return int.from_bytes(data[pool : pool + 4], "little")
    return None


def lk_version(*, data: bytes) -> int | None:
    at = data.rfind(b"LK", max(0, len(data) - LK_TRAILER))
    return None if at < 0 else int.from_bytes(data[at + 2 : at + 4], "big")


def parts(*, names: frozenset[str]) -> tuple[str, ...]:
    extra = (
        part
        for part in EXTRA_PARTS
        if names & {f"{part}.transfer.list", f"{part}.new.dat", f"{part}.new.dat.br"}
    )
    return ("system", *extra)


def payload_images(*, archive: zipfile.ZipFile) -> dict[str, Image]:
    found = {}
    with archive.open(name="payload.bin") as payload:
        manifest = ota.read_manifest(payload=payload)
        names = frozenset(manifest.partitions)
        tees = tee_names(names=names)
        boot0 = boot0_names(names=names)
        wanted = payload_wanted(copies=boot0, names=names)
        if boot0 or "uboot" in names:
            needed = {"boot", "system"}
            if "preloader" in names or (boot0 and boot0[0].startswith(BOOT0)):
                needed.add("lk")
            missing = sorted(needed - names)
            if missing:
                raise FatalError(message="the OTA has no " + ", ".join(missing))
        for name in (*wanted, *tees):
            partition = manifest.partitions.get(name)
            if partition is None:
                raise FatalError(message=f"the OTA has no {name} image")
            want = ota.blob(value=partition.info[ota.InfoField.HASH]).hex()
            data = b""
            if name not in {"boot", "system"}:
                data = bytes(
                    ota.image_bytes(
                        manifest=manifest,
                        name=name,
                        partition=partition,
                        payload=payload,
                    )
                )
                if hashlib.sha256(data).hexdigest() != want:
                    raise FatalError(message=name + " does not match the manifest")
            found[name] = Image(
                data=data,
                sha256=want,
                size=ota.number(value=partition.info[ota.InfoField.SIZE]),
            )
        if boot0 and boot0[0].startswith(BOOT0):
            inner = found[boot0[0]].data[BOOT0_PRELOADER:]
            if not inner:
                raise FatalError(
                    message=f"{boot0[0]} holds no preloader at {BOOT0_PRELOADER:#x}"
                )
            found["preloader"] = Image(
                data=inner,
                sha256=hashlib.sha256(inner).hexdigest(),
                size=len(inner),
            )
    return found


def payload_wanted(
    *, copies: tuple[str, ...], names: frozenset[str]
) -> tuple[str, ...]:
    if not copies and "uboot" not in names:
        return tuple(name for name in ota.IMAGES if name != "tee")
    held = tuple(
        name for name in CSV_ORDER if name in names and name not in set(ota.TEE_NAMES)
    )
    spare = tuple(sorted(name for name in names if name.startswith(SPARE)))
    return (*held, *copies, *spare)


def pl_version(*, data: bytes) -> int | None:
    text = data.find(PL_UPDATE)
    if text < 0:
        return None
    for at in range(0, len(data) - 1, 2):
        half = halfword(at=at, data=data)
        if half & PC_ADD_MASK != PC_ADD:
            continue
        base = literal(at=at, data=data, register=half & 7)
        if base is None or (base + at + 4) & 0xFFFFFFFF != text:
            continue
        called = calls(data=data, start=at + 2)
        if len(called) <= PL_CALL or not 0 <= called[PL_CALL] <= len(data) - 4:
            continue
        target = called[PL_CALL]
        first = halfword(at=target, data=data)
        if (
            first & MOVS_R0_MASK == MOVS_R0
            and halfword(at=target + 2, data=data) == BX_LR
        ):
            return first & 0xFF
    return None


def stamp_time(*, stamp: int | None) -> str:
    if stamp is None:
        return "<none>"
    try:
        when = datetime.datetime.fromtimestamp(stamp, datetime.UTC)
    except (OSError, OverflowError, ValueError) as error:
        raise FatalError(message=f"has an unreadable build time: {error}") from error
    return when.strftime("%Y%m%d_%H%M%S")


def survey(*, update: pathlib.Path) -> None:
    if vega.is_swu(update=update):
        vega_survey(update=update)
        return
    try:
        archive = zipfile.ZipFile(file=update)
    except (OSError, zipfile.BadZipFile) as error:
        raise FatalError(message=f"not an OTA zip: {error}") from error
    with archive:
        properties = build_properties(archive=archive)
        try:
            found = images(archive=archive)
        except (
            EOFError,
            KeyError,
            OSError,
            ValueError,
            lzma.LZMAError,
            struct.error,
            zipfile.BadZipFile,
            zlib.error,
        ) as error:
            raise FatalError(message=f"could not be read: {error!r}") from error
    tees = tee_names(names=frozenset(found))
    tee = found.get(tees[0])
    show(text=labeled(label="OTA", value=update.name))
    name = properties.get("ro.build.version.name", "<unnamed>")
    device = codename(name=properties.get("ro.product.device", "<unknown>"))
    model = properties.get("ro.product.model", "<unknown>")
    show(text=labeled(label="build", value=name))
    show(text=labeled(label="device", value=device))
    show(text=labeled(label="model", value=model))
    if "preloader" in found:
        show(
            text=labeled(
                label="lk_build_desc", value=build_description(data=found["lk"].data)
            )
        )
        show(
            text=labeled(
                label="pl_build_desc",
                value=build_description(data=found["preloader"].data),
            )
        )
        show(
            text=labeled(
                label="anti-rollback",
                value=", ".join(
                    f"{label} {version_text(version=version)}"
                    for label, version in (
                        ("PL", pl_version(data=found["preloader"].data)),
                        ("TEE", None if tee is None else tee_version(data=tee.data)),
                        ("LK", lk_version(data=found["lk"].data)),
                    )
                ),
            )
        )
    else:
        for stamped in FIT_STAMPED:
            held = tees[0] if stamped == "tee" else stamped
            if held in found:
                show(
                    text=labeled(
                        label=stamped + "_build_time",
                        value=fit_build_time(data=found[held].data),
                    )
                )
    if tee is not None:
        tee_md5 = hashlib.md5(tee.data, usedforsecurity=False).hexdigest()
        show(
            text=labeled(
                label="TEE",
                value=f"{tee.size} bytes, md5 {tee_md5}, sha256 {tee.sha256}",
            )
        )
        if any(found[name].sha256 != tee.sha256 for name in tees[1:]):
            warn(text=f"{', '.join(tees)} do not hold the same image")
    show(text="\n" + CSV_HEADER)
    label = csv_label(name=name)
    for partition in csv_partitions(names=frozenset(found)):
        image = found[partition]
        show(text=csv_row(device, model, label, partition, image.size, image.sha256))


def survey_all(*, paths: list[pathlib.Path]) -> None:
    failed = []
    for index, path in enumerate(paths):
        if index:
            show(text="")
        try:
            survey(update=path)
        except FatalError as error:
            warn(text=f"{path.name}: {error.message}")
            failed.append(path.name)
    if failed:
        raise FatalError(message="could not survey " + ", ".join(failed))


def tee_names(*, names: frozenset[str]) -> tuple[str, ...]:
    return tuple(name for name in ota.TEE_NAMES if name in names) or ("tee",)


def tee_version(*, data: bytes) -> int | None:
    at = data.find(TEE_HEADER)
    if at < 0:
        return None
    return int.from_bytes(data[at + TEE_VERSION.start : at + TEE_VERSION.stop], "big")


def vega_survey(*, update: pathlib.Path) -> None:
    manifest, sizes = vega.read(update=update)
    missing = sorted(
        image.filename for image in manifest.images if image.filename not in sizes
    )
    if missing:
        raise FatalError(message="the .swu has no " + ", ".join(missing))
    carried = (vega.DESCRIPTION, vega.SIGNATURE)
    undescribed = sorted(
        name for name in sizes if name not in carried and name not in manifest.files
    )
    if undescribed:
        raise FatalError(message="the .swu does not describe " + ", ".join(undescribed))
    build = manifest.version or "<unknown>"
    when = stamp_time(stamp=manifest.stamp)
    show(text=labeled(label="OTA", value=update.name))
    show(text=labeled(label="build", value=build))
    show(text=labeled(label="build_time", value=when))
    show(text=labeled(label="device", value=manifest.device))
    show(text="\n" + CSV_HEADER)
    for image in manifest.images:
        show(
            text=csv_row(
                manifest.device,
                VEGA_MODEL,
                f"Vega {build}",
                image.partition,
                sizes[image.filename],
                image.sha256,
            )
        )


def version_text(*, version: int | None) -> str:
    return "<not found>" if version is None else f"0x{version:04x}"
