from __future__ import annotations

import bz2
import hashlib
import lzma
import struct
import zipfile
from typing import TYPE_CHECKING

import pytest

from firebreak.formats.android import ota
from firebreak.ui import FatalError

if TYPE_CHECKING:
    import pathlib

BLOCK = 4096

KINDS = {
    "lk": ota.OperationType.REPLACE_BZ,
    "tee": ota.OperationType.REPLACE_XZ,
}
try:
    import brotli
except ImportError:
    brotli = None

NEEDS_BROTLI = pytest.mark.skipif(brotli is None, reason="brotli is not installed")


def block_ota(
    *,
    new_data: bytes,
    packed: bool = False,
    path: pathlib.Path,
    preloader: str | None = "images/preloader.img",
    transfer: str,
) -> pathlib.Path:
    members = {
        candidates[0]: image(name=name, size=1000)
        for name, candidates in ota.BLOCK_IMAGES.items()
        if name != "preloader"
    }
    if preloader is not None:
        members[preloader] = image(name="preloader", size=1000)
    return write_ota(
        members={
            **members,
            ("system.new.dat.br" if packed else "system.new.dat"): (
                brotli.compress(new_data) if packed else new_data
            ),
            "system.transfer.list": transfer.encode(),
        },
        path=path,
    )


def extent(*, blocks: int, start: int) -> bytes:
    head = number(field=ota.ExtentField.START_BLOCK, value=start) if start else b""
    return nested(
        body=head + number(field=ota.ExtentField.NUM_BLOCKS, value=blocks),
        field=ota.OperationField.DST_EXTENTS,
    )


def image(*, name: str, size: int) -> bytes:
    seed = hashlib.sha256(name.encode()).digest()
    return (seed * (size // len(seed) + 1))[:size]


IMAGES = {
    "boot": image(name="boot", size=BLOCK + 1),
    "lk": image(name="lk", size=2 * BLOCK),
    "preloader": image(name="preloader", size=5000),
    "system": image(name="system", size=3 * BLOCK),
    "tee": image(name="tee", size=3000),
}


def nested(*, body: bytes, field: int) -> bytes:
    return varint(value=field << 3 | 2) + varint(value=len(body)) + body


def number(*, field: int, value: int) -> bytes:
    return varint(value=field << 3) + varint(value=value)


def payload(  # ruff: ignore[too-many-arguments]
    *,
    block_size: int = BLOCK,
    images: dict[str, bytes],
    kinds: dict[str, int],
    omit_block_size: bool = False,
    short: str = "",
    signature: int = 263,
    stale: str = "",
    version: int = 2,
) -> bytes:
    manifest = (
        b""
        if omit_block_size
        else number(field=ota.ManifestField.BLOCK_SIZE, value=block_size)
    )
    data = b""
    for name, body in images.items():
        padded = body.ljust(-(-len(body) // block_size) * block_size, b"\0")
        kind = kinds.get(name, ota.OperationType.REPLACE)
        blob = {
            ota.OperationType.REPLACE_BZ: bz2.compress,
            ota.OperationType.REPLACE_XZ: lzma.compress,
        }.get(kind, lambda *, data: data)(data=padded)
        blocks = len(padded) // block_size
        if name == "system":
            extents = extent(blocks=1, start=blocks - 1) + extent(
                blocks=blocks - 1, start=0
            )
            blob = padded[-block_size:] + padded[:-block_size]
        else:
            extents = extent(blocks=blocks, start=0)
        if name == short:
            blob = blob[:-block_size]
        offset = (
            number(field=ota.OperationField.DATA_OFFSET, value=len(data))
            if data
            else b""
        )
        operation = (
            number(field=ota.OperationField.TYPE, value=kind)
            + offset
            + number(field=ota.OperationField.DATA_LENGTH, value=len(blob))
            + extents
        )
        info = number(field=ota.InfoField.SIZE, value=len(body)) + nested(
            body=hashlib.sha256(body + b"x" * (name == stale)).digest(),
            field=ota.InfoField.HASH,
        )
        manifest += nested(
            body=nested(body=name.encode(), field=ota.PartitionField.NAME)
            + nested(body=info, field=ota.PartitionField.NEW_INFO)
            + nested(body=operation, field=ota.PartitionField.OPERATIONS),
            field=ota.ManifestField.PARTITIONS,
        )
        data += blob
    head = b"CrAU" + struct.pack(">QQI", version, len(manifest), signature)
    return head + manifest + bytes(signature) + data


@NEEDS_BROTLI
def test_a_brotli_member_that_ends_early(*, tmp_path: pathlib.Path) -> None:
    update = write_ota(
        members={"system.new.dat.br": brotli.compress(bytes(BLOCK))[:-4]},
        path=tmp_path / "ota.zip",
    )
    with zipfile.ZipFile(file=update) as archive:
        reader, _ = ota.new_data(archive=archive, name="system")
        with pytest.raises(expected_exception=FatalError, match="ends early"), reader:
            reader.read(BLOCK)


@NEEDS_BROTLI
def test_a_brotli_member_with_trailing_bytes(*, tmp_path: pathlib.Path) -> None:
    update = write_ota(
        members={"system.new.dat.br": brotli.compress(bytes(BLOCK)) + b"junk"},
        path=tmp_path / "ota.zip",
    )
    with zipfile.ZipFile(file=update) as archive:
        reader, _ = ota.new_data(archive=archive, name="system")
        with pytest.raises(expected_exception=FatalError, match="is damaged"), reader:
            reader.read(BLOCK + 1)


@NEEDS_BROTLI
def test_a_brotli_reader_reads_to_the_end(*, tmp_path: pathlib.Path) -> None:
    body = bytes(range(256)) * 8
    update = write_ota(
        members={"system.new.dat.br": brotli.compress(body)},
        path=tmp_path / "ota.zip",
    )
    with zipfile.ZipFile(file=update) as archive:
        reader, _ = ota.new_data(archive=archive, name="system")
        with reader:
            assert reader.readable()
            assert reader.read() == body
        assert reader.closed


def test_an_ota_that_needs_brotli_without_it(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    update = write_ota(
        members={
            "boot.img": image(name="boot", size=1000),
            "images/lk.bin": image(name="lk", size=1000),
            "images/preloader.img": image(name="preloader", size=1000),
            "images/tz.img": image(name="tee", size=1000),
            "system.new.dat.br": b"not brotli at all",
            "system.transfer.list": b"4\n2\n0\n0\nnew 2,0,2\n",
        },
        path=tmp_path / "ota.zip",
    )
    monkeypatch.setattr(name="brotli", target=ota, value=None)
    with pytest.raises(expected_exception=FatalError, match="pip install"):
        ota.extract(update=update, work=tmp_path)


def test_an_ota_with_no_system_data(*, tmp_path: pathlib.Path) -> None:
    update = write_ota(
        members={"system.transfer.list": b"4\n0\n0\n0\n"}, path=tmp_path / "ota.zip"
    )
    with (
        zipfile.ZipFile(file=update) as archive,
        pytest.raises(expected_exception=FatalError, match=r"no system\.new\.dat"),
    ):
        ota.new_data(archive=archive, name="system")


def test_blob_and_number_check_the_wire_type() -> None:
    assert ota.blob(value=b"x") == b"x"
    assert ota.number(value=7) == 7
    with pytest.raises(
        expected_exception=FatalError, match="has a number where it needs bytes"
    ):
        ota.blob(value=7)
    with pytest.raises(
        expected_exception=FatalError, match="has bytes where it needs a number"
    ):
        ota.number(value=b"x")


def test_block_images_takes_the_bootloader_set_only_without_an_lk() -> None:
    bootloader = frozenset({"boot.img", "images/bootloader", "images/bootloader_prod"})
    assert ota.block_images(names=bootloader) is ota.BOOTLOADER_IMAGES
    assert ota.block_images(names=frozenset({"boot.img"})) is ota.BLOCK_IMAGES
    both = bootloader | {"images/lk.bin"}
    assert ota.block_images(names=both) is ota.BLOCK_IMAGES


def test_block_images_takes_the_uboot_set_only_without_an_lk() -> None:
    uboot = frozenset({"boot.img", "images/u-boot.bin", "images/u-boot.bin.signed"})
    assert ota.block_images(names=uboot) is ota.UBOOT_IMAGES
    assert ota.block_images(names=uboot | {"images/lk.bin"}) is ota.BLOCK_IMAGES
    held = uboot | {"images/bootloader", "images/bootloader_prod"}
    assert ota.block_images(names=held) is ota.BOOTLOADER_IMAGES


def test_extract(*, capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path) -> None:
    update = write_ota(
        members={"payload.bin": payload(images=IMAGES, kinds=KINDS)},
        path=tmp_path / "ota.zip",
    )
    ota.extract(update=update, work=tmp_path)
    for name, body in IMAGES.items():
        assert (tmp_path / f"{name}.img").read_bytes() == body
    assert capsys.readouterr().out.count("matches the manifest") == 5
    (tmp_path / "boot.img").write_bytes(data=b"stale")
    ota.extract(update=update, work=tmp_path)
    assert (tmp_path / "boot.img").read_bytes() == IMAGES["boot"]


def test_extract_blocks(
    *, capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path
) -> None:
    new_data = image(name="a", size=BLOCK) + image(name="b", size=2 * BLOCK)
    transfer = "4\n6\n0\n0\nerase 2,0,6\nnew 2,4,6\nnew 2,0,1\nzero 2,1,4\n"
    ota.extract(
        update=block_ota(
            new_data=new_data, path=tmp_path / "ota.zip", transfer=transfer
        ),
        work=tmp_path,
    )
    for name in ota.BLOCK_IMAGES:
        want = image(name=name, size=1000)
        if name != "preloader":
            want += bytes(BLOCK - 1000)
        assert (tmp_path / f"{name}.img").read_bytes() == want
    system = (tmp_path / "system.img").read_bytes()
    assert len(system) == 6 * BLOCK
    assert system[4 * BLOCK :] == new_data[: 2 * BLOCK]
    assert system[:BLOCK] == new_data[2 * BLOCK :]
    assert system[BLOCK : 4 * BLOCK] == bytes(3 * BLOCK)
    assert "system built from the transfer list" in capsys.readouterr().out


@pytest.mark.parametrize(
    argnames=("new_data", "message"),
    argvalues=[
        (bytes(BLOCK), "system.new.dat is short"),
        (bytes(3 * BLOCK), "system.new.dat outlasts its transfer list"),
    ],
)
def test_extract_blocks_checks_the_data(
    *, message: str, new_data: bytes, tmp_path: pathlib.Path
) -> None:
    update = block_ota(
        new_data=new_data, path=tmp_path / "ota.zip", transfer="4\n2\n0\n0\nnew 2,0,2\n"
    )
    with pytest.raises(expected_exception=FatalError, match=message):
        ota.extract(update=update, work=tmp_path)


def test_extract_blocks_keeps_the_system_image(
    *,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    update = block_ota(
        new_data=bytes(2 * BLOCK),
        path=tmp_path / "ota.zip",
        transfer="4\n2\n0\n0\nnew 2,0,2\n",
    )
    builds = []
    write_part = ota.write_part

    def counted(**arguments: object) -> None:
        builds.append(arguments)
        write_part(**arguments)

    monkeypatch.setattr(name="write_part", target=ota, value=counted)
    ota.extract(update=update, work=tmp_path)
    ota.extract(update=update, work=tmp_path)
    assert len(builds) == 1
    assert "system kept from the last run" in capsys.readouterr().out
    assert not (tmp_path / "system.img.part").exists()
    sidecar = tmp_path / "system.img.sha256"
    sidecar.write_text(data="0" * 64)
    ota.extract(update=update, work=tmp_path)
    assert len(builds) == 2
    sidecar.unlink()
    ota.extract(update=update, work=tmp_path)
    assert len(builds) == 3
    assert (tmp_path / "system.img").read_bytes() == bytes(2 * BLOCK)
    assert sidecar.read_text() == hashlib.sha256(bytes(2 * BLOCK)).hexdigest()


def test_extract_blocks_needs_every_image(*, tmp_path: pathlib.Path) -> None:
    update = block_ota(
        new_data=bytes(2 * BLOCK),
        path=tmp_path / "ota.zip",
        preloader=None,
        transfer="4\n2\n0\n0\nnew 2,0,2\n",
    )
    with pytest.raises(expected_exception=FatalError, match="has no preloader image"):
        ota.extract(update=update, work=tmp_path)


def test_extract_blocks_reads_a_preloader_named_bin(*, tmp_path: pathlib.Path) -> None:
    ota.extract(
        update=block_ota(
            new_data=bytes(2 * BLOCK),
            path=tmp_path / "ota.zip",
            preloader="images/preloader.bin",
            transfer="4\n2\n0\n0\nnew 2,0,2\n",
        ),
        work=tmp_path,
    )
    assert (tmp_path / "preloader.img").read_bytes() == image(
        name="preloader", size=1000
    )


@NEEDS_BROTLI
def test_extract_blocks_reads_brotli_system_data(*, tmp_path: pathlib.Path) -> None:
    body = bytes(range(256)) * 32
    ota.extract(
        update=block_ota(
            new_data=body,
            packed=True,
            path=tmp_path / "ota.zip",
            transfer="4\n2\n0\n0\nnew 2,0,2\n",
        ),
        work=tmp_path,
    )
    assert (tmp_path / "system.img").read_bytes() == body


def test_extract_blocks_takes_only_what_was_asked_for(
    *, tmp_path: pathlib.Path
) -> None:
    ota.extract(
        update=block_ota(
            new_data=image(name="a", size=BLOCK) + image(name="b", size=2 * BLOCK),
            path=tmp_path / "ota.zip",
            transfer="4\n6\n0\n0\nerase 2,0,6\nnew 2,4,6\nnew 2,0,1\nzero 2,1,4\n",
        ),
        wanted=("lk",),
        work=tmp_path,
    )
    assert sorted(path.name for path in tmp_path.glob("*.img")) == ["lk.img"]


def test_extract_catches_a_short_blob(*, tmp_path: pathlib.Path) -> None:
    body = payload(images=IMAGES, kinds=KINDS, short="system")
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    with pytest.raises(
        expected_exception=FatalError, match="system does not match the manifest"
    ):
        ota.extract(update=update, work=tmp_path)


def test_extract_checks_the_hash(*, tmp_path: pathlib.Path) -> None:
    body = payload(images=IMAGES, kinds=KINDS, stale="system")
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    with pytest.raises(
        expected_exception=FatalError, match="system does not match the manifest"
    ):
        ota.extract(update=update, work=tmp_path)


def test_extract_defaults_the_block_size(*, tmp_path: pathlib.Path) -> None:
    body = payload(block_size=BLOCK, images=IMAGES, kinds=KINDS, omit_block_size=True)
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    ota.extract(update=update, work=tmp_path)
    for name, image_bytes in IMAGES.items():
        assert (tmp_path / f"{name}.img").read_bytes() == image_bytes


@pytest.mark.parametrize(
    argnames=("change", "message"),
    argvalues=[
        ({"version": 1}, "not a version 2 update payload"),
        ({"drop": "tee"}, "the OTA has no tee image"),
        ({"kind": 4}, "lk has op type 4"),
    ],
)
def test_extract_fails(
    *, change: dict[str, object], message: str, tmp_path: pathlib.Path
) -> None:
    images = {key: value for key, value in IMAGES.items() if key != change.get("drop")}
    kinds = {**KINDS, "lk": change.get("kind", KINDS["lk"])}
    body = payload(images=images, kinds=kinds, version=int(change.get("version", 2)))
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    with pytest.raises(expected_exception=FatalError, match=message):
        ota.extract(update=update, work=tmp_path)


def test_extract_reads_another_block_size_and_skips_other_partitions(
    *, tmp_path: pathlib.Path
) -> None:
    images = {**IMAGES, "vendor": image(name="vendor", size=100)}
    body = payload(block_size=512, images=images, kinds=KINDS, signature=0)
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    ota.extract(update=update, work=tmp_path)
    for name, body in IMAGES.items():
        assert (tmp_path / f"{name}.img").read_bytes() == body
    assert not (tmp_path / "vendor.img").exists()


def test_extract_takes_the_tee_from_an_ota_that_names_it_tee1_and_tee2(
    *, capsys: pytest.CaptureFixture[str], tmp_path: pathlib.Path
) -> None:
    images = {key: value for key, value in IMAGES.items() if key != "tee"}
    for name in ("tee1", "tee2"):
        images[name] = image(name="tee", size=3000)
    kinds = {**KINDS, "tee1": KINDS["tee"], "tee2": KINDS["tee"]}
    body = payload(images=images, kinds=kinds)
    update = write_ota(members={"payload.bin": body}, path=tmp_path / "ota.zip")
    ota.extract(update=update, work=tmp_path)
    assert (tmp_path / "tee.img").read_bytes() == IMAGES["tee"]
    assert "tee1 matches the manifest" in capsys.readouterr().out


def test_fields() -> None:
    message = (
        number(field=1, value=300)
        + nested(body=b"hi", field=2)
        + varint(value=3 << 3 | 1)
        + bytes(range(8))
        + varint(value=4 << 3 | 5)
        + b"abcd"
    )
    assert list(ota.fields(message=message)) == [
        (1, 0, 300),
        (2, 2, b"hi"),
        (3, 1, bytes(range(8))),
        (4, 5, b"abcd"),
    ]
    with pytest.raises(expected_exception=FatalError, match="wire type 3"):
        list(ota.fields(message=varint(value=5 << 3 | 3)))


@pytest.mark.parametrize(
    argnames=("message", "error"),
    argvalues=[
        (b"\x08", "ends inside a number"),
        (b"\x88", "ends inside a number"),
        (b"\x12\x05ab", "ends inside a field"),
        (b"\x19" + bytes(4), "ends inside a field"),
        (b"\x25ab", "ends inside a field"),
    ],
)
def test_fields_stops_at_a_cut_manifest(*, error: str, message: bytes) -> None:
    with pytest.raises(expected_exception=FatalError, match=error):
        list(ota.fields(message=message))


@pytest.mark.parametrize(
    argnames=("new_data", "transfer", "message"),
    argvalues=[
        (
            bytes(2 * BLOCK),
            "4\n6\n0\n0\nerase 2,0,6\nnew 2,4,5\nnew 2,0,1\n",
            "not in block order",
        ),
        (bytes(BLOCK), "4\n2\n0\n0\nnew 2,0,2\n", "system.new.dat is short"),
        (bytes(3 * BLOCK), "4\n2\n0\n0\nnew 2,0,2\n", "outlasts its transfer list"),
    ],
)
def test_image_chunks_checks_a_transfer_list(
    *, message: str, new_data: bytes, tmp_path: pathlib.Path, transfer: str
) -> None:
    update = block_ota(new_data=new_data, path=tmp_path / "ota.zip", transfer=transfer)
    with pytest.raises(expected_exception=FatalError, match=message):
        b"".join(ota.image_chunks(name="system", update=update))


def test_image_chunks_needs_a_payload_image_in_block_order(
    *, tmp_path: pathlib.Path
) -> None:
    update = write_ota(
        members={"payload.bin": payload(images=IMAGES, kinds=KINDS)},
        path=tmp_path / "ota.zip",
    )
    with pytest.raises(expected_exception=FatalError, match="not in block order"):
        b"".join(ota.image_chunks(name="system", update=update))


def test_image_chunks_streams_a_block_ota(*, tmp_path: pathlib.Path) -> None:
    new_data = image(name="a", size=BLOCK) + image(name="b", size=2 * BLOCK)
    update = block_ota(
        new_data=new_data,
        path=tmp_path / "ota.zip",
        transfer="4\n8\n0\n0\nerase 2,0,8\nnew 2,0,1\nzero 2,1,4\nnew 2,4,6\n",
    )
    system = b"".join(ota.image_chunks(name="system", update=update))
    assert system == new_data[:BLOCK] + bytes(3 * BLOCK) + new_data[BLOCK:] + bytes(
        2 * BLOCK
    )
    lk = b"".join(ota.image_chunks(name="lk", update=update))
    assert lk == image(name="lk", size=1000) + bytes(BLOCK - 1000)
    preloader = b"".join(ota.image_chunks(name="preloader", update=update))
    assert preloader == image(name="preloader", size=1000)
    update = block_ota(
        new_data=new_data,
        path=tmp_path / "bare.zip",
        preloader=None,
        transfer="4\n3\n0\n0\nnew 2,0,3\n",
    )
    with pytest.raises(expected_exception=FatalError, match="has no preloader image"):
        b"".join(ota.image_chunks(name="preloader", update=update))


def test_image_chunks_streams_each_payload_image(*, tmp_path: pathlib.Path) -> None:
    images = {name: body for name, body in IMAGES.items() if name != "system"}
    update = write_ota(
        members={"payload.bin": payload(images=images, kinds=KINDS)},
        path=tmp_path / "ota.zip",
    )
    for name, body in images.items():
        assert b"".join(ota.image_chunks(name=name, update=update)) == body
    with pytest.raises(expected_exception=FatalError, match="has no vendor image"):
        b"".join(ota.image_chunks(name="vendor", update=update))


def test_image_chunks_turns_a_damaged_ota_into_a_fatal_error(
    *, tmp_path: pathlib.Path
) -> None:
    update = write_ota(
        members={"payload.bin": payload(images=IMAGES, kinds=KINDS, short="tee")},
        path=tmp_path / "ota.zip",
    )
    with pytest.raises(expected_exception=FatalError, match=r"tee image of ota\.zip"):
        b"".join(ota.image_chunks(name="tee", update=update))
    bare = tmp_path / "bare.zip"
    bare.write_bytes(data=b"not a zip")
    with pytest.raises(expected_exception=FatalError, match="cannot be read"):
        b"".join(ota.image_chunks(name="lk", update=bare))
    update = block_ota(
        new_data=bytes(BLOCK),
        path=tmp_path / "block.zip",
        transfer="4\n1\n0\n0\nnew 2,0,1\n",
    )
    with pytest.raises(expected_exception=FatalError, match="has no uboot image"):
        b"".join(ota.image_chunks(name="uboot", update=update))
    update = write_ota(
        members={"system.new.dat": b"", "system.transfer.list": b"\xff"},
        path=tmp_path / "text.zip",
    )
    with pytest.raises(expected_exception=FatalError, match="UnicodeDecodeError"):
        b"".join(ota.image_chunks(name="system", update=update))
    with pytest.raises(expected_exception=FatalError, match="FileNotFoundError"):
        b"".join(ota.image_chunks(name="lk", update=tmp_path / "gone.zip"))


def test_transfer_list() -> None:
    transfers = ota.transfer_list(text="3\n4\n0\n0\nerase 2,0,4\nnew 4,0,1,2,4\n")
    assert transfers == ota.TransferList(
        commands=[
            ota.TransferCommand(
                ranges=[ota.BlockRange(end=4 * BLOCK, start=0)], verb="erase"
            ),
            ota.TransferCommand(
                ranges=[
                    ota.BlockRange(end=BLOCK, start=0),
                    ota.BlockRange(end=4 * BLOCK, start=2 * BLOCK),
                ],
                verb="new",
            ),
        ],
        size=4 * BLOCK,
    )
    with pytest.raises(expected_exception=TypeError):
        sorted(transfers.commands[1].ranges)


@pytest.mark.parametrize(
    argnames=("text", "message"),
    argvalues=[
        ("2\n1\n0\n0\nnew 2,0,1\n", "transfer list is version 2"),
        ("4\n1\n0\n0\nmove 2,0,1\n", "has a 'move' command"),
        ("4\n1\n0\n0\nnew 2,0,x\n", "has a 'new' command"),
        ("4\n1\n0\n0\nnew 3,0,1,2\n", "do not pair into ranges"),
        ("4\n1\n0\n0\nnew 4,0,1\n", "do not pair into ranges"),
        ("4\n1\n0\n0\nnew\n", "do not pair into ranges"),
        ("4\n1\n0\n0\nnew 2,1,1\n", "an empty or reversed range"),
        ("4\n1\n0\n0\nnew 2,1,2\n", "leaves a gap"),
        ("4\n1\n0\n0\n", "writes nothing"),
        ("4\n1\n0\n0\nnew 2,0,2\nzero 2,1,2\n", "writes a block twice"),
    ],
)
def test_transfer_list_fails(*, message: str, text: str) -> None:
    with pytest.raises(expected_exception=FatalError, match=message):
        ota.transfer_list(text=text)


def test_transfer_list_orders_ranges_by_their_start() -> None:
    nested = ota.transfer_list(text="3\n6\n0\n0\nerase 2,2,6\nnew 2,0,6\n")
    assert nested.size == 6 * BLOCK
    assert [command.verb for command in nested.commands] == ["erase", "new"]


def test_varint() -> None:
    assert ota.varint(data=b"\x00\xac\x02", index=1) == (300, 3)


def varint(*, value: int) -> bytes:
    encoded = bytearray()
    while True:
        low, value = value & 0x7F, value >> 7
        encoded.append(low | (0x80 if value else 0))
        if not value:
            return bytes(encoded)


def write_ota(*, members: dict[str, bytes], path: pathlib.Path) -> pathlib.Path:
    with zipfile.ZipFile(file=path, mode="w") as archive:
        for name, body in members.items():
            archive.writestr(data=body, zinfo_or_arcname=name)
    return path
