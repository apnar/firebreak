from __future__ import annotations

import dataclasses
import hashlib
import subprocess
import types
from typing import TYPE_CHECKING

import pytest

from firebreak.devices import (
    BISCUIT,
    CROWN,
    DONUT,
    KAMAKIRI_UNLOCKS,
    RADAR,
    TARGETS,
    biscuit,
    radar,
)
from firebreak.run import unlock
from firebreak.ui import FatalError

if TYPE_CHECKING:
    import pathlib

    from conftest import FakeAdb

LK = {"stock": b"S" * 241664, "v1.1.0": b"1" * 372368, "v2.0.0": b"2" * 359744}


def brick(
    *,
    adb: FakeAdb,
    little_kernel: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    adb.answers["product"] = ["product: BISCUIT"]
    adb.answers["lk_build_desc"] = [f"lk_build_desc: {little_kernel}"]
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)


def guard(
    *, monkeypatch: pytest.MonkeyPatch, slots: dict[str, bytes], tmp_path: pathlib.Path
) -> list[str]:
    read: list[str] = []
    numbers = {"lk_a": 3, "lk_b": 5}
    held = {f"{unlock.DISK}p{numbers[slot]}": data for slot, data in slots.items()}
    releases = {
        biscuit.V1_1_0_SOURCE.name: LK["v1.1.0"],
        biscuit.V2_0_1_SOURCE.name: LK["v2.0.0"],
    }

    def unpacked(*, download: object) -> pathlib.Path:
        root = tmp_path / download.name
        (root / "bin").mkdir(exist_ok=True, parents=True)
        (root / "bin" / "lk.bin").write_bytes(releases[download.name])
        return root

    def shell(*, command: str, timeout: float) -> str:
        del timeout
        node = command.split(sep=" ")[2]
        size = int(command.split(sep="bs=")[1].split(maxsplit=1, sep=" ")[0])
        read.append(node)
        data = held[node][:size]
        return f"{hashlib.md5(data, usedforsecurity=False).hexdigest()}  -"

    monkeypatch.setattr(name="adb_shell", target=unlock, value=shell)
    monkeypatch.setattr(
        name="partitions",
        target=unlock,
        value=lambda: {slot: (numbers[slot], 0, 0) for slot in slots},
    )
    monkeypatch.setattr(name="unpack", target=unlock, value=unpacked)
    unlock.amonet_chain()
    return read


@pytest.mark.parametrize(
    "little_kernel", ["abcdef0-20170101_000000", "ae269a7b-20170719_072038"]
)
def test_a_bootloader_older_than_the_newest_known_is_let_through(
    *, little_kernel: str
) -> None:
    assert unlock.newer_than_known(little_kernel=little_kernel) is None


def test_a_device_that_lists_no_bootloader_refuses_the_one_it_is_given(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    crowned = dataclasses.replace(radar.CONFIG.targets[0], device=CROWN)
    monkeypatch.setattr(name="target", target=unlock.ARGUMENTS, value=crowned)
    assert not unlock.LK_VALUES[CROWN]
    with pytest.raises(
        FatalError,
        match=r"firebreak cannot unlock any Echo Show 8 \(1st Generation\) yet",
    ):
        unlock.newer_than_known(little_kernel="f379dba-20170906_000423")


def test_a_donut_chain_passes_when_expdb_holds_the_unlock_s_own_bootloader(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    kaeru = tmp_path / "bin" / "kaeru-donut.bin"
    kaeru.parent.mkdir(parents=True)
    kaeru.write_bytes(b"kaeru" * 100)
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="current_device", target=unlock, value=lambda: DONUT)
    monkeypatch.setattr(
        name="partitions", target=unlock, value=lambda: {"expdb": (12, 34)}
    )
    monkeypatch.setattr(name="written_already", target=unlock, value=lambda **_: True)
    unlock.kaeru_chain(unlock=KAMAKIRI_UNLOCKS[DONUT])


def test_a_donut_chain_refuses_a_device_that_is_not_unlocked(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    kaeru = tmp_path / "bin" / "kaeru-donut.bin"
    kaeru.parent.mkdir(parents=True)
    kaeru.write_bytes(b"kaeru")
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="current_device", target=unlock, value=lambda: DONUT)
    monkeypatch.setattr(
        name="partitions", target=unlock, value=lambda: {"expdb": (12, 34)}
    )
    monkeypatch.setattr(name="written_already", target=unlock, value=lambda **_: False)
    with pytest.raises(expected_exception=FatalError, match="is not unlocked"):
        unlock.kaeru_chain(unlock=KAMAKIRI_UNLOCKS[DONUT])


def test_a_donut_chain_says_when_the_table_has_no_expdb(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="current_device", target=unlock, value=lambda: DONUT)
    monkeypatch.setattr(name="partitions", target=unlock, value=dict)
    with pytest.raises(expected_exception=FatalError, match="has no expdb"):
        unlock.kaeru_chain(unlock=KAMAKIRI_UNLOCKS[DONUT])


def test_a_donut_recovery_stage_flashes_the_twrp_its_plan_declares(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    ran: list[list[str]] = []
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="current_device", target=unlock, value=lambda: DONUT)
    monkeypatch.setattr(name="unlocked_fastboot", target=unlock, value=lambda: True)
    monkeypatch.setattr(
        name="run",
        target=unlock,
        value=lambda **options: ran.append([
            str(word) for word in options["arguments"]
        ]),
    )
    assert unlock.stage_kamakiri_recovery() is True
    assert ran[0][:5] == ["fastboot", "-S", "256M", "flash", "recovery"]
    assert ran[0][5].endswith("twrp-donut.img")
    assert ran[1] == ["fastboot", "reboot", "recovery"]


def test_a_donut_recovery_stage_waits_for_an_unlocked_fastboot(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="unlocked_fastboot", target=unlock, value=lambda: False)
    assert unlock.stage_kamakiri_recovery() is False


@pytest.mark.parametrize(
    ("answers", "message"),
    [
        ({"unlock_status": "false"}, "not in amonet's fastboot"),
        (
            {
                "lk_build_desc": "63cb91b-20221007_073612",
                "product": "RADAR",
                "unlock_status": "true",
            },
            "reports 'RADAR', not BISCUIT, so nothing was written. fireos6 is for",
        ),
        (
            {
                "lk_build_desc": "63cb91b-20221007_072309",
                "product": "",
                "unlock_status": "true",
            },
            "reports no product, so nothing was written. Run",
        ),
        (
            {"lk_build_desc": "", "product": "BISCUIT", "unlock_status": "true"},
            "did not report its bootloader version; boot0 was not erased",
        ),
        (
            {
                "lk_build_desc": "f379dba-20170906_000423",
                "product": "BISCUIT",
                "unlock_status": "true",
            },
            "already runs the bootloader this would write",
        ),
    ],
)
def test_a_downgrade_checks_the_dot_before_it_erases_boot0(
    *,
    answers: dict[str, str],
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: answers.get(o["name"], "")
    )
    monkeypatch.setattr(
        name="bootrom_step", target=unlock, value=lambda **_: pytest.fail("erased")
    )
    with pytest.raises(FatalError, match=message):
        unlock.stage_downgrade()


def test_a_downgrade_erases_boot0_through_fastboot(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    stepped: list[dict[str, object]] = []
    answers = {
        "lk_build_desc": "beb022a-20211202_231918",
        "product": "BISCUIT",
        "unlock_status": "true",
    }
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: answers[o["name"]]
    )
    monkeypatch.setattr(
        name="bootrom_step", target=unlock, value=lambda **o: stepped.append(o)
    )
    monkeypatch.setattr(
        name="stage_fireos5_recovery", target=unlock, value=lambda: True
    )
    assert unlock.stage_downgrade() is True
    assert stepped[0]["erase"] is unlock.erase_by_fastboot
    assert stepped[0]["payload"] == tmp_path / "brom-payload" / "build" / "payload.bin"


def test_a_downgrade_from_amonet_s_own_bootloader_takes_the_twrp_route(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    reached: list[str] = []
    answers = {
        "lk_build_desc": biscuit.AMONET_V2_LK,
        "product": "BISCUIT",
        "unlock_status": "true",
    }
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: answers[o["name"]]
    )
    monkeypatch.setattr(
        name="bootrom_step", target=unlock, value=lambda **_: pytest.fail("erased")
    )
    monkeypatch.setattr(
        name="stage_amonet_recovery",
        target=unlock,
        value=lambda: reached.append("v2 recovery") or True,
    )
    assert unlock.stage_downgrade() is False
    assert reached == ["v2 recovery"]


def test_a_downgrade_that_meets_a_locked_fastboot_returns_false(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    answers = {
        "lk_build_desc": "beb022a-20211202_231918",
        "product": "BISCUIT",
        "unlock_status": "true",
    }
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: answers[o["name"]]
    )
    monkeypatch.setattr(name="bootrom_step", target=unlock, value=lambda **_: True)
    monkeypatch.setattr(name="amonet_payload", target=unlock, value=lambda: tmp_path)
    monkeypatch.setattr(
        name="stage_fireos5_recovery", target=unlock, value=lambda: False
    )
    assert unlock.stage_downgrade() is False


def test_a_fastboot_that_never_says_whether_it_is_unlocked_stops_cleanly(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: asked.append(o["name"]) or ""
    )
    monkeypatch.setattr(name="sleep", target=unlock.time, value=lambda _: None)
    monkeypatch.setattr(
        name="run", target=unlock, value=lambda **_: pytest.fail("flashed")
    )
    with pytest.raises(FatalError, match="did not say whether it is unlocked"):
        unlock.stage_fireos5_recovery()
    assert asked == ["unlock_status"] * unlock.PUSH_TRIES


@pytest.mark.parametrize(
    ("product", "little_kernel", "preloader", "message"),
    [
        ("product: crown", "x", "", "reports 'crown', not BISCUIT"),
        (
            "product: BISCUIT",
            "",
            "pl_build_desc: bd7ae89-20221003_215949",
            "reported the preloader version but not the bootloader",
        ),
        (
            "product: BISCUIT",
            "abcdef0-20991231_235959",
            "",
            "is newer than any firebreak knows how to unlock",
        ),
        (
            "product: BISCUIT",
            "abcdef0-20260617_045829",
            "",
            "is newer than any firebreak knows how to unlock",
        ),
        (
            "product: BISCUIT",
            "abcdef0-20991231_235959-dirty",
            "",
            "did not report a bootloader version firebreak can read",
        ),
    ],
)
def test_a_fastbrick_checks_the_dot_before_it_flashes(  # ruff: ignore[too-many-arguments]
    *,
    adb: FakeAdb,
    little_kernel: str,
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    preloader: str,
    product: str,
    tmp_path: pathlib.Path,
) -> None:
    brick(
        adb=adb, little_kernel=little_kernel, monkeypatch=monkeypatch, tmp_path=tmp_path
    )
    adb.answers["product"] = [product]
    adb.answers["pl_build_desc"] = [preloader]
    with pytest.raises(FatalError, match=message):
        unlock.stage_fastbrick()
    assert adb.commands(holding="brick") == []


def test_a_fastbrick_refuses_an_echo_that_is_not_the_target_s_device(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    brick(
        adb=adb,
        little_kernel="63cb91b-20221007_073612",
        monkeypatch=monkeypatch,
        tmp_path=tmp_path,
    )
    monkeypatch.setattr(
        name="target", target=unlock.ARGUMENTS, value=TARGETS[RADAR]["fireos6"]
    )
    with pytest.raises(FatalError, match="not RADAR"):
        unlock.stage_fastbrick()
    assert adb.commands(holding="brick") == []


@pytest.mark.parametrize(
    ("fields", "hint"),
    [
        ({"short_gesture": "", "thread": "https://xda"}, False),
        ({"short_gesture": "Short it.", "thread": ""}, True),
    ],
)
def test_a_fastbrick_that_does_not_start_suggests_only_what_the_device_has(
    *,
    adb: FakeAdb,
    fields: dict[str, str],
    hint: bool,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    device = dataclasses.replace(BISCUIT, **fields)
    monkeypatch.setattr(name="current_device", target=unlock, value=lambda: device)
    monkeypatch.setattr(
        name="FASTBRICKS", target=unlock, value={device: unlock.FASTBRICKS[BISCUIT]}
    )
    monkeypatch.setattr(
        name="LK_VALUES", target=unlock, value={device: unlock.LK_VALUES[BISCUIT]}
    )
    brick(
        adb=adb,
        little_kernel="f379dba-20170906_000423",
        monkeypatch=monkeypatch,
        tmp_path=tmp_path,
    )
    adb.answers["fastbrick.img"] = ["FAILED (remote: 'unknown')"]
    with pytest.raises(FatalError) as stopped:
        unlock.stage_fastbrick()
    assert ("`firebreak short" in stopped.value.message) is hint
    assert "https://xda" not in stopped.value.message


@pytest.mark.parametrize(
    ("said", "message"),
    [
        ("FAILED (remote: 'eMMC-RO')", "eMMC is read-only"),
        ("FAILED (remote: 'Device mismatch')", "refused this device"),
        ("FAILED (remote: 'unknown')", "did not start on the bootloader"),
    ],
)
def test_a_fastbrick_that_fails_leaves_the_dot_unmodified(
    *,
    adb: FakeAdb,
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    said: str,
    tmp_path: pathlib.Path,
) -> None:
    brick(
        adb=adb,
        little_kernel="f379dba-20170906_000423",
        monkeypatch=monkeypatch,
        tmp_path=tmp_path,
    )
    adb.answers["fastbrick.img"] = [said]
    with pytest.raises(FatalError, match=message) as stopped:
        unlock.stage_fastbrick()
    assert "not modified" in stopped.value.message
    if "did not start" in message:
        assert "`firebreak short --device biscuit`" in stopped.value.message
        assert "xdaforums.com" in stopped.value.message


def test_a_fastbrick_whose_timeout_says_nothing_still_started(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    brick(
        adb=adb,
        little_kernel="f379dba-20170906_000423",
        monkeypatch=monkeypatch,
        tmp_path=tmp_path,
    )
    adb.answers["fastbrick.img"] = [
        subprocess.TimeoutExpired(cmd="fastboot", timeout=8)
    ]
    unlock.stage_fastbrick()


def test_a_locked_fastboot_after_the_v2_chain_is_left_for_its_own_stage(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="getvar", target=unlock, value=lambda **_: "false")
    monkeypatch.setattr(
        name="run", target=unlock, value=lambda **_: pytest.fail("flashed")
    )
    assert unlock.stage_amonet_recovery() is False


def test_a_locked_fastboot_is_left_for_its_own_stage(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ran: list[list[object]] = []
    monkeypatch.setattr(name="getvar", target=unlock, value=lambda **_: "false")
    monkeypatch.setattr(
        name="run",
        target=unlock,
        value=lambda **options: ran.append(options["arguments"]),
    )
    assert unlock.stage_fireos5_recovery() is False
    assert ran == []
    assert "locked fastboot" in capsys.readouterr().out


def test_a_too_new_bootloader_names_the_device_and_the_lk(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(FatalError) as caught:
        unlock.newer_than_known(little_kernel="abcdef0-20991231_235959")
    assert caught.value.message == (
        "firebreak cannot unlock this Echo Dot (2nd Generation) from fastboot. LK"
        " abcdef0-20991231_235959 is newer than any firebreak knows how to unlock."
        " `firebreak short --device biscuit` holds its bootrom instead, and the"
        " run after that unlocks it from there."
    )
    monkeypatch.setattr(
        name="target", target=unlock.ARGUMENTS, value=TARGETS[RADAR]["fireos6"]
    )
    with pytest.raises(FatalError) as refused:
        unlock.newer_than_known(little_kernel="abcdef0-20991231_235959")
    assert "Echo (2nd Generation)" in refused.value.message
    assert "`firebreak short --device radar`" in refused.value.message


def test_a_v2_fastboot_that_refuses_the_restart_names_the_button(
    *,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    monkeypatch.setattr(name="getvar", target=unlock, value=lambda **_: "true")
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="in_fastboot", target=unlock, value=lambda: True)
    monkeypatch.setattr(
        name="run",
        target=unlock,
        value=lambda **_: types.SimpleNamespace(returncode=1, stdout=""),
    )
    assert unlock.stage_amonet_recovery() is False
    assert "hold the + button" in " ".join(capsys.readouterr().out.split())


def test_an_lk_read_answered_after_a_reconnect_is_used(
    *, adb: FakeAdb, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "lk.bin").write_bytes(LK["v2.0.0"])
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="reconnect", target=unlock, value=lambda **_: None)
    want = hashlib.md5(LK["v2.0.0"], usedforsecurity=False).hexdigest()
    adb.answers["md5sum"] = ["", f"{want}  -"]
    assert unlock.amonet_lk(node=f"{unlock.DISK}p3") is True


@pytest.mark.parametrize(
    ("said", "message"),
    [
        ("", "did not answer with an md5 of its first"),
        ("1234  -", "did not answer with an md5 of its first"),
    ],
)
def test_an_lk_read_that_never_answers_stops_before_anything_is_written(
    *,
    adb: FakeAdb,
    message: str,
    monkeypatch: pytest.MonkeyPatch,
    said: str,
    tmp_path: pathlib.Path,
) -> None:
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "lk.bin").write_bytes(LK["v2.0.0"])
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    reconnected: list[str] = []
    monkeypatch.setattr(
        name="reconnect", target=unlock, value=lambda **o: reconnected.append(o)
    )
    adb.answers["md5sum"] = [said]
    with pytest.raises(FatalError, match=message):
        unlock.amonet_lk(node=f"{unlock.DISK}p3")
    assert len(reconnected) == unlock.PUSH_TRIES - 1
    assert len(adb.commands(holding="md5sum")) == unlock.PUSH_TRIES


def test_an_unlocked_fastboot_takes_v1_1_0_to_its_recovery(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    ran: list[list[object]] = []
    monkeypatch.setattr(name="getvar", target=unlock, value=lambda **_: "true")
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(
        name="fetch", target=unlock, value=lambda **_: tmp_path / "twrp"
    )
    monkeypatch.setattr(
        name="run",
        target=unlock,
        value=lambda **options: ran.append(options["arguments"]),
    )
    assert unlock.stage_fireos5_recovery() is True
    assert [words[1:4] for words in ran] == [
        ["-S", "256M", "flash"],
        ["-S", "256M", "flash"],
        ["oem", "reboot-recovery"],
    ]


def test_an_unlocked_fastboot_takes_v2_to_its_own_twrp(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    ran: list[list[object]] = []

    def ask(**options: object) -> types.SimpleNamespace:
        ran.append(options["arguments"])
        return types.SimpleNamespace(returncode=0, stdout="")

    answers = {"lk_build_desc": biscuit.AMONET_V2_LK, "unlock_status": "true"}
    monkeypatch.setattr(
        name="getvar", target=unlock, value=lambda **o: answers[o["name"]]
    )
    monkeypatch.setattr(name="unpack", target=unlock, value=lambda **_: tmp_path)
    monkeypatch.setattr(name="run", target=unlock, value=ask)
    assert unlock.stage_amonet_recovery() is True
    assert [words[1:] for words in ran] == [
        ["-S", "256M", "flash", "recovery", "bin/twrp.img"],
        ["oem", "reboot-recovery"],
    ]


def test_erasing_boot0_reboots_the_dot(*, adb: FakeAdb) -> None:
    assert unlock.erase_by_fastboot() == ""
    assert [words[1:] for words in adb.asked] == [["erase", "boot0"], ["reboot"]]


def test_erasing_boot0_that_fails_leaves_no_marker(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    unlock.SESSION.boot0_erased = True
    answers = iter([1, 0, 1])
    monkeypatch.setattr(
        name="run",
        target=unlock,
        value=lambda **_: types.SimpleNamespace(returncode=next(answers), stdout="no"),
    )
    assert unlock.erase_by_fastboot().startswith("fastboot erase boot0 failed")
    assert unlock.SESSION.boot0_erased is False
    unlock.SESSION.boot0_erased = True
    assert unlock.erase_by_fastboot().startswith("`fastboot reboot` failed")
    assert unlock.SESSION.boot0_erased is True


def test_the_amonet_sources_are_the_device_s_own(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert unlock.amonet_sources() == (biscuit.V2_0_1_SOURCE, biscuit.V1_1_0_SOURCE)
    monkeypatch.setattr(
        name="target", target=unlock.ARGUMENTS, value=TARGETS[RADAR]["fireos6"]
    )
    assert unlock.amonet_sources() == (radar.SOURCE,)


def test_the_bootrom_payload_comes_from_whichever_device_is_known(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    unpacked: list[object] = []
    monkeypatch.setattr(
        name="unpack",
        target=unlock,
        value=lambda *, download: (unpacked.append(download), tmp_path)[1],
    )
    assert unlock.amonet_payload().parts[-3:] == (
        "brom-payload",
        "build",
        "payload.bin",
    )
    monkeypatch.setattr(
        name="target", target=unlock.ARGUMENTS, value=TARGETS[RADAR]["fireos6"]
    )
    unlock.amonet_payload()
    monkeypatch.setattr(name="target", target=unlock.ARGUMENTS, value="")
    monkeypatch.setattr(name="device", target=unlock.SESSION, value=RADAR)
    unlock.amonet_payload()
    monkeypatch.setattr(name="device", target=unlock.SESSION, value=CROWN)
    unlock.amonet_payload()
    assert unpacked == [
        biscuit.V2_0_1_SOURCE,
        radar.SOURCE,
        radar.SOURCE,
        biscuit.V2_0_1_SOURCE,
    ]


def test_the_fastbrick_knows_only_the_bootloaders_the_device_lists() -> None:
    assert {
        "0e1d0d9-20161018_220224",
        "f379dba-20170906_000423",
        "a828f29-20210822_210511",
        "beb022a-20211202_231918",
        "41fb3ce-20221007_151724",
        "63cb91b-20221007_072309",
        "2c3569d-20260617_045829",
    } == biscuit.CONFIG.lk_values
    assert {
        "2c3569d-20260617_051433",
        "41fb3ce-20221007_153017",
        "59779ca-20220524_183401",
        "63cb91b-20221007_073612",
    } == radar.CONFIG.lk_values
    assert radar.CONFIG.fastbrick.fastbricks.keys() <= radar.CONFIG.lk_values
    assert biscuit.CONFIG.fastbrick.fastbricks.keys() <= biscuit.CONFIG.lk_values


@pytest.mark.parametrize(
    ("little_kernel", "image"),
    [
        ("59779ca-20220524_183401", "bin/fastbrick-20220524.img"),
        ("63cb91b-20221007_073612", "bin/fastbrick-20221007.img"),
        ("2c3569d-20260617_051433", "bin/fastbrick-20260617.img"),
        ("41fb3ce-20221007_153017", "bin/fastbrick.img"),
    ],
)
def test_the_fastbrick_picks_an_echo_s_own_image_for_its_bootloader(
    *,
    adb: FakeAdb,
    image: str,
    little_kernel: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    unpacked: list[object] = []

    def unpack(*, download: object) -> pathlib.Path:
        unpacked.append(download)
        return tmp_path

    brick(
        adb=adb, little_kernel=little_kernel, monkeypatch=monkeypatch, tmp_path=tmp_path
    )
    monkeypatch.setattr(name="unpack", target=unlock, value=unpack)
    monkeypatch.setattr(
        name="target", target=unlock.ARGUMENTS, value=TARGETS[RADAR]["fireos6"]
    )
    adb.answers["product"] = ["product: RADAR"]
    adb.answers[image] = [
        "Sending 'brick'",
        subprocess.TimeoutExpired(cmd="fastboot", output=b"Writing 'brick'", timeout=8),
    ]
    unlock.stage_fastbrick()
    assert len(adb.commands(holding=image)) == 2
    assert unpacked == [radar.SOURCE]


@pytest.mark.parametrize(
    ("little_kernel", "image"),
    [
        ("", "bin/fastbrick.img"),
        ("f379dba-20170906_000423", "bin/fastbrick.img"),
        ("a828f29-20210822_210511", "bin/fastbrick.img"),
        ("63cb91b-20221007_072309", "bin/fastbrick-20221007.img"),
        ("41fb3ce-20221007_151724", "bin/fastbrick-20221007.img"),
        ("2c3569d-20260617_045829", "bin/fastbrick-20260617.img"),
    ],
)
def test_the_fastbrick_picks_the_image_for_the_bootloader(
    *,
    adb: FakeAdb,
    image: str,
    little_kernel: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pathlib.Path,
) -> None:
    brick(
        adb=adb, little_kernel=little_kernel, monkeypatch=monkeypatch, tmp_path=tmp_path
    )
    adb.answers[image] = [
        "Sending 'brick'",
        subprocess.TimeoutExpired(cmd="fastboot", output=b"Writing 'brick'", timeout=8),
    ]
    unlock.stage_fastbrick()
    assert len(adb.commands(holding=image)) == 2
    assert unlock.PROGRESS.open


@pytest.mark.parametrize(argnames="name", argvalues=["lk_build_desc", "pl_build_desc"])
def test_the_fastbrick_refuses_a_fastboot_that_stopped_answering(
    *,
    adb: FakeAdb,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    tmp_path: pathlib.Path,
) -> None:
    brick(adb=adb, little_kernel="", monkeypatch=monkeypatch, tmp_path=tmp_path)
    adb.answers[name] = [
        subprocess.TimeoutExpired(cmd="fastboot", timeout=30),
    ]
    with pytest.raises(FatalError, match=f"did not answer what {name} is"):
        unlock.stage_fastbrick()
    assert adb.commands(holding="brick") == []


@pytest.mark.parametrize(
    ("little_kernel", "release"),
    [
        ("63cb91b-20221007_072309", "amonet-biscuit-v2.0.1"),
        ("2c3569d-20260617_045829", "amonet-biscuit-v2.0.1"),
        ("41fb3ce-20221007_151724", "amonet-biscuit-v2.0.0"),
    ],
)
def test_the_fastbrick_takes_the_payload_from_the_release_that_unlocks(
    *,
    little_kernel: str,
    monkeypatch: pytest.MonkeyPatch,
    release: str,
    tmp_path: pathlib.Path,
) -> None:
    taken: list[str] = []

    def unpacked(*, download: object) -> pathlib.Path:
        taken.append(getattr(download, "name", ""))
        return tmp_path

    monkeypatch.setattr(name="unpack", target=unlock, value=unpacked)
    unlocked = TARGETS[BISCUIT]["fireos6"].unlock
    assert unlocked is not None
    held, image, named = unlock.fastbrick_payload(
        little_kernel=little_kernel, unlock=unlocked
    )
    assert (held, image, named) == (
        tmp_path,
        unlocked.fastbricks[little_kernel],
        release,
    )
    assert taken == [release + ".zip"]


def test_the_guard_needs_both_slots(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    with pytest.raises(FatalError, match="has no lk_b"):
        guard(monkeypatch=monkeypatch, slots={"lk_a": LK["v2.0.0"]}, tmp_path=tmp_path)


@pytest.mark.parametrize(
    argnames=("slots", "nodes"),
    argvalues=[
        ({"lk_a": LK["v2.0.0"], "lk_b": LK["stock"]}, ["p3"]),
        ({"lk_a": LK["v1.1.0"], "lk_b": LK["stock"]}, ["p3", "p3"]),
        (
            {"lk_a": LK["v1.1.0"][:4096] + LK["v2.0.0"][4096:], "lk_b": LK["v2.0.0"]},
            ["p3", "p3", "p5"],
        ),
        (
            {"lk_a": LK["v2.0.0"][:4096] + LK["stock"][4096:], "lk_b": LK["v1.1.0"]},
            ["p3", "p3", "p5", "p5"],
        ),
    ],
    ids=["v2.0.0", "v1.1.0", "lk_a-torn", "lk_a-torn-over-stock"],
)
def test_the_guard_passes_an_amonet_lk_in_either_slot(
    *,
    monkeypatch: pytest.MonkeyPatch,
    nodes: list[str],
    slots: dict[str, bytes],
    tmp_path: pathlib.Path,
) -> None:
    read = guard(monkeypatch=monkeypatch, slots=slots, tmp_path=tmp_path)
    assert [node[len(unlock.DISK) :] for node in read] == nodes


def test_the_guard_refuses_a_stock_lk_in_both_slots(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    with pytest.raises(FatalError, match="neither lk_a nor lk_b"):
        guard(
            monkeypatch=monkeypatch,
            slots={"lk_a": LK["stock"], "lk_b": LK["stock"]},
            tmp_path=tmp_path,
        )


def test_written_already_compares_a_partition_against_the_image(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    local = tmp_path / "image.bin"
    local.write_bytes(b"x" * 64)
    md5 = unlock.digest(kind="md5", path=local)
    monkeypatch.setattr(name="adb_shell", target=unlock, value=lambda **_: f"{md5}  -")
    assert unlock.written_already(local=local, node="/dev/block/mmcblk0p9") is True
    monkeypatch.setattr(
        name="adb_shell", target=unlock, value=lambda **_: f"{'0' * 32}  -"
    )
    assert unlock.written_already(local=local, node="/dev/block/mmcblk0p9") is False


def test_written_already_gives_up_when_the_node_answers_nothing(
    *, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    local = tmp_path / "image.bin"
    local.write_bytes(b"x")
    monkeypatch.setattr(name="adb_shell", target=unlock, value=lambda **_: "")
    monkeypatch.setattr(name="reconnect", target=unlock, value=lambda **_: None)
    with pytest.raises(expected_exception=FatalError, match="did not answer with an"):
        unlock.written_already(local=local, node="/dev/block/mmcblk0p9")
