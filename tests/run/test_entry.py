from __future__ import annotations

import builtins
import itertools
import sys
import types
from typing import TYPE_CHECKING

import pytest

from firebreak.devices import BISCUIT, CROWN, DONUT, RADAR
from firebreak.devices.cupcake import CUPCAKE
from firebreak.devices.sapphire import SAPPHIRE
from firebreak.reach import twrp
from firebreak.run import entry
from firebreak.run.identify import UsbDevice
from firebreak.states import State
from firebreak.ui import ARGUMENTS, SESSION, FatalError

if TYPE_CHECKING:
    from collections.abc import Iterable

    from firebreak.plugin import Device


NOTHING = types.SimpleNamespace(device=None)


def answered(*, answer: str, monkeypatch: pytest.MonkeyPatch, tty: bool = True) -> None:
    monkeypatch.setattr(name="isatty", target=entry.sys.stdin, value=lambda: tty)
    monkeypatch.setattr(name="isatty", target=entry.sys.stdout, value=lambda: tty)
    monkeypatch.setattr(name="input", target=builtins, value=lambda _: answer)


def bootrom(*, monkeypatch: pytest.MonkeyPatch, states: Iterable[State]) -> list[str]:
    done = reads(monkeypatch=monkeypatch, states=states)
    monkeypatch.setattr(
        name="amonet_payload", target=entry, value=lambda: "payload.bin"
    )
    monkeypatch.setattr(name="ask_for_short", target=entry, value=lambda: None)
    monkeypatch.setattr(
        name="clear_boot0", target=entry, value=lambda: done.append("cleared")
    )
    monkeypatch.setattr(
        name="erase_by_fastboot", target=entry, value=lambda: done.append("erased")
    )
    monkeypatch.setattr(
        name="run", target=entry, value=lambda **_: done.append("rebooted")
    )
    monkeypatch.setattr(
        name="bootrom_client",
        target=entry,
        value=lambda **options: (
            done.append(
                "looked for the bootrom" + (" to erase for" if options["erase"] else "")
            ),
            (
                types.SimpleNamespace(
                    disable_watchdog=lambda: done.append("disabled the watchdog"),
                    port=types.SimpleNamespace(close=lambda: None),
                ),
                None,
            ),
        )[1],
    )
    monkeypatch.setattr(
        name="exploit",
        target=entry,
        value=lambda **_: (
            done.append("ran the payload"),
            types.SimpleNamespace(port=types.SimpleNamespace(close=lambda: None)),
        )[1],
    )
    monkeypatch.setattr(
        name="payload_device", target=entry, value=lambda **_: SESSION.device
    )
    return done


def donut_reads(
    *, monkeypatch: pytest.MonkeyPatch, states: Iterable[State]
) -> list[str]:
    done = reads(monkeypatch=monkeypatch, states=states)
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(
        name="password_first",
        target=entry,
        value=lambda **options: done.append(f"sudo {options['device'].name}"),
    )
    monkeypatch.setattr(name="unpack", target=entry, value=lambda **_: "kit")
    monkeypatch.setattr(
        name="kamakiri_step",
        target=entry,
        value=lambda **options: (
            options["ask"]() or done.append(f"kamakiri_step {options['source']}")
        ),
    )
    monkeypatch.setattr(
        name="stage_kamakiri_recovery",
        target=entry,
        value=lambda: done.append("stage_kamakiri_recovery"),
    )
    return done


def reads(*, monkeypatch: pytest.MonkeyPatch, states: Iterable[State]) -> list[str]:
    done: list[str] = []
    reported = iter(states)
    monkeypatch.setattr(name="device", target=SESSION, value=BISCUIT)
    monkeypatch.setattr(name="sleep", target=entry.time, value=lambda _: None)
    monkeypatch.setattr(name="state", target=entry, value=lambda: next(reported))
    for module in (entry, twrp):
        monkeypatch.setattr(
            name="reboot",
            target=module,
            value=lambda **options: done.append(
                "reboot " + options.get("into", "recovery")
            ),
        )
        monkeypatch.setattr(
            name="ask_fastboot",
            target=module,
            value=lambda **options: done.append("asked " + options["command"].decode()),
        )
    for name in ("stage_amonet_recovery", "stage_fastbrick", "stage_fireos5_recovery"):
        monkeypatch.setattr(
            name=name,
            target=entry,
            value=lambda name=name, **options: done.append(
                name + (" restart only" if options.get("carries_twrp") is False else "")
            ),
        )
    monkeypatch.setattr(
        name="confirm",
        target=entry,
        value=lambda **options: done.append("asked: " + options["what"]),
    )
    monkeypatch.setattr(
        name="say", target=entry, value=lambda **options: done.append(options["text"])
    )
    monkeypatch.setattr(
        name="restart_refusals",
        target=entry,
        value=lambda: done.append("restarted") and [],
    )
    return done


def terminal(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: True)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)


def test_a_bootrom_device_asks_which_echo_shares_its_hardware_code(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    answered(answer=" 1\n", monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="amonet_payload",
        target=entry,
        value=lambda: (done.append("fetched the payload"), "payload.bin")[1],
    )
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=DONUT.hardware_code)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    assert entry.bootrom_device() is DONUT
    assert SESSION.device is DONUT
    assert "ran the payload" not in done
    assert "fetched the payload" not in done
    assert "disabled the watchdog" in done
    out = capsys.readouterr().out
    assert "1. Echo Dot (3rd Generation) (donut)" in out
    assert "2. Echo Input (cupcake)" in out
    assert "3. Echo Link (sapphire)" in out


def test_a_bootrom_device_joins_a_payload_that_already_holds_one(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(
        name="answering_payload",
        target=entry,
        value=lambda: types.SimpleNamespace(
            port=types.SimpleNamespace(close=lambda: None)
        ),
    )
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    assert entry.bootrom_device() is RADAR
    assert done == []


def test_a_bootrom_device_keeps_the_echo_usb_named_where_codes_are_shared(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=CUPCAKE)
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=0x8167)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    answered(answer="1", monkeypatch=monkeypatch)
    assert entry.bootrom_device() is CUPCAKE
    assert "disabled the watchdog" in done


def test_a_bootrom_device_reads_nothing_in_another_state(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.STOCK_BOOTED])
    assert entry.bootrom_device() is None
    assert done == []


def test_a_bootrom_device_reads_the_bootloader_and_holds_the_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(
        name="amonet_payload",
        target=entry,
        value=lambda: (done.append("fetched the payload"), "payload.bin")[1],
    )
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    assert entry.bootrom_device() is RADAR
    assert done == [
        "looked for the bootrom",
        "disabled the watchdog",
        "fetched the payload",
        "ran the payload",
    ]
    assert SESSION.device is RADAR


def test_a_bootrom_device_takes_the_device_answer_where_codes_are_shared(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="bootrom_answer", target=SESSION, value=CUPCAKE)
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=0x8167)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    answered(answer="", monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="input",
        target=builtins,
        value=lambda _: pytest.fail("a run given --device asks nothing"),
    )
    assert entry.bootrom_device() is CUPCAKE
    assert "disabled the watchdog" in done


def test_a_bootrom_device_that_cannot_fetch_amonet_says_the_echo_is_held(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)

    def unreachable() -> str:
        message = "no mirror answered."
        raise FatalError(message=message)

    monkeypatch.setattr(name="amonet_payload", target=entry, value=unreachable)
    with pytest.raises(FatalError, match=r"no mirror answered\. Nothing was written"):
        entry.bootrom_device()


def test_a_bootrom_device_whose_watchdog_write_fails_says_so(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused() -> None:
        message = "[Errno 5] Input/output error"
        raise OSError(message)

    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    closed: list[bool] = []
    monkeypatch.setattr(
        name="bootrom_client",
        target=entry,
        value=lambda **_: (
            types.SimpleNamespace(
                disable_watchdog=refused,
                port=types.SimpleNamespace(close=lambda: closed.append(True)),
            ),
            None,
        ),
    )
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    with pytest.raises(FatalError, match="Input/output error"):
        entry.bootrom_device()
    assert closed == [True]


def test_a_bootrom_entry_asks_before_it_erases_boot0(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])
    entry.bootrom_entry(force=False)
    assert "asked: erasing boot0 leaves" in done[0]
    assert "an eMMC that payload cannot reach" in done[0]
    assert done[1:3] == ["erased", "looked for the bootrom to erase for"]
    assert "boot0 is erased" in done[-1]
    assert entry.SESSION.boot0_erased is True


@pytest.mark.parametrize(
    "state", [State.UNLOCKED_TWRP, State.UNLOCKED_FASTBOOT], ids=["twrp", "fastboot"]
)
def test_a_bootrom_entry_clears_no_boot0_it_cannot_write_back(
    *, monkeypatch: pytest.MonkeyPatch, state: State
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[state])
    monkeypatch.setattr(name="device", target=SESSION, value=CROWN)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    with pytest.raises(FatalError, match="no bootrom chain for the Echo Show 8"):
        entry.bootrom_entry(force=True)
    assert done == []
    assert entry.SESSION.boot0_erased is False


@pytest.mark.parametrize(
    "state", [State.UNLOCKED_TWRP, State.UNLOCKED_FASTBOOT], ids=["twrp", "fastboot"]
)
def test_a_bootrom_entry_clears_no_boot0_on_an_echo_that_names_no_device(
    *, monkeypatch: pytest.MonkeyPatch, state: State
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[state])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    with pytest.raises(FatalError, match="a fastboot or a recovery, and it named none"):
        entry.bootrom_entry(force=True)
    assert done == []
    assert entry.SESSION.boot0_erased is False


def test_a_bootrom_entry_erases_no_boot0_it_cannot_fetch_a_payload_for(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])

    def missing() -> str:
        message = "payload.bin does not hash to the pin"
        raise FatalError(message=message)

    monkeypatch.setattr(name="amonet_payload", target=entry, value=missing)
    with pytest.raises(FatalError, match="does not hash to the pin"):
        entry.bootrom_entry(force=True)
    assert "erased" not in done
    assert entry.SESSION.boot0_erased is False


def test_a_bootrom_entry_fetches_the_payload_before_it_clears_boot0(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_TWRP])
    monkeypatch.setattr(
        name="amonet_payload",
        target=entry,
        value=lambda: (done.append("fetched the payload"), "payload.bin")[1],
    )
    entry.bootrom_entry(force=True)
    assert done.index("fetched the payload") < done.index("cleared")


def test_a_bootrom_entry_from_a_recovery_clears_the_header(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_TWRP])
    entry.bootrom_entry(force=True)
    assert done[1:4] == ["cleared", "rebooted", "looked for the bootrom"]


def test_a_bootrom_entry_holds_a_bootrom_it_finds(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    entry.bootrom_entry(force=False)
    assert done[:2] == ["looked for the bootrom", "ran the payload"]


def test_a_bootrom_entry_needs_no_device_to_hold_one(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    entry.bootrom_entry(force=False)
    assert "The Echo waits in its bootrom" in capsys.readouterr().out


def test_a_bootrom_entry_reboots_a_booted_echo_into_its_twrp(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(
        monkeypatch=monkeypatch,
        states=[
            State.UNLOCKED_BOOTED,
            State.UNLOCKED_BOOTED,
            State.UNLOCKED_TWRP,
            State.UNLOCKED_TWRP,
        ],
    )
    entry.bootrom_entry(force=True)
    assert done[0] == "reboot recovery"
    assert "clearing boot0's header" in done[1]
    assert done[2:4] == ["cleared", "rebooted"]


def test_a_bootrom_entry_refuses_a_device_with_no_chain_before_it_reboots(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_BOOTED])
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    with pytest.raises(FatalError, match="no bootrom chain for the Echo Dot"):
        entry.bootrom_entry(force=True)
    assert done == []


def test_a_bootrom_entry_refuses_a_donut_already_in_its_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    with pytest.raises(entry.NotAmonetError, match="unlock fireos6"):
        entry.bootrom_entry(force=True)
    assert done == []


def test_a_bootrom_entry_refuses_a_held_echo_that_is_not_the_one_named(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(
        name="answering_payload",
        target=entry,
        value=lambda: types.SimpleNamespace(
            port=types.SimpleNamespace(close=lambda: None)
        ),
    )
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    with pytest.raises(FatalError, match="names it an Echo \\(2nd Generation\\), not"):
        entry.bootrom_entry(force=False)


def test_a_bootrom_entry_refuses_a_locked_bootloader(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.STOCK_FASTBOOT])
    with pytest.raises(FatalError, match="a locked bootloader refuses to erase"):
        entry.bootrom_entry(force=True)


def test_a_bootrom_entry_refuses_a_state_with_no_way_in(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.EMOS])
    with pytest.raises(FatalError, match="reads as emos, which nothing here can"):
        entry.bootrom_entry(force=True)


def test_a_bootrom_entry_refuses_an_echo_that_is_not_the_one_named(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    with pytest.raises(FatalError, match="names it an Echo \\(2nd Generation\\), not"):
        entry.bootrom_entry(force=False)


def test_a_bootrom_entry_reports_a_hold_it_finds(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: BISCUIT)
    monkeypatch.setattr(
        name="answering_payload",
        target=entry,
        value=lambda: types.SimpleNamespace(
            port=types.SimpleNamespace(close=lambda: None)
        ),
    )
    entry.bootrom_entry(force=False)
    said = capsys.readouterr().out
    assert "The Echo Dot (2nd Generation) already waits in its bootrom" in said


def test_a_bootrom_entry_stops_where_the_erase_fails(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])
    monkeypatch.setattr(
        name="erase_by_fastboot",
        target=entry,
        value=lambda: "fastboot erase boot0 failed:\nFAILED (remote: unknown command)",
    )
    with pytest.raises(FatalError, match="fastboot erase boot0 failed"):
        entry.bootrom_entry(force=True)
    assert "looked for the bootrom to erase for" not in done


def test_a_bootrom_entry_takes_the_device_from_its_bootloader(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    entry.bootrom_entry(force=False)
    assert SESSION.device is RADAR


def test_a_bootrom_entry_waits_for_an_echo_it_cannot_see(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(
        monkeypatch=monkeypatch, states=[State.NONE, State.NONE, State.BOOTROM]
    )
    entry.SESSION.boot0_erased = True
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    entry.bootrom_entry(force=False)
    said = " ".join(done[0].split())
    assert "boot0 is erased, so this Echo starts nothing" in said
    assert "its bootrom answers for about 40 seconds" in said
    assert done[1:4] == [
        "looked for the bootrom",
        "disabled the watchdog",
        "ran the payload",
    ]


def test_a_bootrom_entry_with_no_bootrom_to_find(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.UNLOCKED_TWRP])
    monkeypatch.setattr(
        name="bootrom_client", target=entry, value=lambda **_: (None, None)
    )
    with pytest.raises(FatalError, match="did not reach its bootrom"):
        entry.short_entry()


def test_a_bootrom_from_another_family_stops_an_amonet_run(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=DONUT.hardware_code)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(
        name="input",
        target=builtins,
        value=lambda _: pytest.fail("a run named by --device asks nothing"),
    )
    assert SESSION.device is not None
    with pytest.raises(
        expected_exception=FatalError,
        match="answers as an Echo Dot \\(3rd Generation\\), an Echo Input, or an"
        " Echo Link does, not as the Echo Dot \\(2nd Generation\\)",
    ):
        entry.reached(erase=None)


def test_a_bootrom_is_read_once_however_often_it_is_asked_for(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads: list[int] = []
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM, State.BOOTROM])
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(
        name="payload_device",
        target=entry,
        value=lambda **_: reads.append(1) and None,
    )
    assert entry.bootrom_device() is None
    assert entry.bootrom_device() is None
    assert reads == [1]


def test_a_bootrom_read_only_for_its_shared_code_runs_no_amonet_payload(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=0x8163)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    with pytest.raises(FatalError, match="which nothing here can reach a twrp from"):
        entry.reached(erase=None, shared_only=True)
    assert "ran the payload" not in done


def test_a_bootrom_shared_by_several_echoes_stops_at_the_end_of_input(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=0x8167)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    answered(answer="", monkeypatch=monkeypatch)

    def ended(_: str) -> str:
        raise EOFError

    monkeypatch.setattr(name="input", target=builtins, value=ended)
    with pytest.raises(FatalError, match="Nothing was written"):
        entry.bootrom_device()


@pytest.mark.parametrize(
    ("answer", "force", "tty", "said"),
    [
        ("4", False, True, "Nothing was written"),
        ("cupcake", False, True, "Nothing was written"),
        ("1", True, True, "--device donut, --device cupcake, --device sapphire"),
        ("1", False, False, "--device donut, --device cupcake, --device sapphire"),
    ],
)
def test_a_bootrom_shared_by_several_echoes_writes_nothing_without_an_answer(
    *,
    answer: str,
    force: bool,
    monkeypatch: pytest.MonkeyPatch,
    said: str,
    tty: bool,
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="no_wait", target=SESSION, value=force)
    monkeypatch.setattr(name="hardware_code", target=SESSION, value=0x8167)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    answered(answer=answer, monkeypatch=monkeypatch, tty=tty)
    with pytest.raises(FatalError, match=said):
        entry.bootrom_device()


def test_a_bootrom_wait_gives_no_adb_off_advice(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    said: list[str] = []
    reported = iter([State.NONE, State.NONE, State.UNLOCKED_TWRP])
    monkeypatch.setattr(name="state", target=entry, value=lambda: next(reported))
    monkeypatch.setattr(name="noticed", target=entry, value=lambda: None)
    monkeypatch.setattr(name="echo_devices", target=entry, value=list)
    monkeypatch.setattr(name="sleep", target=entry.time, value=lambda _: None)
    monkeypatch.setattr(
        name="say", target=entry, value=lambda *, text: said.append(text)
    )
    monkeypatch.setattr(
        name="adb_off", target=entry, value=lambda **_: pytest.fail("advised")
    )
    assert entry.awaited() == State.UNLOCKED_TWRP
    assert len(said) == 1
    assert said[0].startswith("Waiting for the")


def test_a_device_the_run_was_given_is_not_corrected_but_refused(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    with pytest.raises(FatalError, match="names it an Echo \\(2nd Generation\\)"):
        entry.bootrom_entry(force=False)


def test_a_fastboot_entry_asks_a_donuts_bootloader_through_its_misc(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_BOOTED, State.STARTING, State.UNLOCKED_FASTBOOT],
    )
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    entry.fastboot_entry()
    assert done == ["asked bootonce-bootloader", "reboot "]


def test_a_fastboot_entry_reboots_an_echo_input_into_its_bootloader(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_BOOTED, State.STARTING, State.UNLOCKED_FASTBOOT],
    )
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="device", target=SESSION, value=CUPCAKE)
    entry.fastboot_entry()
    assert done == ["reboot bootloader"]


def test_a_fastboot_entry_reboots_an_echo_that_answers_adb(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_BOOTED, State.STARTING, State.UNLOCKED_FASTBOOT],
    )
    entry.fastboot_entry()
    assert done == ["reboot bootloader"]


def test_a_fastboot_entry_that_is_there_already_does_nothing(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.STOCK_FIREOS5_FASTBOOT])
    entry.fastboot_entry()
    assert done == []


def test_a_fastboot_entry_waits_for_the_gesture_without_a_limit(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[*[State.STOCK_BOOTED] * 4, State.STOCK_FASTBOOT],
    )
    monkeypatch.setattr(name="monotonic", target=entry.time, value=lambda: 0.0)
    entry.fastboot_entry()
    assert len(done) == 1
    assert "Start the Echo Dot (2nd Generation)'s fastboot" in done[0]


def test_a_marker_from_another_echo_is_corrected_not_obeyed(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[State.BOOTROM])
    entry.SESSION.boot0_erased = True
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    monkeypatch.setattr(name="answering_payload", target=entry, value=lambda: None)
    monkeypatch.setattr(name="payload_device", target=entry, value=lambda **_: RADAR)
    entry.bootrom_entry(force=False)
    assert SESSION.device is RADAR


def test_a_prompt_that_adb_ended_is_not_asked_again(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    monkeypatch.setattr(name="authorized_already", target=entry, value=lambda: False)
    monkeypatch.setattr(name="authorized", target=entry, value=lambda **_: None)
    monkeypatch.setattr(name="adb_answers", target=entry, value=lambda: True)
    assert entry.adb_off(since=0.0, what=entry.BOOTROM) == ""
    assert SESSION.adb_off_skipped is None


def test_a_reboot_entry_leaves_a_running_echo_alone(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.ROOTED])
    entry.reboot_entry()
    assert done == []
    assert "runs its firmware, read as rooted" in capsys.readouterr().out


def test_a_reboot_entry_reboots_a_fastboot(*, monkeypatch: pytest.MonkeyPatch) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.STOCK_FASTBOOT, State.NONE, State.STOCK_BOOTED],
    )
    monkeypatch.setattr(
        name="run",
        target=entry,
        value=lambda **options: done.append(" ".join(options["arguments"])),
    )
    entry.reboot_entry()
    assert done == ["fastboot reboot"]


def test_a_reboot_entry_reboots_a_twrp(*, monkeypatch: pytest.MonkeyPatch) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_TWRP, State.STARTING, State.ROOTED],
    )
    entry.reboot_entry()
    assert done == ["reboot "]


def test_a_reboot_entry_says_a_bootrom_needs_a_power_cycle(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.BOOTROM])
    with pytest.raises(FatalError, match="plug it back in"):
        entry.reboot_entry()


def test_a_reboot_entry_says_an_empty_system_needs_an_install(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.NO_SYSTEM])
    with pytest.raises(FatalError, match="holds no Fire OS"):
        entry.reboot_entry()


def test_a_reboot_entry_says_what_an_echo_with_adb_off_looks_like(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch, states=[State.STOCK_FASTBOOT, State.NONE, State.NONE]
    )
    monkeypatch.setattr(name="run", target=entry, value=lambda **_: done.append("ran"))
    clock = itertools.count(step=entry.QUIET // 2 + 1)
    monkeypatch.setattr(name="monotonic", target=entry.time, value=lambda: next(clock))
    with pytest.raises(FatalError, match="turns adb off"):
        entry.reboot_entry()
    assert done == ["ran"]


def test_a_run_with_no_terminal_waits_without_the_adb_off_advice(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: False)
    assert entry.adb_off(since=0.0, what=entry.BOOTROM) == ""
    assert not SESSION.adb_off_said
    assert capsys.readouterr().out == ""


def test_a_short_asks_for_no_short_where_a_payload_already_holds_one(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[])
    monkeypatch.setattr(
        name="ask_for_short", target=entry, value=lambda: pytest.fail("asked")
    )
    monkeypatch.setattr(
        name="answering_payload",
        target=entry,
        value=lambda: types.SimpleNamespace(
            port=types.SimpleNamespace(close=lambda: None)
        ),
    )
    entry.short_entry()
    assert done == []
    assert "already waits in its bootrom" in capsys.readouterr().out


def test_a_short_bootrom_entry_holds_the_payload(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[])
    entry.short_entry()
    assert done[:2] == ["looked for the bootrom", "ran the payload"]
    assert entry.SESSION.boot0_erased is False
    assert entry.SESSION.held is True
    assert len(done) == 3
    assert "a power cycle loses the hold" in done[-1]


def test_a_short_bootrom_entry_opens_no_step_to_write_over_its_messages(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    bootrom(monkeypatch=monkeypatch, states=[])
    entry.short_entry()
    assert entry.PROGRESS.line == ""


def test_a_short_refuses_a_donut_before_it_asks_for_a_test_point(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[])
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="ask_for_short", target=entry, value=lambda: pytest.fail("asked")
    )
    with pytest.raises(entry.NotAmonetError, match="unlock fireos6"):
        entry.short_entry()
    assert done == []


def test_a_short_refuses_a_donut_that_usb_names(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = bootrom(monkeypatch=monkeypatch, states=[])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(
        name="identify", target=entry, value=lambda: types.SimpleNamespace(device=DONUT)
    )
    monkeypatch.setattr(
        name="ask_for_short", target=entry, value=lambda: pytest.fail("asked")
    )
    with pytest.raises(entry.NotAmonetError, match="unlock fireos6"):
        entry.short_entry()
    assert done == []


def test_a_skip_is_forgotten_once_adb_answers(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(name="adb_off_skipped", target=SESSION, value=0.0)
    monkeypatch.setattr(name="adb_off_told", target=SESSION, value=True)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    entry.named_from(current=State.NONE)
    assert SESSION.adb_off_skipped is not None
    entry.named_from(current=State.UNLOCKED_BOOTED)
    assert SESSION.adb_off_skipped is None
    assert entry.adb_off(since=0.0, what=entry.TWRP) == ""


def test_a_skipped_password_gives_no_gesture(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    monkeypatch.setattr(name="authorized_already", target=entry, value=lambda: False)
    monkeypatch.setattr(name="authorized", target=entry, value=lambda **_: False)
    monkeypatch.setattr(name="adb_answers", target=entry, value=lambda: True)
    now = entry.time.monotonic()
    assert entry.adb_off(since=now - entry.ADB_OFF_AFTER, what=entry.BOOTROM) == ""
    assert entry.adb_off(since=now - entry.ADB_OFF_AFTER, what=entry.BOOTROM) == ""


def test_a_skipped_password_is_asked_once_more_while_adb_stays_off(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal(monkeypatch=monkeypatch)
    answers = iter([None, True])
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    monkeypatch.setattr(name="authorized_already", target=entry, value=lambda: False)
    monkeypatch.setattr(
        name="authorized", target=entry, value=lambda **_: next(answers)
    )
    monkeypatch.setattr(name="adb_answers", target=entry, value=lambda: False)
    now = entry.time.monotonic()
    assert entry.adb_off(since=now, what=entry.BOOTROM) == ""
    assert SESSION.adb_off_skipped is not None
    assert entry.adb_off(since=now, what=entry.BOOTROM) == ""
    capsys.readouterr()
    SESSION.adb_off_skipped -= entry.ADB_OFF_AFTER
    assert entry.adb_off(since=now, what=entry.BOOTROM) == DONUT.short_gesture
    assert "it is not only booting" in " ".join(capsys.readouterr().out.split())
    assert SESSION.adb_off_skipped is None
    assert entry.adb_off(since=now, what=entry.BOOTROM) == ""


def test_a_twrp_entry_asks_a_rooted_donuts_bootloader_for_its_recovery(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_BOOTED, State.STARTING, State.UNLOCKED_TWRP],
    )
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    entry.twrp_entry(force=False)
    assert done == ["asked boot-recovery", "reboot "]


def test_a_twrp_entry_asks_before_it_unlocks_a_locked_echo(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch, states=[State.STOCK_FASTBOOT, State.UNLOCKED_TWRP]
    )
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(
        name="identify",
        target=entry,
        value=lambda: types.SimpleNamespace(device=BISCUIT),
    )
    entry.twrp_entry(force=False)
    assert done[1] == "stage_fastbrick"
    assert (
        "unlocks it first, which rewrites its bootloaders, its TEE and its recovery"
        in done[0]
    )
    assert "asked: the Echo Dot (2nd Generation) is locked" in done[0]


def test_a_twrp_entry_asks_before_it_unlocks_a_named_echo_in_its_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = donut_reads(
        monkeypatch=monkeypatch, states=[State.BOOTROM, State.UNLOCKED_FASTBOOT]
    )
    with pytest.raises(StopIteration):
        entry.twrp_entry(force=False)
    assert done[-3].startswith("asked: the Echo Dot (3rd Generation) is in its bootrom")
    assert done[-2:] == ["kamakiri_step kit", "stage_kamakiri_recovery"]


def test_a_twrp_entry_finishes_amonet_v2_again_after_a_pass_that_wrote_only_the_table(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.AMONET_TWRP_BOOT_MOVED, State.UNLOCKED_TWRP],
    )
    passes = iter([False, True])
    monkeypatch.setattr(
        name="carry_out",
        target=entry.recovery,
        value=lambda **_: done.append("carry_out") or next(passes),
    )
    entry.twrp_entry(finishes_moved_table=True, force=True)
    assert done[1:] == ["carry_out", "carry_out"]


def test_a_twrp_entry_finishes_amonet_v2_on_a_boot_moved_table(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[
            State.STOCK_FIREOS5_FASTBOOT,
            State.AMONET_TWRP_BOOT_MOVED,
            State.UNLOCKED_TWRP,
        ],
    )
    monkeypatch.setattr(
        name="carry_out",
        target=entry.recovery,
        value=lambda **options: (
            not done.append(
                f"carry_out {options['unlock'].name} zero {options['zero']}"
            )
        ),
    )
    entry.twrp_entry(finishes_moved_table=True, force=False)
    assert done[1] == "stage_fastbrick"
    assert "on amonet v1.1.0's partition table" in done[2]
    assert done[3:] == ["carry_out amonet-biscuit-v2.0.1 zero ('misc',)"]


def test_a_twrp_entry_finishes_no_moved_table_without_a_fireos5_chain(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.AMONET_TWRP_BOOT_MOVED])
    monkeypatch.setattr(name="device", target=SESSION, value=RADAR)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    with pytest.raises(FatalError, match="has no Fire OS 5 chain for"):
        entry.twrp_entry(finishes_moved_table=True, force=True)


def test_a_twrp_entry_for_a_backup_keeps_a_moved_table(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.AMONET_TWRP_BOOT_MOVED])
    entry.twrp_entry(force=True)
    assert done == []


def test_a_twrp_entry_from_the_fireos5_fastboot_writes_that_chain_s_twrp(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.AMONET_FIREOS5_FASTBOOT, State.AMONET_FIREOS5_BBOE_TWRP],
    )
    entry.twrp_entry(force=True)
    assert done == ["stage_fireos5_recovery"]


def test_a_twrp_entry_keeps_the_name_an_echo_gave_over_the_one_it_was_told(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.BOOTROM])
    with pytest.raises(FatalError, match="which nothing here can reach a twrp from"):
        entry.twrp_entry(force=False, named=DONUT)
    assert SESSION.device is BISCUIT


def test_a_twrp_entry_names_an_unnamed_bootrom_as_it_was_told(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = donut_reads(
        monkeypatch=monkeypatch,
        states=[State.NONE, State.BOOTROM, State.UNLOCKED_FASTBOOT],
    )
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="identify", target=entry, value=lambda: NOTHING)
    with pytest.raises(StopIteration):
        entry.twrp_entry(force=False, named=DONUT)
    assert SESSION.device is DONUT
    assert any(line.startswith("asked: this Echo, in its bootrom") for line in done)
    assert done[-2:] == ["kamakiri_step kit", "stage_kamakiri_recovery"]


def test_a_twrp_entry_reaches_no_twrp_from_another_echo_s_bootrom(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.BOOTROM])
    with pytest.raises(FatalError, match="which nothing here can reach a twrp from"):
        entry.twrp_entry(force=False)


def test_a_twrp_entry_reboots_a_rooted_echo(*, monkeypatch: pytest.MonkeyPatch) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.ROOTED, State.UNLOCKED_TWRP])
    entry.twrp_entry(force=False)
    assert done == ["reboot recovery"]


def test_a_twrp_entry_restarts_an_unlocked_donut_without_a_write(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = donut_reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_FASTBOOT, State.UNLOCKED_TWRP, State.UNLOCKED_TWRP],
    )
    entry.twrp_entry(force=False)
    assert done == ["restarted"]
    done.clear()
    monkeypatch.setattr(
        name="state",
        target=entry,
        value=iter([State.UNLOCKED_FASTBOOT, State.UNLOCKED_TWRP]).__next__,
    )
    entry.twrp_entry(force=True)
    assert done == ["stage_kamakiri_recovery"]


def test_a_twrp_entry_restarts_an_unlocked_echo_without_a_write(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_FASTBOOT, State.UNLOCKED_TWRP, State.UNLOCKED_TWRP],
    )
    entry.twrp_entry(force=False)
    assert done == ["restarted"]


def test_a_twrp_entry_says_what_to_do_where_the_recovery_is_not_a_twrp(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])
    monkeypatch.setattr(name="RECOVERY_WAIT", target=entry, value=-1)
    with pytest.raises(FatalError, match="what its recovery holds is not one"):
        entry.twrp_entry(force=False)


def test_a_twrp_entry_takes_no_told_name_its_bootrom_cannot_unlock(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.BOOTROM])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    monkeypatch.setattr(
        name="identify", target=entry, value=lambda: types.SimpleNamespace(device=None)
    )
    monkeypatch.setattr(name="bootrom_device", target=entry, value=lambda **_: None)
    with pytest.raises(FatalError, match="cannot tell which Echo this is"):
        entry.twrp_entry(force=False, named=RADAR)
    assert not [line for line in done if line.startswith("asked:")]


@pytest.mark.parametrize("start", [State.STOCK_BOOTED, State.STOCK_FASTBOOT])
def test_a_twrp_entry_unlocks_a_locked_donut_through_its_bootrom(
    *, monkeypatch: pytest.MonkeyPatch, start: State
) -> None:
    done = donut_reads(
        monkeypatch=monkeypatch,
        states=[start, start, State.NONE, State.BOOTROM, State.UNLOCKED_FASTBOOT],
    )
    with pytest.raises(StopIteration):
        entry.twrp_entry(force=False)
    assert done[0] == "sudo donut"
    assert "start it in its bootrom" in done[1]
    assert done[-3].startswith("asked: the Echo Dot (3rd Generation) is in its bootrom")
    assert done[-2:] == ["kamakiri_step kit", "stage_kamakiri_recovery"]


def test_a_twrp_entry_unlocks_nothing_it_has_no_fastbrick_for(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(monkeypatch=monkeypatch, states=[State.STOCK_FASTBOOT])
    monkeypatch.setattr(name="device", target=SESSION, value=CROWN)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    with pytest.raises(FatalError, match="no fastbrick for the Echo Show 8"):
        entry.twrp_entry(force=True)
    assert done == []


def test_a_twrp_entry_where_neither_restart_command_is_taken(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])
    monkeypatch.setattr(
        name="restart_refusals", target=entry, value=lambda: [("reboot", "refused")]
    )
    with pytest.raises(FatalError, match="took neither command that starts"):
        entry.twrp_entry(force=False)


def test_a_twrp_entry_will_not_reach_amazon_s_recovery(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[
            State.BOOTED,
            State.UNLOCKED_FASTBOOT,
            State.UNLOCKED_TWRP,
            State.UNLOCKED_TWRP,
        ],
    )
    entry.twrp_entry(force=False)
    assert done == ["reboot bootloader", "restarted"]


def test_a_twrp_entry_with_force_writes_the_recovery(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT, State.UNLOCKED_TWRP]
    )
    entry.twrp_entry(force=True)
    assert done == ["stage_amonet_recovery"]


def test_a_twrp_entry_writes_no_recovery_it_has_none_for(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.UNLOCKED_FASTBOOT])
    monkeypatch.setattr(name="device", target=SESSION, value=CROWN)
    monkeypatch.setattr(name="target", target=ARGUMENTS, value="")
    with pytest.raises(FatalError, match="no fastbrick for the Echo Show 8"):
        entry.twrp_entry(force=True)


def test_a_wait_after_the_advice_says_nothing_more(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    said: list[str] = []
    monkeypatch.setattr(
        name="say", target=entry, value=lambda *, text: said.append(text)
    )
    monkeypatch.setattr(name="adb_off", target=entry, value=lambda **_: "")
    monkeypatch.setattr(name="adb_off_said", target=SESSION, value=True)
    assert entry.unseen(said=False, silent=None, since=0.0, what=entry.TWRP)
    assert said == []


def test_a_walk_says_a_gesture_again_after_a_missed_one(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[
            State.STOCK_BOOTED,
            State.NONE,
            State.STOCK_BOOTED,
            State.STOCK_FASTBOOT,
        ],
    )
    entry.fastboot_entry()
    assert (
        sum("Start the Echo Dot (2nd Generation)'s fastboot" in said for said in done)
        == 2
    )


def test_a_walk_stops_a_state_it_keeps_acting_on(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]

    def monotonic() -> float:
        clock[0] += entry.STUCK
        return clock[0]

    done = reads(
        monkeypatch=monkeypatch,
        states=[State.UNLOCKED_TWRP, State.NONE] * (entry.TRIES + 3),
    )
    monkeypatch.setattr(name="monotonic", target=entry.time, value=monotonic)
    with pytest.raises(FatalError, match="minutes, so this run stops"):
        entry.fastboot_entry()
    assert done.count("reboot bootloader") == entry.TRIES


def test_a_walk_stops_on_a_starting_that_never_moves(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]

    def monotonic() -> float:
        clock[0] += entry.STUCK
        return clock[0]

    reads(monkeypatch=monkeypatch, states=[State.STARTING] * 4)
    monkeypatch.setattr(name="monotonic", target=entry.time, value=monotonic)
    with pytest.raises(FatalError, match="has read as starting for 10 minutes"):
        entry.fastboot_entry()


def test_a_walk_stops_waiting_for_an_echo_that_never_comes(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]

    def monotonic() -> float:
        clock[0] += entry.STUCK
        return clock[0]

    reads(monkeypatch=monkeypatch, states=[State.NONE] * 4)
    monkeypatch.setattr(name="monotonic", target=entry.time, value=monotonic)
    with pytest.raises(FatalError, match="firebreak short` reaches that one"):
        entry.fastboot_entry()


@pytest.mark.parametrize(
    ("current", "answers"),
    [
        (State.NONE, False),
        (State.STARTING, False),
        (State.BOOTROM, False),
        (State.PRELOADER, False),
        (State.UNLOCKED_TWRP, True),
    ],
)
def test_adb_answers_once_the_echo_leaves_none(
    *, answers: bool, current: State, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="state", target=entry, value=lambda: current)
    assert entry.adb_answers() is answers


@pytest.mark.parametrize(
    ("seen", "what", "told"),
    [
        ((DONUT, "AEODN"), entry.BOOTROM, True),
        ((DONUT, "AEODN"), entry.TWRP, True),
        ((DONUT, "AEODN"), "fastboot", False),
        ((DONUT, "AEOCK"), entry.BOOTROM, False),
        ((CUPCAKE, "AEOCK"), entry.BOOTROM, True),
        ((SAPPHIRE, "AEOSP"), entry.BOOTROM, True),
        ((BISCUIT, "RS03QR"), entry.BOOTROM, False),
    ],
)
def test_an_echo_on_usb_with_adb_off_is_sent_to_its_bootrom(
    *,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    seen: tuple[Device, str],
    told: bool,
    what: str,
) -> None:
    terminal(monkeypatch=monkeypatch)
    device, product = seen
    asked: list[object] = []
    monkeypatch.setattr(name="device", target=SESSION, value=device)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product=product)]
    )
    monkeypatch.setattr(name="authorized_already", target=entry, value=lambda: False)
    monkeypatch.setattr(
        name="authorized",
        target=entry,
        value=lambda **options: asked.append(options["cancel"]) or True,
    )
    monkeypatch.setattr(
        name="confirm",
        target=entry,
        value=lambda **options: asked.append(options["what"]),
    )
    now = entry.time.monotonic()
    gesture = entry.adb_off(since=now, what=what)
    capsys_out = [capsys.readouterr().out]
    out = " ".join(capsys_out[0].split())
    if told:
        assert gesture == device.short_gesture
        assert capsys_out[0].endswith("there.\n\n")
        assert "It may still be booting" in out
        assert asked[0] is entry.adb_answers
        assert len(asked) == 1
        assert entry.adb_off(since=now - entry.ADB_OFF_AFTER, what=what) == ""
    else:
        assert gesture == ""
        assert not out
        assert not asked


def test_an_echo_with_no_password_to_ask_gets_the_hold_only_once_none_has_lasted(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    terminal(monkeypatch=monkeypatch)
    confirmed: list[str] = []
    monkeypatch.setattr(name="device", target=SESSION, value=DONUT)
    monkeypatch.setattr(
        name="echo_devices", target=entry, value=lambda: [usb(product="AEODN")]
    )
    monkeypatch.setattr(name="authorized_already", target=entry, value=lambda: True)
    monkeypatch.setattr(
        name="authorized", target=entry, value=lambda **_: pytest.fail("prompted")
    )
    monkeypatch.setattr(
        name="confirm",
        target=entry,
        value=lambda **options: confirmed.append(options["what"]),
    )
    now = entry.time.monotonic()
    assert entry.adb_off(since=now, what=entry.TWRP) == ""
    assert "It may still be booting" in " ".join(capsys.readouterr().out.split())
    assert entry.adb_off(since=now, what=entry.TWRP) == ""
    assert not capsys.readouterr().out
    assert not confirmed
    later = now - entry.ADB_OFF_AFTER
    assert entry.adb_off(since=later, what=entry.TWRP) == DONUT.short_gesture
    assert not confirmed
    assert entry.adb_off(since=later, what=entry.TWRP) == ""


def test_an_entry_gives_up_on_a_state_that_will_not_move(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = iter([0.0, 0.0, 0.0, entry.STUCK + 1])
    reads(monkeypatch=monkeypatch, states=[State.UNLOCKED_BOOTED] * 3)
    monkeypatch.setattr(name="monotonic", target=entry.time, value=lambda: next(clock))
    with pytest.raises(FatalError, match="has read as rooted Fire OS 6 for 10 minutes"):
        entry.fastboot_entry()


def test_an_entry_names_the_echo_that_answers_it(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.UNLOCKED_TWRP])
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(
        name="identify",
        target=entry,
        value=lambda: types.SimpleNamespace(device=BISCUIT),
    )
    entry.twrp_entry(force=False)
    assert "The Echo Dot (2nd Generation) is in TWRP" in capsys.readouterr().out


def test_an_entry_refuses_a_state_it_cannot_reach_its_own_from(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.EMOS])
    with pytest.raises(FatalError, match="reads as emos, which nothing here can"):
        entry.fastboot_entry()


def test_an_entry_says_the_way_out_of_a_state_it_cannot_use(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.BOOTROM])
    with pytest.raises(FatalError, match="A chain written through the payload"):
        entry.fastboot_entry()
    reads(monkeypatch=monkeypatch, states=[State.PRELOADER] * 4)
    monkeypatch.setattr(name="STUCK", target=entry, value=-1)
    with pytest.raises(FatalError, match="test point as the only way in"):
        entry.twrp_entry(force=False)


def test_an_entry_waits_out_the_reboot_it_asked_for(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[
            State.UNLOCKED_BOOTED,
            State.NONE,
            State.NONE,
            State.STARTING,
            State.UNLOCKED_FASTBOOT,
        ],
    )
    monkeypatch.setattr(name="monotonic", target=entry.time, value=lambda: 0.0)
    entry.fastboot_entry()
    assert done[0] == "reboot bootloader"
    assert "Waiting for the Echo Dot (2nd Generation) on USB" in done[1]
    assert len(done) == 2


def test_an_entry_waits_through_the_preloader_a_boot_shows(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = reads(
        monkeypatch=monkeypatch,
        states=[
            State.UNLOCKED_BOOTED,
            State.PRELOADER,
            State.NONE,
            State.UNLOCKED_TWRP,
        ],
    )
    monkeypatch.setattr(name="monotonic", target=entry.time, value=lambda: 0.0)
    entry.twrp_entry(force=False)
    assert done[0] == "reboot recovery"
    assert len(done) == 2
    assert "Waiting for the Echo Dot (2nd Generation) on USB" in done[1]


def test_an_entry_will_not_wait_for_an_echo_whose_boot0_is_erased(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    reads(monkeypatch=monkeypatch, states=[State.NONE])
    entry.SESSION.boot0_erased = True
    with pytest.raises(FatalError, match="reaches no fastboot until a chain"):
        entry.fastboot_entry()


@pytest.mark.parametrize(
    ("products", "named"), [(["AEODN"], True), (["AEODN", "AEOCK"], False), ([], False)]
)
def test_none_names_the_echo_only_where_one_is_on_usb(
    *, monkeypatch: pytest.MonkeyPatch, named: bool, products: list[str]
) -> None:
    monkeypatch.setattr(name="device", target=SESSION, value=None)
    monkeypatch.setattr(
        name="echo_devices",
        target=entry,
        value=lambda: [usb(product=product) for product in products],
    )
    monkeypatch.setattr(
        name="identify",
        target=entry,
        value=lambda **_: types.SimpleNamespace(device=DONUT),
    )
    entry.named_from(current=State.NONE)
    assert (SESSION.device is DONUT) is named


def usb(*, product: str) -> UsbDevice:
    return UsbDevice(
        manufacturer="Amazon",
        product=product,
        product_id=0x2008,
        serial="SERIAL",
        vendor_id=0x0E8D,
    )
