from __future__ import annotations

import hashlib
import subprocess
import zipfile
from typing import TYPE_CHECKING

import pytest

from firebreak.commands import stock, stock_one_slot
from firebreak.devices import TARGETS
from firebreak.devices.rook import ROOK, VERSION
from firebreak.ui import PROGRESS, FatalError

if TYPE_CHECKING:
    import pathlib

    from conftest import FakeAdb


PARTITIONS = {
    "boot": (8, 100, 163),
    "expdb": (7, 200, 207),
    "lk": (3, 300, 307),
    "system": (12, 400, 463),
    "tee1": (4, 500, 507),
    "tee2": (6, 600, 607),
    "userdata": (13, 700, 799),
}


@pytest.fixture
def rook(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="build", target=stock_one_slot.ARGUMENTS, value=VERSION)
    monkeypatch.setattr(
        name="target", target=stock_one_slot.ARGUMENTS, value=TARGETS[ROOK]["stock"]
    )


@pytest.fixture
def staged(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch, rook: None, tmp_path: pathlib.Path
) -> list[str]:
    del adb, rook
    monkeypatch.setattr(name="CACHE", target=stock_one_slot, value=tmp_path)
    update = ota(path=tmp_path / "ota.bin")
    monkeypatch.setattr(
        name="download", target=stock_one_slot.updates, value=lambda **_: update
    )
    monkeypatch.setattr(
        name="made_for", target=stock_one_slot, value=lambda **_: "rook"
    )
    done: list[str] = []
    monkeypatch.setattr(
        name="partitions", target=stock_one_slot, value=lambda: PARTITIONS
    )
    for name in (
        "check_boot0",
        "check_fit",
        "check_twrp",
        "confirm",
        "extract",
        "restore",
    ):
        monkeypatch.setattr(
            name=name,
            target=stock_one_slot,
            value=lambda name=name, **_: done.append(name),
        )
    return done


@pytest.fixture
def writes(*, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch, rook: None) -> list[str]:
    del adb, rook
    done: list[str] = []
    for name in ("unmount", "wipe_userdata"):
        monkeypatch.setattr(
            name=name,
            target=stock_one_slot,
            value=lambda name=name, **_: done.append(name),
        )
    monkeypatch.setattr(
        name="system_image",
        target=stock_one_slot,
        value=lambda **_: ([], "f" * 32, 16),
    )
    monkeypatch.setattr(
        name="write_system",
        target=stock_one_slot,
        value=lambda *, system, **_: done.append(system),
    )
    monkeypatch.setattr(
        name="write",
        target=stock_one_slot,
        value=lambda *, number, path, sector, **_: done.append(
            f"p{number}@{sector}:{path.name}"
        ),
    )
    monkeypatch.setattr(
        name="boot0_written",
        target=stock_one_slot,
        value=lambda *, data, offset, **_: done.append(
            f"boot0@{offset:#x}:{len(data)}"
        ),
    )
    monkeypatch.setattr(
        name="ends_in_fastboot", target=stock_one_slot, value=lambda: False
    )
    monkeypatch.setattr(
        name="run",
        target=stock_one_slot,
        value=lambda *, arguments, **_: done.append(" ".join(arguments)),
    )
    return done


def header(*, end: int = 0x22E00, start: int = 0x1000) -> bytes:
    layout = (
        b"BRLYT\0\0\0"
        + (1).to_bytes(byteorder="little", length=4)
        + start.to_bytes(byteorder="little", length=4)
        + end.to_bytes(byteorder="little", length=4)
    )
    return (b"EMMC_BOOT" + bytes(0x200 - 9) + layout).ljust(0x800, b"\xff")


HEADERS = {
    "preloader.hdr0": header(),
    "preloader.hdr1": header(end=0x62E00, start=0x41000),
}


def md5(*, data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


def ota(
    *,
    headers: dict[str, bytes] = HEADERS,
    path: pathlib.Path,
    preloader: bytes = b"P" * 1000,
) -> pathlib.Path:
    with zipfile.ZipFile(file=path, mode="w") as archive:
        archive.writestr("images/preloader.bin", preloader)
        for name, data in headers.items():
            archive.writestr(f"images/{name}", data)
    return path


def test_a_boot0_area_already_in_place_is_not_written(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = b"P" * 1024
    monkeypatch.setattr(
        name="hashed", target=stock_one_slot, value=lambda **_: md5(data=data)
    )
    stock_one_slot.boot0_written(data=data, label="copy", offset=0x41000)
    assert not adb.asked


def test_a_boot0_area_is_written_at_its_offset_and_read_back(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = b"P" * 1024
    reads = iter(["", md5(data=data)])
    reads_asked: list[str] = []

    def hashed(*, command: str, **_: object) -> str:
        reads_asked.append(command)
        return next(reads)

    monkeypatch.setattr(name="hashed", target=stock_one_slot, value=hashed)
    monkeypatch.setattr(
        name="push_checked", target=stock_one_slot, value=lambda **_: None
    )
    stock_one_slot.boot0_written(data=data, label="copy", offset=0x41000)
    (written,) = adb.commands(holding="force_ro")
    assert "of=/dev/block/mmcblk0boot0 bs=512 seek=520" in written
    assert (
        written.index("echo 0 >") < written.index("seek=") < written.index("echo 1 >")
    )
    assert all("skip=520 count=2 " in command for command in reads_asked)


def test_a_boot0_area_that_reads_back_wrong_stops_the_run(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch
) -> None:
    del adb
    monkeypatch.setattr(name="hashed", target=stock_one_slot, value=lambda **_: "")
    monkeypatch.setattr(
        name="push_checked", target=stock_one_slot, value=lambda **_: None
    )
    with pytest.raises(
        FatalError, match=r"did not verify: read nothing.*do not reboot"
    ):
        stock_one_slot.boot0_written(data=b"P" * 512, label="copy", offset=0)


@pytest.mark.parametrize(
    argnames="options",
    argvalues=[
        {"headers": {**HEADERS, "preloader.hdr0": b"x" * 0x800}},
        {"headers": {**HEADERS, "preloader.hdr0": header() + bytes(0x800)}},
        {"headers": {**HEADERS, "preloader.hdr0": header()[:0x200].ljust(0x800)}},
        {"headers": {**HEADERS, "preloader.hdr1": header()}},
        {"headers": {**HEADERS, "preloader.hdr0": header(end=0x1100)}},
        {"headers": {**HEADERS, "preloader.hdr0": header(end=0x42000)}},
        {"preloader": b"P" * (stock_one_slot.COPY_BYTES + 1)},
    ],
    ids=["magic", "length", "layout", "start", "short", "past-slot", "copy"],
)
def test_a_preloader_not_laid_out_as_two_copies_is_refused(
    *, options: dict[str, bytes], tmp_path: pathlib.Path
) -> None:
    with pytest.raises(FatalError, match="not laid out as two boot0 copies"):
        stock_one_slot.preloader_parts(update=ota(path=tmp_path / "ota.bin", **options))


@pytest.mark.parametrize(
    argnames=("error", "step", "message"),
    argvalues=[
        (
            subprocess.TimeoutExpired(cmd=["adb", "shell"], timeout=60),
            0,
            "did not finish in 60 seconds. Do not reboot",
        ),
        (KeyboardInterrupt(), 0, "stopped part way. Do not reboot the"),
        (KeyboardInterrupt(), 1, f"stopped; stock {VERSION} is in place"),
    ],
    ids=["timeout", "part-way", "in-place"],
)
def test_a_stopped_restore_says_whether_to_reboot(
    *,
    error: BaseException,
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    staged: list[str],
    step: int,
) -> None:
    del staged

    def stopped(**_: object) -> None:
        raise error

    monkeypatch.setattr(name="restore", target=stock_one_slot, value=stopped)
    monkeypatch.setattr(name="steps", target=PROGRESS, value=1)
    monkeypatch.setattr(name="step", target=PROGRESS, value=step)
    with pytest.raises(FatalError, match=message):
        stock_one_slot.stage_restore()
    assert not list(stock.CACHE.glob("stock-*"))


@pytest.mark.parametrize(
    argnames=("second", "wanted"),
    argvalues=[(b"P", b"P" * 0x21E00), (b"Q", b"")],
    ids=["same", "different"],
)
def test_a_whole_boot0_image_gives_each_header_and_the_copy_it_names(
    *, second: bytes, tmp_path: pathlib.Path, wanted: bytes
) -> None:
    image = bytearray(b"\xff" * 0x100000)
    image[0x0:0x800] = HEADERS["preloader.hdr0"]
    image[0x800:0x1000] = HEADERS["preloader.hdr1"]
    image[0x1000:0x22E00] = b"P" * 0x21E00
    image[0x41000:0x62E00] = second * 0x21E00
    image[0xFBE00:0xFBE04] = b"GPT!"
    path = tmp_path / "ota.bin"
    with zipfile.ZipFile(file=path, mode="w") as archive:
        archive.writestr(stock_one_slot.WHOLE_BOOT0, bytes(image))
    if not wanted:
        with pytest.raises(FatalError, match="not laid out as two boot0 copies"):
            stock_one_slot.preloader_parts(update=path)
        return
    assert stock_one_slot.preloader_parts(update=path) == (wanted, HEADERS)


def test_an_ota_for_another_device_writes_nothing(
    *, monkeypatch: pytest.MonkeyPatch, staged: list[str]
) -> None:
    monkeypatch.setattr(
        name="made_for", target=stock_one_slot, value=lambda **_: "radar"
    )
    with pytest.raises(FatalError, match="is for 'radar', not rook, so nothing"):
        stock_one_slot.stage_restore()
    assert not staged


def test_an_ota_missing_a_preloader_part_writes_nothing(
    *, tmp_path: pathlib.Path
) -> None:
    update = ota(headers={"preloader.hdr0": header()}, path=tmp_path / "ota.bin")
    with pytest.raises(FatalError, match=r"has no images/preloader\.hdr1, so nothing"):
        stock_one_slot.preloader_parts(update=update)


@pytest.mark.parametrize(
    argnames=("answers", "message"),
    argvalues=[
        ({"echo block": ["file"]}, "not a block device"),
        ({"boot0/size": ["8\nsize-ok"], "echo block": ["block"]}, r"fit boot0 \(8"),
        ({"boot0/size": ["x\nsize-ok"], "echo block": ["block"]}, "do not fit boot0"),
        ({"boot0/size": ["8192"], "echo block": ["block"]}, r"fit boot0 \( sectors\)"),
    ],
)
def test_boot0_must_be_a_block_device_with_room_for_both_copies(
    *, adb: FakeAdb, answers: dict[str, list[str]], message: str
) -> None:
    adb.answers.update(answers)
    with pytest.raises(FatalError, match=message):
        stock_one_slot.check_boot0(preloader=b"P" * 1024)


def test_boot0_with_room_for_both_copies_passes(*, adb: FakeAdb) -> None:
    adb.answers.update({"boot0/size": ["2048\nsize-ok"], "echo block": ["block"]})
    stock_one_slot.check_boot0(preloader=b"P" * 1024)


@pytest.mark.parametrize(
    argnames=("part", "message"),
    argvalues=[
        ({k: v for k, v in PARTITIONS.items() if k != "tee1"}, "has no tee1"),
        ({**PARTITIONS, "lk": (3, 300, 300)}, r"lk.img does not fit lk \(p3\)"),
    ],
)
def test_images_must_fit_their_partitions_before_anything_is_written(
    *, message: str, part: dict[str, tuple[int, int, int]], tmp_path: pathlib.Path
) -> None:
    for name in ("boot.img", "lk.img", "tee.img"):
        (tmp_path / name).write_bytes(bytes(1024))
    with pytest.raises(FatalError, match=message):
        stock_one_slot.check_fit(part=part, work=tmp_path)
    stock_one_slot.check_fit(part=PARTITIONS, work=tmp_path)


def test_the_preloader_is_padded_with_erased_bytes(*, tmp_path: pathlib.Path) -> None:
    preloader, headers = stock_one_slot.preloader_parts(
        update=ota(path=tmp_path / "ota.bin")
    )
    assert preloader == b"P" * 1000 + b"\xff" * 24
    assert headers == HEADERS


def test_the_restore_can_end_in_fastboot(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path, writes: list[str]
) -> None:
    monkeypatch.setattr(
        name="ends_in_fastboot", target=stock_one_slot, value=lambda: True
    )
    monkeypatch.setattr(
        name="reboot_into_fastboot",
        target=stock_one_slot,
        value=lambda: writes.append("fastboot"),
    )
    stock_one_slot.restore(
        headers=HEADERS,
        part=PARTITIONS,
        preloader=b"P" * 512,
        work=tmp_path,
    )
    assert writes[-1] == "fastboot"


def test_the_restore_writes_the_preloader_last_second_copy_first(
    *, tmp_path: pathlib.Path, writes: list[str]
) -> None:
    stock_one_slot.restore(
        headers=HEADERS,
        part=PARTITIONS,
        preloader=b"P" * 1024,
        work=tmp_path,
    )
    assert writes == [
        "unmount",
        "wipe_userdata",
        "/dev/block/mmcblk0p12",
        "p8@100:boot.img",
        "p6@600:tee.img",
        "p3@300:lk.img",
        "p4@500:tee.img",
        "p7@200:expdb.zero",
        "boot0@0x41000:1024",
        "boot0@0x800:2048",
        "boot0@0x1000:1024",
        "boot0@0x0:2048",
        "adb shell -n reboot",
    ]
    assert (tmp_path / "expdb.zero").read_bytes() == bytes(8 * 512)


def test_the_restore_writes_the_wanted_builds_system(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path, writes: list[str]
) -> None:
    del writes
    package = object()
    monkeypatch.setitem(stock_one_slot.BUILDS[ROOK], "older", package)
    monkeypatch.setattr(name="build", target=stock_one_slot.ARGUMENTS, value="older")
    used: list[object] = []
    monkeypatch.setattr(
        name="system_image",
        target=stock_one_slot,
        value=lambda *, package: used.append(package) or ([], "f" * 32, 16),
    )
    stock_one_slot.restore(
        headers=HEADERS, part=PARTITIONS, preloader=b"P" * 1024, work=tmp_path
    )
    assert used == [package]


def test_the_stage_checks_everything_before_it_writes(*, staged: list[str]) -> None:
    stock_one_slot.stage_restore()
    assert staged == [
        "extract",
        "check_twrp",
        "check_boot0",
        "check_fit",
        "confirm",
        "restore",
    ]
