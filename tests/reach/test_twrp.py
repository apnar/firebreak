from __future__ import annotations

import gzip
import hashlib
import os
import struct
import subprocess
import time
from typing import TYPE_CHECKING

import pytest

from firebreak.devices import BISCUIT, DONUT
from firebreak.devices.cupcake import CUPCAKE
from firebreak.formats.android import gpt
from firebreak.reach import twrp
from firebreak.ui import FatalError, explained

if TYPE_CHECKING:
    import pathlib

    from conftest import FakeAdb

BCB_FIRST = 1024
TABLE = """\
Number  Start (sector)    End (sector)  Size       Code  Name
   1            1024            2047   512.0 KiB   0700  boot_a
  12           65536          131071   32.0 MiB    8300  userdata
table-ok"""


@pytest.fixture
def carried() -> None:
    twrp.SESSION.carries = True


@pytest.fixture
def erased() -> None:
    twrp.SESSION.boot0_erased = True


@pytest.fixture
def image(*, tmp_path: pathlib.Path) -> pathlib.Path:
    path = tmp_path / "image.img"
    path.write_bytes(b"I" * 8192)
    return path


@pytest.fixture
def slices(*, tmp_path: pathlib.Path) -> list[pathlib.Path]:
    paths = [tmp_path / "system.00.gz", tmp_path / "system.01.gz"]
    for index, path in enumerate(paths):
        path.write_bytes(gzip.compress(data=bytes([index]) * 64))
    return paths


def bcb_table(*, name: str = twrp.BCB) -> bytes:
    entries = (
        b"T" * 16
        + b"U" * 16
        + struct.pack("<QQ", BCB_FIRST, BCB_FIRST + 1023)
        + bytes(8)
        + name.encode(encoding="utf-16le").ljust(72, b"\0")
    ).ljust(gpt.ENTRIES_SIZE, b"\0")
    header = bytearray(92)
    header[:16] = b"EFI PART" + b"\0\0\1\0" + struct.pack("<I", 92)
    header[24:56] = struct.pack("<QQQQ", 1, 1000033, 34, 1000000)
    header[80:88] = struct.pack("<II", 128, 128)
    return gpt.rebuilt_gpt(entries=entries, raw=b"M" * 512 + bytes(header)).primary


def hashed(*, data: bytes) -> str:
    return f"{md5(data=data)}  -\n{twrp.MD5_OK}"


def md5(*, data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest() + "  -"


def test_a_block_device_check_names_each_wrong_node(*, adb: FakeAdb) -> None:
    adb.answers["nodes-ok"] = [f"{twrp.DISK}p3=no nodes-ok"]
    wrong = twrp.check_nodes(want={f"{twrp.DISK}p3": 512, f"{twrp.DISK}p5": 1024})
    assert wrong == f"{twrp.DISK}p3 reads no, not 512 bytes"


def test_a_block_device_check_naming_a_node_not_asked_about_is_read_again(
    *, adb: FakeAdb
) -> None:
    adb.answers["nodes-ok"] = [f"{twrp.DISK}p9=no nodes-ok", " nodes-ok"]
    assert twrp.check_nodes(want={f"{twrp.DISK}p3": 512}) == ""
    assert len(adb.commands(holding="wait-for-recovery")) == 1


def test_a_block_device_check_that_never_answers_stops_it(*, adb: FakeAdb) -> None:
    adb.answers["nodes-ok"] = ["b= nodes-"]
    with pytest.raises(FatalError) as stopped:
        twrp.check_nodes(want={f"{twrp.DISK}p3": 512})
    assert "which of its partitions are block devices: 'b= nodes-'" in " ".join(
        explained(error=stopped.value).split()
    )
    assert len(adb.commands(holding="nodes-ok")) == twrp.PUSH_TRIES
    assert len(adb.commands(holding="wait-for-recovery")) == twrp.PUSH_TRIES - 1


def test_a_block_device_check_with_every_node_right_says_nothing(
    *, adb: FakeAdb
) -> None:
    adb.answers["nodes-ok"] = [" nodes-ok"]
    assert twrp.check_nodes(want={f"{twrp.DISK}p3": 512}) == ""
    (asked,) = adb.commands(holding="nodes-ok")
    assert f"for p in {twrp.DISK}p3:512;" in asked


@pytest.mark.usefixtures("erased")
def test_a_cleared_boot0_goes_on(*, adb: FakeAdb) -> None:
    adb.answers["force_ro"] = ["4096 0"]
    twrp.clear_boot0()
    assert twrp.SESSION.boot0_erased is True


def test_a_fastboot_request_keeps_the_rest_of_the_sector(*, adb: FakeAdb) -> None:
    held = b"\0" * twrp.BCB_COMMAND_SIZE + b"H" * (512 - twrp.BCB_COMMAND_SIZE)
    want = b"bootonce-bootloader".ljust(twrp.BCB_COMMAND_SIZE, b"\0") + held[32:]
    adb.raws = [bcb_table(), held]
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=want)]
    adb.answers["/start"] = [f"{BCB_FIRST} {twrp.START_OK}"]
    adb.answers["flushed"] = ["flushed"]
    twrp.ask_fastboot(command=b"bootonce-bootloader")
    assert [words[-1] for words in adb.asked if words[1] == "push"] == [
        f"{twrp.DISK}p1"
    ]
    [flush] = adb.commands(holding="flushed")
    assert f"blockdev --flushbufs {twrp.DISK}" in flush
    assert flush.endswith("echo flushed")


def test_a_fastboot_request_without_a_misc_partition_stops_it(*, adb: FakeAdb) -> None:
    adb.raws = [bcb_table(name="expdb")]
    with pytest.raises(FatalError, match=f"table has no {twrp.BCB}"):
        twrp.ask_fastboot(command=b"bootonce-bootloader")
    assert [words for words in adb.asked if words[1] == "push"] == []


def test_a_hash_waits_in_proportion_to_what_it_reads(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    waits: list[float] = []

    def shell(*, command: str, timeout: float) -> str:
        del command
        waits.append(timeout)
        return hashed(data=b"x")

    monkeypatch.setattr(name="adb_shell", target=twrp, value=shell)
    for size in (1 << 20, 4 << 30):
        assert twrp.hashed(command="md5sum", size=size) == md5(data=b"x").split()[0]
    assert waits == [
        twrp.HASH_WAIT + (1 << 20) / twrp.HASH_RATE,
        twrp.HASH_WAIT + (4 << 30) / twrp.HASH_RATE,
    ]


@pytest.mark.parametrize(
    argnames=("answer", "started", "said"),
    argvalues=[
        ("left:/cache ", False, "still mounted: /cache; nothing was written"),
        ("left:/cache ", True, "still mounted: /cache; do not reboot"),
        ("umount: busy", False, "did not answer what is mounted"),
    ],
    ids=["mounted", "mounted-mid-restore", "no-answer"],
)
def test_a_mount_left_behind_stops_it(
    *, adb: FakeAdb, answer: str, said: str, started: bool
) -> None:
    adb.answers["left:"] = [answer]
    with pytest.raises(FatalError) as stopped:
        twrp.unmount(started=started)
    assert said in " ".join(explained(error=stopped.value).split())


def test_a_packed_write_already_in_place_is_skipped(
    *, adb: FakeAdb, tmp_path: pathlib.Path
) -> None:
    data = b"D" * 8192
    packed = tmp_path / "userdata.gz"
    packed.write_bytes(data=gzip.compress(data=data))
    adb.answers["md5sum"] = [hashed(data=data)]
    twrp.write(
        estimate=5,
        label="userdata",
        number=7,
        path=packed,
        sector=8,
        size=len(data),
        want=hashlib.md5(data, usedforsecurity=False).hexdigest(),
    )
    assert adb.sent == []


def test_a_packed_write_streams_into_gunzip_until_it_takes(
    *, adb: FakeAdb, tmp_path: pathlib.Path
) -> None:
    data = b"D" * 8192
    packed = tmp_path / "userdata.gz"
    packed.write_bytes(data=gzip.compress(data=data))
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=data)]
    adb.answers["/start"] = [f"8 {twrp.START_OK}"]
    adb.answers["gunzip"] = ["error: closed", twrp.STREAM_OK]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(
        estimate=5,
        label="userdata",
        number=7,
        path=packed,
        sector=8,
        size=len(data),
        want=hashlib.md5(data, usedforsecurity=False).hexdigest(),
    )
    streams = adb.commands(holding="gunzip")
    assert len(streams) == 2
    assert f"of={twrp.DISK}p7 " in streams[0]
    assert adb.sent == [packed.read_bytes()] * 2
    assert not [words for words in adb.asked if words[1] == "push"]


def test_a_packed_write_that_never_takes_stops_it(
    *, adb: FakeAdb, tmp_path: pathlib.Path
) -> None:
    data = b"D" * 8192
    packed = tmp_path / "userdata.gz"
    packed.write_bytes(data=gzip.compress(data=data))
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["/start"] = [f"8 {twrp.START_OK}"]
    adb.answers["gunzip"] = [twrp.GUNZIP_FAILED]
    with pytest.raises(FatalError, match="failed 3 times; do not reboot"):
        twrp.write(
            estimate=5,
            label="userdata",
            number=7,
            path=packed,
            sector=8,
            size=len(data),
            want=hashlib.md5(data, usedforsecurity=False).hexdigest(),
        )
    assert len(adb.commands(holding="gunzip")) == twrp.PUSH_TRIES


def test_a_partition_table_cut_short_is_read_again(*, adb: FakeAdb) -> None:
    adb.answers["sgdisk --print"] = [TABLE[:40], TABLE]
    assert twrp.partition_table() == TABLE.removesuffix("\ntable-ok")
    assert len(adb.commands(holding="wait-for-recovery")) == 1


def test_a_partition_table_is_read_by_name(*, adb: FakeAdb) -> None:
    adb.answers["sgdisk --print"] = [TABLE]
    assert twrp.partitions() == {
        "boot_a": (1, 1024, 2047),
        "userdata": (12, 65536, 131071),
    }


def test_a_partition_table_that_never_arrives_stops_it(*, adb: FakeAdb) -> None:
    adb.answers["sgdisk --print"] = ["Problem opening /dev/block/mmcblk0"]
    with pytest.raises(FatalError, match="did not print"):
        twrp.partition_table()
    assert len(adb.commands(holding="sgdisk")) == twrp.PUSH_TRIES


def test_a_partition_table_without_a_userdata_row_stops_it(*, adb: FakeAdb) -> None:
    adb.answers["sgdisk --print"] = ["Disk userdata\ntable-ok"]
    with pytest.raises(FatalError, match="no userdata"):
        twrp.partitions()


def test_a_partition_table_without_userdata_is_read_again(*, adb: FakeAdb) -> None:
    adb.answers["sgdisk --print"] = ["Number  Start\ntable-ok", TABLE]
    assert twrp.partition_table() == TABLE.removesuffix("\ntable-ok")
    assert len(adb.commands(holding="wait-for-recovery")) == 1


@pytest.mark.parametrize(
    argnames=("options", "arguments", "estimate"),
    argvalues=[
        ({}, ["adb", "reboot", "recovery"], 40),
        ({"estimate": 345, "into": ""}, ["adb", "reboot"], 345),
    ],
    ids=["recovery", "system"],
)
def test_a_reboot_waits_where_it_was_sent(
    *,
    arguments: list[str],
    estimate: int,
    monkeypatch: pytest.MonkeyPatch,
    options: dict[str, object],
) -> None:
    ran: list[dict[str, object]] = []
    begun: list[dict[str, object]] = []
    monkeypatch.setattr(name="run", target=twrp, value=lambda **o: ran.append(o))
    monkeypatch.setattr(
        name="begin", target=twrp.PROGRESS, value=lambda **o: begun.append(o)
    )
    twrp.reboot(label="waiting", **options)
    assert ran == [{"arguments": arguments, "check": True, "timeout": 60}]
    assert begun == [{"estimate": estimate, "label": "waiting"}]


@pytest.mark.parametrize(
    ("device", "command", "cleared"),
    [
        (CUPCAKE, b"boot-recovery", True),
        (CUPCAKE, b"bootonce-bootloader", False),
        (CUPCAKE, b"", False),
        (DONUT, b"boot-recovery", False),
        (None, b"boot-recovery", False),
    ],
)
def test_a_recovery_command_is_cleared_only_where_the_echo_keeps_it(
    *,
    adb: FakeAdb,
    cleared: bool,
    command: bytes,
    device: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(name="target", target=twrp.ARGUMENTS, value=None)
    monkeypatch.setattr(name="device", target=twrp.SESSION, value=device)
    adb.raws = [bcb_table(), command.ljust(512, b"\0")]
    adb.answers[twrp.CLEARED] = [f"32 0 {twrp.CLEARED}"]
    twrp.clear_recovery_command()
    wrote = adb.commands(holding=twrp.CLEARED)
    assert bool(wrote) is cleared
    if cleared:
        assert f"of={twrp.DISK}p1 bs=32 count=1" in wrote[0]


def test_a_recovery_command_needs_a_misc_partition_to_clear(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="target", target=twrp.ARGUMENTS, value=None)
    monkeypatch.setattr(name="device", target=twrp.SESSION, value=CUPCAKE)
    adb.raws = [bcb_table(name="expdb")]
    twrp.clear_recovery_command()
    assert adb.commands(holding=twrp.CLEARED) == []


def test_a_recovery_command_read_that_times_out_is_warned_about(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def stalled(**_: object) -> bytes:
        raise subprocess.TimeoutExpired(cmd="adb", timeout=60)

    monkeypatch.setattr(name="target", target=twrp.ARGUMENTS, value=None)
    monkeypatch.setattr(name="device", target=twrp.SESSION, value=CUPCAKE)
    monkeypatch.setattr(name="read_sectors", target=twrp, value=stalled)
    twrp.clear_recovery_command()
    assert "could not be read" in " ".join(capsys.readouterr().out.split())


def test_a_recovery_command_that_cannot_be_read_is_warned_about(
    *,
    adb: FakeAdb,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(name="target", target=twrp.ARGUMENTS, value=None)
    monkeypatch.setattr(name="device", target=twrp.SESSION, value=CUPCAKE)
    adb.raws = [bcb_table()[:100]]
    twrp.clear_recovery_command()
    assert "could not be read" in " ".join(capsys.readouterr().out.split())
    assert adb.commands(holding=twrp.CLEARED) == []


@pytest.mark.parametrize("answer", ["32 13", "0 0"], ids=["kept", "unread"])
def test_a_recovery_command_that_stays_set_is_warned_about(
    *,
    adb: FakeAdb,
    answer: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(name="target", target=twrp.ARGUMENTS, value=None)
    monkeypatch.setattr(name="device", target=twrp.SESSION, value=CUPCAKE)
    adb.raws = [bcb_table(), b"boot-recovery".ljust(512, b"\0")]
    adb.answers[twrp.CLEARED] = [f"{answer} {twrp.CLEARED}"]
    twrp.clear_recovery_command()
    assert "restarts into TWRP" in " ".join(capsys.readouterr().out.split())


@pytest.mark.parametrize(
    ("device", "done"),
    [
        (BISCUIT, ["reboot recovery"]),
        (DONUT, ["asked boot-recovery for TWRP", "reboot "]),
    ],
)
def test_a_rooted_echo_restarts_into_twrp_its_own_way(
    *, device: object, done: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    said: list[str] = []
    monkeypatch.setattr(
        name="ask_fastboot",
        target=twrp,
        value=lambda **o: said.append(f"asked {o['command'].decode()} for {o['what']}"),
    )
    monkeypatch.setattr(
        name="reboot",
        target=twrp,
        value=lambda **o: said.append("reboot " + o.get("into", "recovery")),
    )
    twrp.restart_into_twrp(device=device)
    assert said == done


def test_a_sector_read_returns_whole_sectors(*, adb: FakeAdb) -> None:
    adb.raw = b"S" * 1024
    assert twrp.read_sectors(count=2, start=34) == b"S" * 1024
    (asked,) = adb.commands(holding="if=")
    assert f"dd if={twrp.DISK} bs=512 skip=34 count=2" in asked


def test_a_short_sector_read_stops_it(*, adb: FakeAdb) -> None:
    adb.raw = b"S" * 1000
    with pytest.raises(FatalError, match="read 1000 bytes"):
        twrp.read_sectors(count=2, start=0)


def test_a_slice_marker_that_is_not_the_last_line_is_a_failure(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["gunzip"] = [twrp.SLICE_OK + "\ndd: write error"]
    adb.answers["md5sum"] = [md5(data=slices[0].read_bytes())]
    assert twrp.sliced_system(slices=slices, system="/s") == (
        twrp.SLICE_OK + "\ndd: write error"
    )


def test_a_slice_push_that_fails_says_to_reseat_the_cable(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["gunzip"] = [twrp.SLICE_OK]
    adb.answers["system-slice.gz"] = [
        (1, "adb: error: failed to read copy response: EOF")
    ]
    with pytest.raises(FatalError, match="after 3 tries") as stopped:
        twrp.sliced_system(slices=slices, system="/s")
    said = " ".join(explained(error=stopped.value).split())
    assert "failed to read copy response: EOF. A poor USB connection" in said


def test_a_slice_that_arrived_but_does_not_unpack_is_discarded(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    twrp.SESSION.carries = False
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [twrp.GUNZIP_FAILED]
    adb.answers["md5sum"] = [md5(data=slices[0].read_bytes())]
    with pytest.raises(FatalError, match="after 3 tries") as stopped:
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    said = " ".join(explained(error=stopped.value).split())
    assert "system.00.gz arrived intact but did not unpack" in said
    assert "next run rebuilds it" in said
    assert not slices[0].exists()
    assert slices[1].exists()
    assert len(adb.commands(holding="gunzip")) == 1
    assert adb.commands(holding="wait-for-recovery") == []


def test_a_slice_that_exits_badly_says_what_it_printed(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["gunzip"] = [(9, "dd: /s: Read-only file system\n")]
    adb.answers["md5sum"] = [md5(data=slices[0].read_bytes())]
    assert (
        twrp.sliced_system(slices=slices, system="/s")
        == "dd: /s: Read-only file system"
    )


def test_a_slice_the_dot_says_nothing_about_is_a_failure(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["gunzip"] = [""]
    adb.answers["md5sum"] = [md5(data=slices[0].read_bytes())]
    assert (
        twrp.sliced_system(slices=slices, system="/s")
        == "the Echo Dot (2nd Generation) said nothing about system.00.gz"
    )


def test_a_staged_write_lands_through_dd(*, adb: FakeAdb, image: pathlib.Path) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    (written,) = adb.commands(holding="of=" + twrp.DISK)
    assert written.startswith(
        f"dd if={twrp.DOT_TEMPORARY_DIRECTORY / image.name} of={twrp.DISK} bs=4096"
        " seek=1 && rm -f"
    )


def test_a_staged_write_pushes_again_after_a_lost_push(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers[str(twrp.DOT_TEMPORARY_DIRECTORY / image.name)] = [
        (1, "adb: error: failed to read copy response: EOF"),
        (0, "1 file pushed"),
    ]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    assert len([words for words in adb.asked if words[1] == "push"]) == 2
    assert len(adb.commands(holding="of=" + twrp.DISK)) == 1


def test_a_staged_write_pushes_and_writes_again_after_a_lost_dd(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["error: device offline", "written"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    assert len([words for words in adb.asked if words[1] == "push"]) == 2
    assert len(adb.commands(holding="of=" + twrp.DISK)) == 2


def test_a_staged_write_that_dd_does_not_finish_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["of=" + twrp.DISK] = ["dd: write error"]
    with pytest.raises(FatalError, match="table failed"):
        twrp.write(estimate=5, label="table", path=image, sector=1)
    assert "bs=512 seek=1" in adb.commands(holding="of=" + twrp.DISK)[0]


def test_a_staged_write_that_does_not_reach_the_dot_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers[str(twrp.DOT_TEMPORARY_DIRECTORY / image.name)] = [(1, "no space")]
    with pytest.raises(
        FatalError, match=r"did not reach the Echo Dot \(2nd Generation\)"
    ):
        twrp.write(estimate=5, label="table", path=image, sector=8)


def test_a_stdin_probe_that_does_not_finish_takes_the_pieces_and_says_so(
    *, adb: FakeAdb, capsys: pytest.CaptureFixture[str]
) -> None:
    adb.answers["cat >"] = [subprocess.TimeoutExpired(cmd=["adb"], timeout=60)]
    assert not twrp.stdin_carries()
    assert "did not carry a 1 KiB probe" in capsys.readouterr().out
    assert not list(twrp.CACHE.glob("stdin-probe*"))


def test_a_stdin_probe_that_fails_takes_the_pieces_and_says_so(
    *, adb: FakeAdb, capsys: pytest.CaptureFixture[str]
) -> None:
    adb.answers["cat >"] = [(1, "error: closed")]
    adb.answers["md5sum"] = [lambda: md5(data=adb.sent[-1])]
    assert not twrp.stdin_carries()
    assert "did not carry a 1 KiB probe" in capsys.readouterr().out


def test_a_stdin_that_carries_the_probe_streams(*, adb: FakeAdb) -> None:
    adb.answers["md5sum"] = [lambda: md5(data=adb.sent[-1])]
    assert twrp.stdin_carries()
    assert twrp.stdin_carries()
    assert len(adb.sent) == 1
    assert adb.sent[0][:16] == b"\x1a" * 16
    assert len(adb.sent[0]) == twrp.STDIN_PROBE_BYTES
    assert not list(twrp.CACHE.glob("stdin-probe*"))


def test_a_stdin_that_cuts_the_probe_takes_the_pieces_quietly(
    *, adb: FakeAdb, capsys: pytest.CaptureFixture[str]
) -> None:
    adb.answers["md5sum"] = [md5(data=b"")]
    assert not twrp.stdin_carries()
    assert capsys.readouterr().out == ""


@pytest.mark.usefixtures("carried")
def test_a_stream_gunzip_cannot_read_is_named(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [twrp.GUNZIP_FAILED]
    with pytest.raises(FatalError, match="gunzip could not read"):
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    assert slices[0].exists()


@pytest.mark.usefixtures("carried")
def test_a_stream_marker_that_is_not_the_last_line_is_a_failure(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["gunzip"] = [twrp.STREAM_OK + "\nnoise"]
    assert twrp.streamed_system(slices=slices, system="/s") == (
        twrp.STREAM_OK + "\nnoise"
    )


@pytest.mark.usefixtures("carried")
def test_a_stream_that_fails_on_a_slice_bad_here_discards_it(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    slices[1].write_bytes(slices[1].read_bytes()[:-8] + b"\0" * 8)
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [twrp.GUNZIP_FAILED]
    with pytest.raises(FatalError, match="after 3 tries") as stopped:
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    said = " ".join(explained(error=stopped.value).split())
    assert "system.01.gz did not unpack on this computer either" in said
    assert slices[0].exists()
    assert not slices[1].exists()
    assert len(adb.commands(holding="gunzip")) == 1


@pytest.mark.usefixtures("carried")
def test_a_stream_the_dot_says_nothing_about_is_a_failure(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [""]
    with pytest.raises(
        FatalError, match=r"the Echo Dot \(2nd Generation\) said nothing"
    ):
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")


@pytest.mark.usefixtures("carried")
def test_a_system_image_that_never_finishes_keeps_the_cache(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [subprocess.TimeoutExpired(cmd=["adb"], timeout=600)]
    with pytest.raises(FatalError, match="did not finish") as stopped:
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    assert slices[0].exists()
    assert "A poor USB connection can cause this" in str(stopped.value)


@pytest.mark.usefixtures("carried")
def test_a_system_image_that_never_verifies_is_discarded(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [twrp.STREAM_OK]
    adb.answers["md5sum"] = [md5(data=b"old")]
    with pytest.raises(FatalError, match="cached image was discarded") as stopped:
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    assert not slices[0].exists()
    assert "poor USB connection" not in str(stopped.value)


@pytest.mark.usefixtures("carried")
def test_a_system_partition_left_mounted_stops_it(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    adb.answers["echo ready"] = ["umount: /system_root: busy"]
    with pytest.raises(FatalError, match="stayed mounted"):
        twrp.write_system(blocks=2, slices=slices, system="/s", want="new")
    assert adb.sent == []


def test_a_write_already_in_place_is_skipped(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=image.read_bytes())]
    twrp.write(estimate=5, label="table", number=7, path=image, sector=8)
    assert [words for words in adb.asked if words[1] == "push"] == []
    assert len(adb.commands(holding="md5sum")) == 1


def test_a_write_by_partition_checks_where_it_starts(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["/start"] = [f"9 {twrp.START_OK}"]
    with pytest.raises(FatalError, match="starts at 9, not 8"):
        twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    assert [words for words in adb.asked if words[1] == "push"] == []


def test_a_write_by_partition_is_pushed_to_its_node(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["/start"] = [f"8 {twrp.START_OK}"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    assert ["adb", "push", str(image), f"{twrp.DISK}p7"] in adb.asked


def test_a_write_by_partition_pushes_again_after_a_lost_reply(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["/start"] = [f"8 {twrp.START_OK}"]
    adb.answers[f"{twrp.DISK}p7"] = [
        (1, "adb: error: failed to read copy response: EOF"),
        (0, "1 file pushed"),
    ]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    pushes = [words for words in adb.asked if words[1] == "push"]
    assert len(pushes) == 2
    assert len(adb.commands(holding="wait-for-recovery")) == 1


def test_a_write_by_partition_reads_a_lost_start_again(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["/start"] = ["adb.exe: device 'G090' not found", f"8 {twrp.START_OK}"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    assert len(adb.commands(holding="wait-for-recovery")) == 1
    assert ["adb", "push", str(image), f"{twrp.DISK}p7"] in adb.asked


def test_a_write_by_partition_that_push_refuses_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["/start"] = [f"8 {twrp.START_OK}"]
    adb.answers[f"{twrp.DISK}p7"] = [(1, "remote write failed")]
    with pytest.raises(FatalError, match=r"(?s)failed 3 times.*remote write failed"):
        twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    pushes = [words for words in adb.asked if words[1] == "push"]
    assert len(pushes) == twrp.PUSH_TRIES


def test_a_write_by_partition_whose_start_never_answers_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["/start"] = ["adb.exe: device 'G090' not found"]
    with pytest.raises(FatalError) as stopped:
        twrp.write(estimate=5, label="boot", number=7, path=image, sector=8)
    message = " ".join(explained(error=stopped.value).split())
    assert f"did not answer where {twrp.DISK}p7 starts" in message
    assert "partition table" not in message
    assert len(adb.commands(holding="/start")) == twrp.PUSH_TRIES
    assert [words for words in adb.asked if words[1] == "push"] == []


def test_a_write_flushes_again_after_a_lost_answer(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["error: device offline", "flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    assert len(adb.commands(holding="flushed")) == 2
    assert len(adb.commands(holding="wait-for-recovery")) == 1


def test_a_write_reads_a_lost_opening_hash_again(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [
        "adb.exe: device 'G090' not found",
        hashed(data=image.read_bytes()),
    ]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    assert len(adb.commands(holding="wait-for-recovery")) == 1
    assert [words for words in adb.asked if words[1] == "push"] == []


def test_a_write_reads_a_lost_read_back_again(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [
        hashed(data=b"old"),
        "adb.exe: device 'G090' not found",
        hashed(data=image.read_bytes()),
    ]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    assert len(adb.commands(holding="wait-for-recovery")) == 1
    assert len(adb.commands(holding="of=" + twrp.DISK)) == 1


def test_a_write_that_does_not_flush_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["of=" + twrp.DISK] = ["written"]
    with pytest.raises(FatalError, match="could not be flushed"):
        twrp.write(estimate=5, label="table", path=image, sector=8)


def test_a_write_that_does_not_verify_stops_it(
    *, adb: FakeAdb, erased: None, image: pathlib.Path
) -> None:
    del erased
    adb.answers["md5sum"] = [hashed(data=b"old")]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    with pytest.raises(FatalError, match="did not verify") as stopped:
        twrp.write(estimate=5, label="table", path=image, sector=8)
    assert "boot0 may hold no preloader" in " ".join(
        explained(error=stopped.value).split()
    )


def test_a_write_whose_read_back_never_answers_stops_it(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    adb.answers["md5sum"] = [hashed(data=b"old"), "error: closed"]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    with pytest.raises(FatalError, match="could not be read back after 3 tries"):
        twrp.write(estimate=5, label="table", path=image, sector=8)


def test_a_write_with_a_matching_head_still_checks_the_whole(
    *, adb: FakeAdb, image: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="HEAD_CHECK", target=twrp, value=4096)
    head = hashed(data=image.read_bytes()[:4096])
    adb.answers["md5sum"] = [head, hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    reads = adb.commands(holding="md5sum")
    assert "count=1 " in reads[0]
    assert "count=2 " in reads[1]
    assert len(adb.commands(holding="of=" + twrp.DISK)) == 1


@pytest.mark.usefixtures("erased")
def test_an_uncleared_boot0_header_stops_before_the_bootrom_fallback(
    *, adb: FakeAdb
) -> None:
    adb.answers["force_ro"] = ["4096 12"]
    with pytest.raises(FatalError, match="did not clear") as stopped:
        twrp.clear_boot0()
    assert twrp.SESSION.boot0_erased is False
    said = " ".join(explained(error=stopped.value).split())
    assert "nothing else was written" in said
    assert "boot0 may hold no preloader" not in said


def test_an_unread_boot0_says_the_dot_cannot_start(
    *, adb: FakeAdb, erased: None
) -> None:
    del erased
    adb.answers["force_ro"] = [""]
    with pytest.raises(FatalError, match="did not read back") as stopped:
        twrp.clear_boot0()
    assert "boot0 may hold no preloader" in " ".join(
        explained(error=stopped.value).split()
    )


def test_nothing_mounted_goes_on(*, adb: FakeAdb) -> None:
    adb.answers["left:"] = ["left: "]
    twrp.unmount()


@pytest.mark.skipif(condition=os.name == "nt", reason="needs a POSIX shell")
def test_the_system_commands_write_and_report_through_a_real_shell(
    *, tmp_path: pathlib.Path
) -> None:
    target = tmp_path / "system"
    data = bytes(range(256)) * 8192
    stream = twrp.SYSTEM_STREAM.format(dd="dd", no_truncate="", system=target)
    good = subprocess.run(
        args=["sh", "-c", stream],
        capture_output=True,
        check=False,
        input=gzip.compress(data=data[: 1 << 20]) + gzip.compress(data=data[1 << 20 :]),
    )
    assert good.stdout.decode().strip().split("\n")[-1] == twrp.STREAM_OK
    assert target.read_bytes() == data
    bad = subprocess.run(
        args=["sh", "-c", stream],
        capture_output=True,
        check=False,
        input=gzip.compress(data=data)[:1000],
    )
    assert bad.stdout.decode().strip().split("\n")[-1] == twrp.GUNZIP_FAILED
    held = tmp_path / "slice.gz"
    held.write_bytes(gzip.compress(data=b"S" * (1 << 20)))
    piece = twrp.SYSTEM_SLICE.format(
        dd="dd", held=held, no_truncate="", seek=1, system=target
    )
    sliced = subprocess.run(args=["sh", "-c", piece], capture_output=True, check=False)
    assert sliced.stdout.decode().strip().split("\n")[-1] == twrp.SLICE_OK
    assert target.read_bytes()[1 << 20 : 2 << 20] == b"S" * (1 << 20)
    assert not held.exists()
    unwritable = twrp.SYSTEM_STREAM.format(
        dd="dd", no_truncate="", system=tmp_path / "missing" / "system"
    )
    failed = subprocess.run(
        args=["sh", "-c", unwritable],
        capture_output=True,
        check=False,
        input=gzip.compress(data=b"x"),
    )
    assert failed.returncode == 9


def test_the_system_image_goes_in_slices_where_stdin_cuts_it(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    twrp.SESSION.carries = False
    twrp.SESSION.dd = "toybox dd"
    system = "/dev/block/platform/mtk-msdc.0/by-name/system_a"
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [twrp.SLICE_OK]
    adb.answers["md5sum"] = [
        md5(data=slices[0].read_bytes()),
        md5(data=slices[1].read_bytes()),
        md5(data=b"new"),
    ]
    twrp.write_system(
        blocks=2, slices=slices, system=system, want=md5(data=b"new")[:32]
    )
    written = adb.commands(holding="gunzip")
    assert [command.split(" seek=")[1].split(" ")[0] for command in written] == [
        "0",
        "128",
    ]
    assert all("conv=notrunc" in command for command in written)
    assert adb.sent == []


@pytest.mark.usefixtures("carried")
def test_the_system_image_is_streamed_until_it_verifies(
    *, adb: FakeAdb, slices: list[pathlib.Path]
) -> None:
    system = "/dev/block/platform/mtk-msdc.0/by-name/system_a"
    adb.answers["echo ready"] = ["ready"]
    adb.answers["gunzip"] = [(1, "error: closed"), twrp.STREAM_OK]
    adb.answers["md5sum"] = [md5(data=b"old"), md5(data=b"new")]
    twrp.write_system(
        blocks=2, slices=slices, system=system, want=md5(data=b"new")[:32]
    )
    assert adb.sent == [b"".join(path.read_bytes() for path in slices)] * 3
    assert len(adb.commands(holding="wait-for-recovery")) == 2
    assert f"dd if={system} bs=4096 count=2" in adb.commands(holding="md5sum")[0]


def test_toybox_writes_a_staged_image_without_truncating(
    *, adb: FakeAdb, image: pathlib.Path
) -> None:
    twrp.SESSION.dd = "toybox dd"
    adb.answers["md5sum"] = [hashed(data=b"old"), hashed(data=image.read_bytes())]
    adb.answers["of=" + twrp.DISK] = ["written"]
    adb.answers["flushed"] = ["flushed"]
    twrp.write(estimate=5, label="table", path=image, sector=8)
    (written,) = adb.commands(holding="of=" + twrp.DISK)
    assert written.startswith("toybox dd if=")
    assert "bs=4096 seek=1 conv=notrunc && rm -f" in written


def test_twrp_is_ready_once_it_runs_with_mtp(*, adb: FakeAdb) -> None:
    adb.answers["ro.twrp.version"] = ["", "3.7.0_9-0"]
    adb.answers["sys.usb.config"] = ["mtp,adb"]
    twrp.wait_for_twrp()
    assert len(adb.commands(holding="ro.twrp.version")) == 2


def test_twrp_that_does_not_finish_starting_stops_it(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = iter(range(0, 1000, 20))
    monkeypatch.setattr(name="monotonic", target=time, value=lambda: next(clock))
    adb.answers["ro.twrp.version"] = ["3.7.0_9-0"]
    adb.answers["sys.usb.config"] = ["adb"]
    with pytest.raises(FatalError, match="within 30 seconds") as stopped:
        twrp.wait_for_twrp()
    assert f"To retry, {twrp.replug()}" in stopped.value.message


def test_twrp_that_never_comes_up_stops_it(*, adb: FakeAdb) -> None:
    adb.answers["wait-for-recovery"] = [
        subprocess.TimeoutExpired(cmd=["adb"], timeout=300)
    ]
    with pytest.raises(FatalError, match="within 5 minutes") as stopped:
        twrp.wait_for_twrp()
    assert f"To retry, {twrp.replug()}" in stopped.value.message
