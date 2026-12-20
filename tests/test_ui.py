from __future__ import annotations

import builtins
import io
import sys
import time
import types

import pytest

from firebreak import ui
from firebreak.devices import BISCUIT, RADAR, TARGETS

URL = (
    "https://ftvdb.com/echo/firmware/com.amazon.biscuit.android.os/"
    "723886117a7a4a8a543c2ec955dcd54e-13222529668-fire-os-6574-1-ns65741-8138-2026-08-31/"
)


def test_a_fatal_error_is_said_whole_until_it_is_stopped() -> None:
    error = ui.FatalError(message="word " * 30)
    assert str(error) == "ERROR: " + "word " * 30
    assert error.message == "word " * 30
    assert ui.SESSION.shown is None


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        ([], ""),
        (["a"], "a"),
        (["a", "b"], "a or b"),
        (["a", "b", "c"], "a, b, or c"),
        (["a", "b", "c", "d"], "a, b, c, or d"),
    ],
)
def test_a_list_takes_one_conjunction_and_a_comma_before_it(
    *, expected: str, items: list[str]
) -> None:
    assert ui.conjoined(conjunction="or", items=items) == expected


def test_a_write_is_asked_about_below_the_step_it_interrupts(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: True)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)
    monkeypatch.setattr(name="input", target=builtins, value=lambda _: "yes")
    ui.PROGRESS.begin(estimate=40, label="restarting into fastboot")
    ui.confirm(force=False, question="Write it?", what="this writes")
    assert ui.PROGRESS.open is False
    said = capsys.readouterr().out
    assert said.index("restarting into fastboot") < said.index("This writes.")


def test_a_write_is_asked_about_once(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: True)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)
    asked = []
    monkeypatch.setattr(
        name="input",
        target=builtins,
        value=lambda prompt: asked.append(prompt) or " YES \n",
    )
    ui.confirm(force=False, question="Write it?", what="this writes")
    assert "This writes.\n\n" in capsys.readouterr().out.replace("\x1b[0m", "")
    assert asked == ["Write it? Type yes or no: "]
    monkeypatch.setattr(name="input", target=builtins, value=lambda _: "no")
    with pytest.raises(ui.FatalError, match="Nothing was written") as declined:
        ui.confirm(force=False, question="Write it?", what="this writes")
    assert declined.value.prefix == ""


def test_a_write_is_asked_about_with_the_ticker_stopped(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: True)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)
    monkeypatch.setattr(name="input", target=builtins, value=lambda _: "yes")
    ui.PROGRESS.begin(estimate=40, label="waiting for fastboot")
    assert ui.PROGRESS.ticker is not None
    ui.confirm(force=False, question="Write it?", what="this writes")
    assert ui.PROGRESS.ticker is None
    assert "This writes.\n\n" in capsys.readouterr().out.replace("\x1b[0m", "")


def test_a_write_is_followed_by_one_blank_line_after_yes(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: True)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)
    monkeypatch.setattr(name="input", target=builtins, value=lambda _: "yes")
    ui.confirm(force=False, question="Write it?", what="this writes")
    ui.say(text="Next.")
    ui.confirm(force=False, question="Write it?", what="this writes")
    ui.warn(text="Careful.")
    out = ui.ANSI_ESCAPE.sub(repl="", string=capsys.readouterr().out)
    assert out == "This writes.\n\n\nNext.\n\nThis writes.\n\n\nCareful.\n"


def test_a_write_with_no_terminal_to_ask_at_names_force(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdin, value=lambda: False)
    with pytest.raises(ui.FatalError, match="Pass --force to write anyway"):
        ui.confirm(force=False, question="Write it?", what="this writes")
    ui.confirm(force=True, question="Write it?", what="this writes")


@pytest.mark.parametrize(
    argnames=("program_path", "want"),
    argvalues=[
        ("/src/firebreak/__main__.py", "Run `python3 -m firebreak stock` again."),
        ("/home/me/.local/bin/firebreak", "Run `firebreak stock` again."),
    ],
)
def test_again(
    *, monkeypatch: pytest.MonkeyPatch, program_path: str, want: str
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=[program_path, "stock"])
    monkeypatch.setattr(name="executable", target=sys, value="/usr/bin/python3")
    assert ui.again() == want


def test_asked_for_names_the_report_as_this_run_was_started(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["/src/firebreak/__main__.py"])
    monkeypatch.setattr(name="executable", target=sys, value="/usr/bin/python3")
    said = ui.asked_for()
    assert "run `python3 -m firebreak report` and paste both this run's output" in said
    assert "#firebreak-support in the 0x7E Labs Discord" in said
    assert "`python3 -m firebreak write-test` then tells" in said


def test_clock() -> None:
    assert time.strptime(ui.clock(), "%H:%M:%S")


@pytest.mark.parametrize(
    argnames=("environment", "want"),
    argvalues=[({"NO_COLOR": "1"}, False), ({"TERM": "dumb"}, False), ({}, True)],
)
def test_color(
    *, environment: dict[str, str], monkeypatch: pytest.MonkeyPatch, want: bool
) -> None:
    tty(monkeypatch=monkeypatch)
    for name, value in environment.items():
        monkeypatch.setenv(name=name, value=value)
    assert ui.color(stream=sys.stdout) is want


def test_color_keeps_color_for_an_empty_no_color(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    tty(monkeypatch=monkeypatch)
    monkeypatch.setenv(name="NO_COLOR", value="")
    assert ui.color(stream=sys.stdout)


def test_color_needs_a_tty(*, monkeypatch: pytest.MonkeyPatch) -> None:
    tty(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: False)
    assert not ui.color(stream=sys.stdout)


def test_color_needs_windows_terminal(*, monkeypatch: pytest.MonkeyPatch) -> None:
    tty(monkeypatch=monkeypatch)
    monkeypatch.setattr(
        name="os", target=ui, value=types.SimpleNamespace(environ={}, name="nt")
    )
    assert not ui.color(stream=sys.stdout)
    monkeypatch.setattr(name="environ", target=ui.os, value={"WT_SESSION": "1"})
    assert ui.color(stream=sys.stdout)


def test_explained_gives_the_replug_once_when_the_message_has_it() -> None:
    ui.SESSION.boot0_erased = True
    said = ui.explained(
        error=ui.FatalError(message=f"stopped. To retry, {ui.replug()}", prefix="")
    )
    assert " ".join(said.split()).count(ui.MOST_RELIABLE) == 1
    assert "If it fails the same way again" not in said


def test_explained_keeps_a_url_whole() -> None:
    error = ui.FatalError(message="no download link on " + URL)
    assert ui.explained(error=error).split("\n") == [
        "ERROR: no download link on",
        URL,
    ]


def test_explained_keeps_newlines() -> None:
    error = ui.FatalError(message="one\ntwo", prefix="")
    assert ui.explained(error=error) == "one\ntwo"


def test_explained_says_nothing_of_boot0_that_is_not_erased() -> None:
    error = ui.FatalError(message="stopped", prefix="")
    ui.SESSION.boot0_erased = False
    assert ui.explained(error=error) == "stopped"


def test_explained_says_the_dot_cannot_start_while_boot0_is_empty() -> None:
    ui.SESSION.boot0_erased = True
    first, _, note = ui.explained(
        error=ui.FatalError(message="stopped", prefix="")
    ).partition("\n\n")
    assert first == "stopped"
    assert " ".join(note.split()) == (
        f"{ui.BOOT0_EMPTY}. If it fails the same way again, {ui.replug()}"
    )
    assert max(len(line) for line in note.split("\n")) <= 79


def test_explained_says_to_replug_into_another_port_while_boot0_is_empty(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=["firebreak", "stock"])
    ui.SESSION.boot0_erased = True
    note = " ".join(
        ui.explained(error=ui.FatalError(message="stopped", prefix="")).split()
    )
    assert f"unplug the {ui.title()}, run `firebreak stock` again, then plug" in note
    assert "into another USB port. A USB 3 port on the computer itself" in note


def test_invocation_names_uvx_for_a_uvx_run(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        name="argv", target=sys, value=["/c/archive-v0/x/bin/firebreak"]
    )
    monkeypatch.setattr(name="prefix", target=sys, value="/c/uv/archive-v0/x")
    monkeypatch.setattr(name="base_prefix", target=sys, value="/usr")
    assert ui.invocation(options=["report"]) == "`uvx firebreak@latest report`"
    monkeypatch.setattr(
        name="base_prefix",
        target=sys,
        value="/c/uv/python/cpython-3.13.12-windows-x86_64-none",
    )
    assert (
        ui.invocation(options=["report"])
        == "`uvx --managed-python firebreak@latest report`"
    )
    monkeypatch.setattr(name="prefix", target=sys, value="/home/me/.venv")
    assert ui.invocation(options=["report"]) == "`firebreak report`"


def test_mark_falls_back_to_ascii(*, monkeypatch: pytest.MonkeyPatch) -> None:
    assert ui.mark() == "✅"
    assert ui.mark(failed=True) == "❌"
    monkeypatch.setattr(
        name="stdout",
        target=sys,
        value=io.TextIOWrapper(buffer=io.BytesIO(), encoding="ascii"),
    )
    assert ui.mark() == "done"
    assert ui.mark(failed=True) == "fail"


def test_paint(*, monkeypatch: pytest.MonkeyPatch) -> None:
    assert ui.paint(code=ui.ANSIColor.RED, text="x") == "x"
    tty(monkeypatch=monkeypatch)
    assert ui.paint(code=ui.ANSIColor.RED, text="x") == "\033[31mx\033[0m"


def test_passed(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.passed(message="ok")
    assert capsys.readouterr().out == "✅ ok\n"


def test_passed_stands_apart_from_what_is_around_it(
    *, capsys: pytest.CaptureFixture[str]
) -> None:
    ui.show(text="a step")
    ui.passed(message="one")
    ui.passed(message="two")
    ui.show(text="after")
    assert capsys.readouterr().out == "a step\n\n✅ one\n✅ two\n\nafter\n"


def test_progress_aligns_two_digit_counts(
    *, capsys: pytest.CaptureFixture[str]
) -> None:
    ui.PROGRESS.steps = 16
    for _ in range(10):
        ui.PROGRESS.begin(label="step")
        ui.PROGRESS.end()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("[ 1/16] step")
    assert lines[-2].startswith("[10/16] step")


def test_progress_ends_every_estimate_in_the_same_column(
    *, capsys: pytest.CaptureFixture[str]
) -> None:
    ui.PROGRESS.steps = 2
    ui.PROGRESS.begin(estimate=345, label="x" * 43)
    ui.PROGRESS.begin(estimate=5, label="short")
    ui.PROGRESS.end()
    first, _, second, _ = capsys.readouterr().out.splitlines()
    assert first == "[ 1/ 2] " + "x" * 43 + " ~345s"
    assert second == "[ 2/ 2] short" + " " * 38 + "   ~5s"


def test_progress_leaves_out_a_count_it_cannot_know(
    *, capsys: pytest.CaptureFixture[str]
) -> None:
    ui.PROGRESS.steps = None
    ui.PROGRESS.begin(estimate=1, label="writing and reading cache")
    ui.PROGRESS.end()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("writing and reading cache")
    assert "/" not in lines[0]
    assert "?" not in lines[1]


def test_progress_marks_a_failed_step(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.PROGRESS.steps = None
    ui.PROGRESS.begin(label="reading")
    ui.PROGRESS.end(failed=True)
    lines = capsys.readouterr().out.splitlines()
    assert "❌   0s" in lines[1]
    assert "✅" not in lines[1]


def test_progress_not_a_tty(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.PROGRESS.steps = 2
    ui.PROGRESS.begin(estimate=1, label="first")
    ui.PROGRESS.begin(label="second")
    ui.PROGRESS.end(skipped=True)
    ui.PROGRESS.end()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("[ 1/ 2] first")
    assert lines[0].endswith("first" + " " * 38 + "   ~1s")
    assert "✅   0s" in lines[1]
    assert lines[2].startswith("[ 2/ 2] second")
    assert "✅ skip" in lines[3]
    assert len(lines) == 4


def test_progress_note_without_a_ticker(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.PROGRESS.note(message="plain")
    assert capsys.readouterr().out == "plain\n"


def test_progress_spins_in_ascii(*, monkeypatch: pytest.MonkeyPatch) -> None:
    stream = io.TextIOWrapper(buffer=io.BytesIO(), encoding="ascii", write_through=True)
    monkeypatch.setattr(name="stdout", target=sys, value=stream)
    monkeypatch.setattr(name="isatty", target=stream, value=lambda: True)
    ui.PROGRESS.begin(label="spin")
    deadline = time.monotonic() + 10
    while b"|" not in stream.buffer.getvalue() and time.monotonic() < deadline:
        time.sleep(0.02)
    ui.PROGRESS.end()
    assert b"spin" in stream.buffer.getvalue()
    assert b"|" in stream.buffer.getvalue()


def test_progress_spins_on_a_tty(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    tty(monkeypatch=monkeypatch)
    ui.PROGRESS.begin(label="spin")
    time.sleep(0.25)
    ui.PROGRESS.note(message="careful")
    time.sleep(0.25)
    ui.PROGRESS.end()
    output = capsys.readouterr().out
    assert output.startswith("[ 1/ ?] spin")
    assert f"{ui.SPINNER[0]}    0s\r[ 1/ ?] spin" in output
    assert "careful" in output
    assert output.endswith(" 0s total\n")
    assert ui.PROGRESS.ticker is None


def test_progress_verbose(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.ARGUMENTS.verbose = True
    ui.PROGRESS.begin(label="loud")
    ui.PROGRESS.end()
    first, second = capsys.readouterr().out.splitlines()
    assert time.strptime(first[:8], "%H:%M:%S")
    assert first[9:].startswith("[ 1/ ?] loud")
    assert time.strptime(second[:8], "%H:%M:%S")


def test_say(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ui.say(text="plain")
    tty(monkeypatch=monkeypatch)
    ui.warn(text="yellow")
    assert capsys.readouterr().out == "plain\n\n\033[33myellow\033[0m\n"


def test_say_and_warn_keep_a_url_whole(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.say(text="see " + URL)
    ui.warn(text="see " + URL)
    assert capsys.readouterr().out == f"see\n{URL}\n\nsee\n{URL}\n"


def test_show_separates_kinds(*, capsys: pytest.CaptureFixture[str]) -> None:
    ui.show(text="a")
    ui.show(text="b")
    ui.show(kind=ui.Kind.WARN, text="c")
    ui.show(text="d")
    assert capsys.readouterr().out == "a\nb\n\nc\n\nd\n"


@pytest.mark.parametrize(
    argnames=("seconds", "want"),
    argvalues=[(59, "59s"), (60, "1m 00s"), (125, "2m 05s")],
)
def test_since(*, monkeypatch: pytest.MonkeyPatch, seconds: int, want: str) -> None:
    monkeypatch.setattr(name="monotonic", target=time, value=lambda: 1000.0 + seconds)
    assert ui.since(start=1000.0) == want


def test_status(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    ui.status(text="waiting")
    assert capsys.readouterr().out == "waiting\n"
    tty(monkeypatch=monkeypatch)
    ui.status(text="waiting")
    assert capsys.readouterr().out == "\r\033[33mwaiting\033[0m\033[K"
    monkeypatch.setenv(name="TERM", value="dumb")
    ui.status(text="waiting")
    assert capsys.readouterr().out == "\r" + "waiting".ljust(79)


def test_stop_halts_progress_and_fills(
    *, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    tty(monkeypatch=monkeypatch)
    monkeypatch.setattr(name="isatty", target=sys.stderr, value=lambda: True)
    ui.PROGRESS.begin(label="step")
    with pytest.raises(expected_exception=SystemExit) as raised:
        ui.stop(error=ui.FatalError(message="word " * 30))
    text = str(raised.value)
    assert text.startswith("\033[31mERROR: word")
    assert "\n" in text
    assert ui.PROGRESS.ticker is None
    assert ui.SESSION.shown == ui.Kind.ERROR
    assert capsys.readouterr().out.endswith("\n")


def test_stop_is_plain_without_color() -> None:
    ui.SESSION.shown = ui.Kind.INFO
    with pytest.raises(expected_exception=SystemExit) as raised:
        ui.stop(error=ui.FatalError(message="one\ntwo", prefix=""))
    assert str(raised.value) == "one\ntwo"


def test_title_names_the_device_a_run_with_no_target_read(
    *, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(name="target", target=ui.ARGUMENTS, value="")
    monkeypatch.setattr(name="device", target=ui.SESSION, value=RADAR)
    assert ui.title() == "Echo (2nd Generation)"


@pytest.mark.parametrize(
    ("target", "want"),
    [
        (TARGETS[BISCUIT]["stock"], "Echo Dot (2nd Generation)"),
        (TARGETS[RADAR]["stock"], "Echo (2nd Generation)"),
        ("", "Echo"),
    ],
)
def test_title_names_the_target_s_device(
    *, monkeypatch: pytest.MonkeyPatch, target: object, want: str
) -> None:
    monkeypatch.setattr(name="target", target=ui.ARGUMENTS, value=target)
    assert ui.title() == want


@pytest.mark.parametrize(
    ("argv", "prefix", "said"),
    [
        (
            "/c/archive-v0/x/bin/firebreak",
            "/c/uv/archive-v0/x",
            ("run", "uvx firebreak@latest"),
        ),
        (
            "/home/me/.venv/bin/firebreak",
            "/home/me/.venv",
            ("run", "uvx firebreak@latest"),
        ),
        ("/home/me/src/firebreak/__main__.py", "/usr", ("run", "uvx firebreak@latest")),
    ],
)
def test_upgrade_always_offers_uvx(
    *, argv: str, monkeypatch: pytest.MonkeyPatch, prefix: str, said: tuple[str, str]
) -> None:
    monkeypatch.setattr(name="argv", target=sys, value=[argv])
    monkeypatch.setattr(name="prefix", target=sys, value=prefix)
    monkeypatch.setattr(name="base_prefix", target=sys, value="/usr")
    assert ui.upgrade() == said


def tty(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="isatty", target=sys.stdout, value=lambda: True)
    monkeypatch.delenv(name="NO_COLOR", raising=False)
    monkeypatch.setenv(name="TERM", value="xterm")
    monkeypatch.setenv(name="WT_SESSION", value="1")
