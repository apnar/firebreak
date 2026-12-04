from __future__ import annotations

import json
import os
import subprocess
from typing import TYPE_CHECKING

import pytest
from conftest import HERE, WORK, dot, firebreak, verdict

if TYPE_CHECKING:
    import pathlib


def route(
    *,
    arguments: list[str],
    device: str,
    out: pathlib.Path,
    start: str,
    stock: str | None = None,
) -> tuple[int, str]:
    chosen = {"STOCK": stock} if stock else {}
    ran = subprocess.run(
        ["timeout", "3600", str(HERE / "run.sh"), str(out), *arguments],
        capture_output=True,
        check=False,
        env={**os.environ, "DEVICE": device, "START": start, **chosen},
        stdin=subprocess.DEVNULL,
        text=True,
    )
    log = out.with_name(out.name + ".log")
    said = log.read_text(encoding="utf-8") if log.is_file() else ""
    return ran.returncode, said + ran.stderr


@pytest.mark.donut
def test_a_donut_unlock_catches_the_bootrom_through_windows_usb_cache(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    monkeypatch.setenv("FIREBREAK_SIM_DEVICES_SECONDS", "2")
    monkeypatch.setenv("FIREBREAK_SIM_HANDOFF", "1")
    monkeypatch.setenv("FIREBREAK_SIM_SPEED", "1")
    monkeypatch.setenv("FIREBREAK_SIM_USB_CACHE", "10")
    status, said = route(
        arguments=["unlock", "--device", "donut"],
        device="donut",
        out=tmp_path / "run",
        start="unplugged",
    )
    assert status == 0, verdict(said=said)
    assert "is rooted: Fire OS 6" in said, verdict(said=said)
    trace = [
        json.loads(line)
        for line in (tmp_path / "run.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    held = [entry for entry in trace if entry.get("into") == "held"]
    assert held, "the donut was never held into its bootrom"
    assert all(entry["outcome"]["handoff"] for entry in held)
    assert {"argv": ["handoff"], "tool": "bootrom"} not in [
        {"argv": entry.get("argv"), "tool": entry.get("tool")} for entry in trace
    ]


@pytest.mark.parametrize(
    argnames=("device", "userdata"),
    argvalues=[
        pytest.param("cronos", 16, id="cronos", marks=pytest.mark.cronos),
        pytest.param("rook", 13, id="rook", marks=pytest.mark.rook),
    ],
)
def test_a_one_slot_backup_restores_its_userdata_alone(
    *, device: str, tmp_path: pathlib.Path, userdata: int
) -> None:
    backup = tmp_path / "backup"
    status, said = route(
        arguments=["backup", str(backup)],
        device=device,
        out=tmp_path / "backup-run",
        start="twrp",
    )
    assert status == 0, verdict(said=said)
    assert "is backed up to" in said, verdict(said=said)
    status, said = route(
        arguments=["restore", "--force", "--only-userdata", str(backup)],
        device=device,
        out=tmp_path / "restore-run",
        start="fastboot",
    )
    assert status == 0, verdict(said=said)
    assert "userdata holds the bytes of" in said, verdict(said=said)
    trace = [
        " ".join(entry.get("argv", []))
        for entry in map(
            json.loads,
            (tmp_path / "restore-run.jsonl").read_text(encoding="utf-8").splitlines(),
        )
    ]
    assert any(
        "gunzip" in command and f"of=/dev/block/mmcblk0p{userdata} " in command
        for command in trace
    ), verdict(said=said)
    assert not [command for command in trace if "mmcblk0boot0" in command]


@pytest.mark.parametrize(
    argnames=("device", "stock", "rooted"),
    argvalues=[
        pytest.param(
            "cronos",
            "8892",
            "Fire OS 6575.1",
            id="cronos",
            marks=pytest.mark.cronos,
        ),
        pytest.param(
            "rook", "5.5.6.9-9181", "Fire OS 5.5.6.9", id="rook", marks=pytest.mark.rook
        ),
    ],
)
@pytest.mark.usefixtures("simulated")
def test_a_one_slot_goes_to_stock_with_its_preloader_last_and_unlocks_again(
    *, device: str, rooted: str, stock: str, tmp_path: pathlib.Path
) -> None:
    created = dot(
        "create", "--device", device, "--runner", str(os.getpid()), "--start", "twrp"
    )
    assert created.returncode == 0, created.stdout + created.stderr
    trace = WORK / "trace.jsonl"
    said = firebreak(
        arguments=["stock", "--force"], log=tmp_path / "stock.log", seconds=1800
    )
    assert f"Stock {stock} is written" in said, verdict(said=said)
    stocked = len(trace.read_bytes())
    commands = [
        " ".join(entry.get("argv", []))
        for entry in map(json.loads, trace.read_text(encoding="utf-8").splitlines())
    ]
    boot0 = [
        command.split("seek=")[1].split()[0]
        for command in commands
        if "of=/dev/block/mmcblk0boot0" in command
    ]
    assert boot0 == ["520", "4", "8", "0"], verdict(said=said)
    said = firebreak(arguments=["unlock"], log=tmp_path / "unlock.log", seconds=1800)
    assert f"is rooted: {rooted}" in said, verdict(said=said)
    dot("halt")
    assert b"fastbrick.img" in trace.read_bytes()[stocked:]


@pytest.mark.radar
def test_a_radar_backup_restores_onto_the_echo_it_came_from(
    *, tmp_path: pathlib.Path
) -> None:
    backup = tmp_path / "backup"
    status, said = route(
        arguments=["backup", str(backup)],
        device="radar",
        out=tmp_path / "backup-run",
        start="twrp",
    )
    assert status == 0, verdict(said=said)
    assert "is backed up to" in said, verdict(said=said)
    status, said = route(
        arguments=["restore", "--force", str(backup)],
        device="radar",
        out=tmp_path / "restore-run",
        start="fastboot",
    )
    assert status == 0, verdict(said=said)
    assert "holds the bytes of" in said, verdict(said=said)


@pytest.mark.rook
def test_a_rook_on_an_older_build_gets_the_pinned_system(
    *, tmp_path: pathlib.Path
) -> None:
    status, said = route(
        arguments=["unlock", "--force"],
        device="rook",
        out=tmp_path / "run",
        start="fastboot",
        stock="690917620",
    )
    assert status == 0, verdict(said=said)
    assert "writing build 690918120's /system" in said, verdict(said=said)
    assert "is rooted: Fire OS 5.5.6.9 (690918120)" in said, verdict(said=said)


@pytest.mark.parametrize(
    argnames=("device", "start", "arguments", "wants"),
    argvalues=[
        pytest.param(
            "biscuit",
            "fastboot",
            ["unlock"],
            ("installing Fire OS 6 8888, second slot", "is rooted: Fire OS 6"),
            id="biscuit-unlock",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "biscuit",
            "twrp",
            ["stock"],
            ("Stock 8888 is written",),
            id="biscuit-stock",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "radar",
            "fastboot",
            ["unlock"],
            ("installing Fire OS 6 8888, second slot", "is rooted: Fire OS 6"),
            id="radar-unlock",
            marks=pytest.mark.radar,
        ),
        pytest.param(
            "donut",
            "stock-booted",
            ["unlock"],
            ("installing Fire OS 6 8888, second slot", "is rooted: Fire OS 6"),
            id="donut-unlock",
            marks=pytest.mark.donut,
        ),
        pytest.param(
            "biscuit",
            "fireos5",
            ["unlock", "--force"],
            ("installing Fire OS 6 8888, second slot", "is rooted: Fire OS 6"),
            id="biscuit-fireos5-move",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "biscuit",
            "fastboot",
            ["unlock", "--factory-reset", "--force"],
            ("installing Fire OS 6 8888, second slot", "is rooted: Fire OS 6"),
            id="biscuit-factory-reset",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "biscuit",
            "twrp",
            ["unlock", "--insecure-adb", "--force"],
            ("is rooted: Fire OS 6", "with root adb, open to any computer."),
            id="biscuit-insecure-adb",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "donut",
            "twrp",
            ["stock"],
            ("runs stock 8888.",),
            id="donut-stock",
            marks=pytest.mark.donut,
        ),
        pytest.param(
            "cronos",
            "fastboot",
            ["unlock"],
            (
                "unlocking with amonet-cronos-v2.0.2",
                "is rooted: Fire OS 6575.1",
                "the update hosts blocked",
            ),
            id="cronos-unlock",
            marks=pytest.mark.cronos,
        ),
        pytest.param(
            "cronos",
            "twrp",
            ["unlock", "--factory-reset", "--force"],
            ("wiping cache and data", "is rooted: Fire OS 6575.1"),
            id="cronos-factory-reset",
            marks=pytest.mark.cronos,
        ),
        pytest.param(
            "rook",
            "fastboot",
            ["unlock"],
            (
                "unlocking with amonet-rook-v2.0.0",
                "is rooted: Fire OS 5.5.6.9",
                "the update hosts blocked",
            ),
            id="rook-unlock",
            marks=pytest.mark.rook,
        ),
        pytest.param(
            "rook",
            "twrp",
            ["unlock", "--factory-reset", "--force"],
            ("wiping cache and data", "is rooted: Fire OS 5.5.6.9"),
            id="rook-factory-reset",
            marks=pytest.mark.rook,
        ),
        pytest.param(
            "rook",
            "fastboot",
            ["unlock", "--insecure-adb"],
            (
                "is rooted: Fire OS 5.5.6.9",
                "the update hosts blocked, open to any computer.",
            ),
            id="rook-insecure-adb",
            marks=pytest.mark.rook,
        ),
    ],
)
def test_a_route_reaches_its_target(
    *,
    arguments: list[str],
    device: str,
    start: str,
    tmp_path: pathlib.Path,
    wants: tuple[str, ...],
) -> None:
    status, said = route(
        arguments=arguments, device=device, out=tmp_path / "run", start=start
    )
    assert status == 0, verdict(said=said)
    for want in wants:
        assert want in said, verdict(said=said)
    assert "did not read back as erased" not in " ".join(said.split()), verdict(
        said=said
    )


@pytest.mark.biscuit
@pytest.mark.usefixtures("simulated")
def test_a_twrp_after_a_fireos5_unlock_ends_on_the_stock_table(
    *, tmp_path: pathlib.Path
) -> None:
    created = dot(
        "create",
        "--device",
        "biscuit",
        "--runner",
        str(os.getpid()),
        "--start",
        "fastboot",
    )
    assert created.returncode == 0, created.stdout + created.stderr
    said = firebreak(
        arguments=["unlock", "fireos5"], log=tmp_path / "unlock.log", seconds=1800
    )
    assert "is rooted: Fire OS 5.5.5.4" in said, verdict(said=said)
    said = firebreak(arguments=["fastboot"], log=tmp_path / "fastboot.log", seconds=600)
    assert "is in stock fastboot." in said, verdict(said=said)
    said = firebreak(
        arguments=["twrp", "--force"], log=tmp_path / "twrp.log", seconds=600
    )
    assert "unlocking with amonet-biscuit-v2.0.1" in said, verdict(said=said)
    assert "is in TWRP." in said, verdict(said=said)
    table = tmp_path / "table"
    dumped = dot("table", str(table))
    assert dumped.returncode == 0, dumped.stdout + dumped.stderr
    assert table.stat().st_size, verdict(said=said)
    assert "boot_a_x".encode("utf-16-le") not in table.read_bytes(), verdict(said=said)


@pytest.mark.biscuit
@pytest.mark.usefixtures("simulated")
def test_an_unlock_after_a_stock_write_takes_the_new_lks_fastbrick(
    *, tmp_path: pathlib.Path
) -> None:
    created = dot(
        "create",
        "--device",
        "biscuit",
        "--runner",
        str(os.getpid()),
        "--start",
        "twrp",
        "--stock",
        "8146",
    )
    assert created.returncode == 0, created.stdout + created.stderr
    trace = WORK / "trace.jsonl"
    said = firebreak(arguments=["stock"], log=tmp_path / "stock.log", seconds=1800)
    assert "Stock 8888 is written" in said, verdict(said=said)
    stocked = len(trace.read_bytes())
    said = firebreak(arguments=["unlock"], log=tmp_path / "unlock.log", seconds=1800)
    assert "is rooted: Fire OS 6" in said, verdict(said=said)
    dot("halt")
    unlocked = trace.read_bytes()[stocked:]
    assert b"fastbrick-20260617.img" in unlocked
    assert b"fastbrick-20221007.img" not in unlocked


@pytest.mark.parametrize(
    argnames=("device", "stock", "installed"),
    argvalues=[
        pytest.param(
            "biscuit",
            "8146",
            "8888",
            id="biscuit-8146-unlock",
            marks=pytest.mark.biscuit,
        ),
        pytest.param(
            "radar", "6436", "8888", id="radar-6436-unlock", marks=pytest.mark.radar
        ),
    ],
)
def test_an_unlock_from_an_older_stock_installs_fire_os_6(
    *, device: str, installed: str, stock: str, tmp_path: pathlib.Path
) -> None:
    status, said = route(
        arguments=["unlock"],
        device=device,
        out=tmp_path / "run",
        start="fastboot",
        stock=stock,
    )
    assert status == 0, verdict(said=said)
    assert f"installing Fire OS 6 {installed}, second slot" in said, verdict(said=said)
    assert "is rooted: Fire OS 6" in said, verdict(said=said)
