from __future__ import annotations

import bz2
import dataclasses
import enum
import io
import lzma
import struct
import zipfile
import zlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pathlib
    from collections.abc import Generator, Iterator
    from typing import IO

try:
    import brotli
except ImportError:
    brotli = None

from firebreak.cache import digest
from firebreak.ui import FatalError, passed

BLOCK_IMAGES = {
    "boot": ("boot.img",),
    "lk": ("images/lk.bin", "images/lk.img"),
    "preloader": ("images/preloader.img", "images/preloader.bin"),
    "tee": ("images/tz.img", "images/tee.img"),
}
BOOTLOADER_IMAGES = {
    "boot": ("boot.img",),
    "bootloader": ("images/bootloader",),
    "bootloader_prod": ("images/bootloader_prod",),
}
BROTLI_CHUNK = 1 << 16
BROTLI_DAMAGED = "the OTA's brotli data is damaged"
BROTLI_MISSING = (
    "the OTA is brotli-compressed, which needs a package firebreak does not "
    "install by default: run it as uvx 'firebreak[brotli]@latest', or "
    "pip install 'firebreak[brotli]'"
)
BROTLI_SHORT = "the OTA's brotli data ends early"
CHUNK = 1 << 20
IMAGES = ("preloader", "lk", "tee", "boot", "system")
LABEL_WIDTH = max(map(len, IMAGES))
OPTIONAL_IMAGES = {
    "cam_vpu1": ("images/cam_vpu1.img",),
    "cam_vpu2": ("images/cam_vpu2.img",),
    "cam_vpu3": ("images/cam_vpu3.img",),
    "logo": ("images/logo.img",),
    "spmfw": ("images/spmfw.img",),
    "sspm": ("images/sspm.img",),
    "uboot_signed": ("images/u-boot.bin.signed",),
    "vbmeta": ("vbmeta.img",),
}
OUT_OF_ORDER = "is not in block order, so it cannot be read in one pass"
PAYLOAD_VERSION = 2
TEE_NAMES = ("tee", "tee1", "tee2")
TRANSFER_FIELDS = 2
UBOOT_IMAGES = {
    "boot": ("boot.img",),
    "uboot": ("images/u-boot.bin",),
}
VARINT_MORE = 0x80


@dataclasses.dataclass(frozen=True)
class BlockRange:
    end: int
    start: int


class Brotli(io.RawIOBase):
    @staticmethod
    def readable() -> bool:
        return True

    def __init__(self, *, stream: IO[bytes]) -> None:
        self.held = bytearray()
        self.stream = stream
        if brotli is None:
            raise FatalError(message=BROTLI_MISSING)
        self.state = brotli.Decompressor()

    def close(self) -> None:
        self.stream.close()
        super().close()

    def read(self, size: int = -1) -> bytes:
        while size < 0 or len(self.held) < size:
            chunk = self.stream.read(BROTLI_CHUNK)
            if not chunk:
                if not self.state.is_finished():
                    raise FatalError(message=BROTLI_SHORT)
                break
            try:
                self.held += self.state.process(chunk)
            except brotli.error as error:
                raise FatalError(message=f"{BROTLI_DAMAGED}: {error}") from error
        end = len(self.held) if size < 0 else size
        taken = bytes(self.held[:end])
        del self.held[:end]
        return taken


class ExtentField(enum.IntEnum):
    START_BLOCK = 1
    NUM_BLOCKS = 2


class InfoField(enum.IntEnum):
    SIZE = 1
    HASH = 2


@dataclasses.dataclass(frozen=True)
class Manifest:
    block_size: int
    data_start: int
    partitions: dict[str, PayloadPartition]


class ManifestField(enum.IntEnum):
    BLOCK_SIZE = 3
    PARTITIONS = 13


@dataclasses.dataclass(frozen=True)
class Operation:
    data_length: int
    data_offset: int
    extents: list[tuple[int, int]]
    kind: int


class OperationField(enum.IntEnum):
    TYPE = 1
    DATA_OFFSET = 2
    DATA_LENGTH = 3
    DST_EXTENTS = 6


class OperationType(enum.IntEnum):
    REPLACE = 0
    REPLACE_BZ = 1
    REPLACE_XZ = 8


class PartitionField(enum.IntEnum):
    NAME = 1
    NEW_INFO = 7
    OPERATIONS = 8


@dataclasses.dataclass(frozen=True)
class PayloadPartition:
    info: dict[int, int | bytes]
    operations: list[bytes]


@dataclasses.dataclass(frozen=True)
class TransferCommand:
    ranges: list[BlockRange]
    verb: str


@dataclasses.dataclass(frozen=True)
class TransferList:
    commands: list[TransferCommand]
    size: int


class WireType(enum.IntEnum):
    VARINT = 0
    FIXED64 = 1
    LEN = 2
    FIXED32 = 5


def archive_chunks(*, archive: zipfile.ZipFile, name: str) -> Iterator[bytes]:
    if "payload.bin" in archive.namelist():
        yield from payload_chunks(archive=archive, name=name)
    elif name == "system":
        yield from transfer_chunks(archive=archive, name=name)
    else:
        yield member_bytes(archive=archive, name=name)


def blob(*, value: int | bytes) -> bytes:
    if isinstance(value, int):
        raise FatalError(message="the OTA's manifest has a number where it needs bytes")
    return value


def block_images(*, names: frozenset[str]) -> dict[str, tuple[str, ...]]:
    held = block_member(images=BOOTLOADER_IMAGES, name="bootloader", names=names)
    lk = block_member(images=BLOCK_IMAGES, name="lk", names=names)
    uboot = block_member(images=UBOOT_IMAGES, name="uboot", names=names)
    if lk is None and held is not None:
        return BOOTLOADER_IMAGES
    if lk is None and uboot is not None:
        return UBOOT_IMAGES
    return BLOCK_IMAGES


def block_member(
    *, images: dict[str, tuple[str, ...]], name: str, names: frozenset[str]
) -> str | None:
    for member in images[name]:
        if member in names:
            return member
    return None


def by_start(*, ranges: list[BlockRange]) -> list[BlockRange]:
    return sorted(ranges, key=lambda block_range: block_range.start)


def decompress(*, data: bytes, kind: int, name: str) -> bytes:
    if kind == OperationType.REPLACE:
        return data
    if kind == OperationType.REPLACE_BZ:
        return bz2.decompress(data=data)
    if kind == OperationType.REPLACE_XZ:
        return lzma.decompress(data=data)
    raise FatalError(message=f"{name} has op type {kind}")


def extract(
    *, update: pathlib.Path, wanted: tuple[str, ...] = IMAGES, work: pathlib.Path
) -> None:
    with zipfile.ZipFile(file=update) as archive:
        if "payload.bin" in archive.namelist():
            extract_payload(archive=archive, wanted=wanted, work=work)
        else:
            extract_blocks(archive=archive, wanted=wanted, work=work)


def extract_blocks(
    *, archive: zipfile.ZipFile, wanted: tuple[str, ...], work: pathlib.Path
) -> None:
    names = frozenset(archive.namelist())
    for name in BLOCK_IMAGES:
        if name not in wanted:
            continue
        member = block_member(images=BLOCK_IMAGES, name=name, names=names)
        if member is None:
            raise FatalError(message=f"the OTA has no {name} image")
        data = archive.read(name=member)
        if name != "preloader":
            data += bytes(-len(data) % 4096)
        (work / (name + ".img")).write_bytes(data=data)
        passed(message=f"{name:>{LABEL_WIDTH}} taken from the OTA")
    if "system" not in wanted:
        return
    path, sidecar = work / "system.img", work / "system.img.sha256"
    if (
        path.is_file()
        and sidecar.is_file()
        and sidecar.read_text() == digest(kind="sha256", path=path)
    ):
        passed(message=f"{'system':>{LABEL_WIDTH}} kept from the last run")
        return
    part = work / "system.img.part"
    write_part(archive=archive, name="system", path=part)
    part.replace(target=path)
    sidecar.write_text(data=digest(kind="sha256", path=path))
    passed(message=f"{'system':>{LABEL_WIDTH}} built from the transfer list")


def extract_payload(
    *, archive: zipfile.ZipFile, wanted: tuple[str, ...], work: pathlib.Path
) -> None:
    with archive.open(name="payload.bin") as payload:
        manifest = read_manifest(payload=payload)
        for name in wanted:
            held = named_partition(names=frozenset(manifest.partitions), wanted=name)
            if held is None:
                raise FatalError(message=f"the OTA has no {name} image")
            partition = manifest.partitions[held]
            want = blob(value=partition.info[InfoField.HASH]).hex()
            path = work / (name + ".img")
            if not path.is_file() or digest(kind="sha256", path=path) != want:
                path.write_bytes(
                    data=image_bytes(
                        manifest=manifest,
                        name=held,
                        partition=partition,
                        payload=payload,
                    )
                )
                if digest(kind="sha256", path=path) != want:
                    raise FatalError(message=held + " does not match the manifest")
            passed(message=f"{held:>{LABEL_WIDTH}} matches the manifest")


def field_values(*, message: bytes) -> dict[int, int | bytes]:
    return {field: value for field, _, value in fields(message=message)}


def fields(*, message: bytes) -> Iterator[tuple[int, int, int | bytes]]:
    index = 0
    while index < len(message):
        key, index = varint(data=message, index=index)
        field_number, wire_type = key >> 3, key & 7
        if wire_type == WireType.VARINT:
            value, index = varint(data=message, index=index)
        elif wire_type == WireType.LEN:
            length, index = varint(data=message, index=index)
            value = message[index : index + length]
            index += length
        elif wire_type == WireType.FIXED64:
            value = message[index : index + 8]
            index += 8
        elif wire_type == WireType.FIXED32:
            value = message[index : index + 4]
            index += 4
        else:
            raise FatalError(message=f"the OTA's manifest has wire type {wire_type}")
        if index > len(message):
            raise FatalError(message="the OTA's manifest ends inside a field")
        yield field_number, wire_type, value


def image_bytes(
    *, manifest: Manifest, name: str, partition: PayloadPartition, payload: IO[bytes]
) -> bytearray:
    size = number(value=partition.info[InfoField.SIZE])
    image = bytearray(size)
    for message in partition.operations:
        operation = payload_operation(message=message)
        payload.seek(manifest.data_start + operation.data_offset)
        data = decompress(
            data=payload.read(operation.data_length), kind=operation.kind, name=name
        )
        position = 0
        for start_block, block_count in operation.extents:
            length = block_count * manifest.block_size
            offset = start_block * manifest.block_size
            image[offset : offset + length] = data[position : position + length]
            position += length
    del image[size:]
    return image


def image_chunks(*, name: str, update: pathlib.Path) -> Generator[bytes]:
    try:
        with zipfile.ZipFile(file=update) as archive:
            yield from archive_chunks(archive=archive, name=name)
    except (
        EOFError,
        KeyError,
        OSError,
        UnicodeDecodeError,
        lzma.LZMAError,
        struct.error,
        zipfile.BadZipFile,
        zlib.error,
    ) as error:
        raise FatalError(
            message=f"the {name} image of {update.name} cannot be read ({error!r})"
        ) from error


def member_bytes(*, archive: zipfile.ZipFile, name: str) -> bytes:
    member = (
        block_member(
            images=BLOCK_IMAGES, name=name, names=frozenset(archive.namelist())
        )
        if name in BLOCK_IMAGES
        else None
    )
    if member is None:
        raise FatalError(message=f"the OTA has no {name} image")
    data = archive.read(name=member)
    return data if name == "preloader" else data + bytes(-len(data) % 4096)


def named_partition(*, names: frozenset[str], wanted: str) -> str | None:
    if wanted in names:
        return wanted
    if wanted not in TEE_NAMES:
        return None
    return next((name for name in TEE_NAMES if name in names), None)


def new_data(*, archive: zipfile.ZipFile, name: str) -> tuple[IO[bytes], str]:
    names = frozenset(archive.namelist())
    plain, packed = f"{name}.new.dat", f"{name}.new.dat.br"
    if plain in names:
        return archive.open(name=plain), plain
    if packed not in names:
        raise FatalError(message=f"the OTA has no {plain}")
    return Brotli(stream=archive.open(name=packed)), packed


def number(*, value: int | bytes) -> int:
    if isinstance(value, bytes):
        raise FatalError(message="the OTA's manifest has bytes where it needs a number")
    return value


def payload_chunks(*, archive: zipfile.ZipFile, name: str) -> Generator[bytes]:
    with archive.open(name="payload.bin") as payload:
        manifest = read_manifest(payload=payload)
        held = named_partition(names=frozenset(manifest.partitions), wanted=name)
        if held is None:
            raise FatalError(message=f"the OTA has no {name} image")
        partition = manifest.partitions[held]
        size = number(value=partition.info[InfoField.SIZE])
        written = 0
        for message in partition.operations:
            operation = payload_operation(message=message)
            payload.seek(manifest.data_start + operation.data_offset)
            data = decompress(
                data=payload.read(operation.data_length), kind=operation.kind, name=held
            )
            position = 0
            for start_block, block_count in operation.extents:
                offset = start_block * manifest.block_size
                length = block_count * manifest.block_size
                if offset < written:
                    raise FatalError(message=f"the OTA's {held} image {OUT_OF_ORDER}")
                yield from zeros(length=min(offset, size) - written)
                piece = data[position : position + min(length, size - offset)]
                if piece:
                    yield piece
                written = max(written, min(offset, size) + len(piece))
                position += length
        yield from zeros(length=size - written)


def payload_operation(*, message: bytes) -> Operation:
    values, extents = {}, []
    for field, _, value in fields(message=message):
        if field == OperationField.DST_EXTENTS:
            extent = field_values(message=blob(value=value))
            extents.append((
                number(value=extent.get(ExtentField.START_BLOCK, 0)),
                number(value=extent[ExtentField.NUM_BLOCKS]),
            ))
        else:
            values[field] = value
    return Operation(
        data_length=number(value=values.get(OperationField.DATA_LENGTH, 0)),
        data_offset=number(value=values.get(OperationField.DATA_OFFSET, 0)),
        extents=extents,
        kind=number(value=values[OperationField.TYPE]),
    )


def payload_partition(*, message: bytes) -> tuple[str, PayloadPartition]:
    details, operations = {}, []
    for field, _, value in fields(message=message):
        if field == PartitionField.OPERATIONS:
            operations.append(blob(value=value))
        else:
            details[field] = value
    return blob(value=details[PartitionField.NAME]).decode(), PayloadPartition(
        info=field_values(message=blob(value=details[PartitionField.NEW_INFO])),
        operations=operations,
    )


def read_manifest(*, payload: IO[bytes]) -> Manifest:
    header = payload.read(24)
    if header[:4] != b"CrAU" or struct.unpack(">Q", header[4:12])[0] != PAYLOAD_VERSION:
        raise FatalError(
            message="the OTA's payload.bin is not a version 2 update payload"
        )
    manifest_size, signature_size = struct.unpack(">QI", header[12:24])
    block_size = 4096
    partitions = {}
    for field, _, value in fields(message=payload.read(manifest_size)):
        if field == ManifestField.BLOCK_SIZE:
            block_size = number(value=value)
        elif field == ManifestField.PARTITIONS:
            name, partition = payload_partition(message=blob(value=value))
            partitions[name] = partition
    return Manifest(
        block_size=block_size,
        data_start=24 + manifest_size + signature_size,
        partitions=partitions,
    )


def transfer_chunks(*, archive: zipfile.ZipFile, name: str) -> Generator[bytes]:
    transfers = transfer_list(text=archive.read(name=f"{name}.transfer.list").decode())
    data, member = new_data(archive=archive, name=name)
    written = 0
    with data:
        for command in transfers.commands:
            if command.verb != "new":
                continue
            for block_range in command.ranges:
                if block_range.start < written:
                    raise FatalError(message=f"the OTA's {member} {OUT_OF_ORDER}")
                yield from zeros(length=block_range.start - written)
                for offset in range(block_range.start, block_range.end, CHUNK):
                    length = min(CHUNK, block_range.end - offset)
                    chunk = data.read(length)
                    if len(chunk) != length:
                        raise FatalError(message=f"the OTA's {member} is short")
                    yield chunk
                written = block_range.end
        if data.read(1):
            raise FatalError(message=f"the OTA's {member} outlasts its transfer list")
    yield from zeros(length=transfers.size - written)


def transfer_command(*, words: list[str]) -> TransferCommand:
    numbers = words[1].split(sep=",") if len(words) == TRANSFER_FIELDS else []
    if words[0] not in {"erase", "new", "zero"} or not all(
        number.isdigit() for number in numbers
    ):
        raise FatalError(message=f"the OTA's transfer list has a {words[0]!r} command")
    bounds = [int(number) * 4096 for number in numbers[1:]]
    if not numbers or int(numbers[0]) != len(bounds) or len(bounds) % 2:
        raise FatalError(
            message=f"the OTA's transfer list has a {words[0]!r} command whose"
            " block numbers do not pair into ranges"
        )
    ranges = [
        BlockRange(end=end, start=start)
        for start, end in zip(bounds[::2], bounds[1::2], strict=True)
    ]
    if any(block_range.start >= block_range.end for block_range in ranges):
        raise FatalError(
            message="the OTA's transfer list has an empty or reversed range"
        )
    return TransferCommand(ranges=ranges, verb=words[0])


def transfer_list(*, text: str) -> TransferList:
    lines = text.split(sep="\n")
    if lines[0] not in {"3", "4"}:
        raise FatalError(message=f"the OTA's transfer list is version {lines[0]}")
    commands = [
        transfer_command(words=words)
        for words in (line.split() for line in lines[4:])
        if words
    ]
    size = 0
    for block_range in by_start(
        ranges=[block_range for command in commands for block_range in command.ranges]
    ):
        if block_range.start > size:
            raise FatalError(message="the OTA's transfer list leaves a gap")
        size = max(size, block_range.end)
    if not size:
        raise FatalError(message="the OTA's transfer list writes nothing")
    written = 0
    for block_range in by_start(
        ranges=[
            block_range
            for command in commands
            if command.verb != "erase"
            for block_range in command.ranges
        ]
    ):
        if block_range.start < written:
            raise FatalError(message="the OTA's transfer list writes a block twice")
        written = block_range.end
    return TransferList(commands=commands, size=size)


def varint(*, data: bytes, index: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        if index >= len(data):
            raise FatalError(message="the OTA's manifest ends inside a number")
        byte = data[index]
        index += 1
        result |= (byte & 0x7F) << shift
        shift += 7
        if byte < VARINT_MORE:
            return result, index


def write_part(*, archive: zipfile.ZipFile, name: str, path: pathlib.Path) -> None:
    transfers = transfer_list(text=archive.read(name=f"{name}.transfer.list").decode())
    data, member = new_data(archive=archive, name=name)
    with path.open(mode="wb") as image, data:
        image.truncate(transfers.size)
        for command in transfers.commands:
            if command.verb != "new":
                continue
            for block_range in command.ranges:
                image.seek(block_range.start)
                for offset in range(block_range.start, block_range.end, 1 << 20):
                    length = min(1 << 20, block_range.end - offset)
                    chunk = data.read(length)
                    if len(chunk) != length:
                        raise FatalError(message=f"the OTA's {member} is short")
                    image.write(chunk)
        if data.read(1):
            raise FatalError(message=f"the OTA's {member} outlasts its transfer list")


def zeros(*, length: int) -> Iterator[bytes]:
    for offset in range(0, length, CHUNK):
        yield bytes(min(CHUNK, length - offset))
