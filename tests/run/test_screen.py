from __future__ import annotations

import pathlib
import subprocess
from typing import TYPE_CHECKING

import pytest

from firebreak.devices.biscuit import BISCUIT
from firebreak.devices.rook import ROOK
from firebreak.run import screen
from firebreak.ui import PROGRESS, SESSION

if TYPE_CHECKING:
    from collections.abc import Callable

    from conftest import FakeAdb


ARC = (0xFF, 0xFF, 0xFF)
RADIUS = 231
TRACK = (0x30, 0x30, 0x30)
WIDTH = 6


class Inline:
    def __init__(self, *, target: Callable[[], None], **_: object) -> None:
        self.target = target

    def start(self) -> None:
        self.target()


@pytest.fixture(autouse=True)
def hidden(*, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(name="screen", target=SESSION, value=None)
    monkeypatch.setattr(name="RING", target=screen, value=screen.Ring())
    monkeypatch.setattr(name="Thread", target=screen.threading, value=Inline)


def covered(*, adb: FakeAdb) -> None:
    adb.answers["kill -STOP"] = [screen.STARTED]
    screen.cover(device=ROOK)


def pixel(*, frame: bytes, x: int, y: int) -> tuple[int, int, int]:
    offset = (y * screen.SIZE + x) * 4
    return frame[offset], frame[offset + 1], frame[offset + 2]


def targets(*, adb: FakeAdb) -> list[str]:
    return [
        command
        for command in adb.commands(holding="/target")
        if command.startswith("echo ") and "stop" not in command
    ]


def test_a_countdown_clears_an_earlier_tap(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    screen.countdown(seconds=10)
    assert adb.commands(holding=f"rm -f {screen.REMOTE}/touched")


def test_a_countdown_fills_the_whole_countdown_ring(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    touched = screen.countdown(seconds=10)
    assert not touched.is_set()
    started = adb.commands(holding="kill -STOP")[-1]
    assert "frame=starting" in started
    assert f"'0 {screen.COUNTDOWN_POSITIONS} 1000 100'" in started
    assert adb.commands(holding="getevent -c 1")


def test_a_countdown_that_does_not_draw_is_never_touched(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    adb.answers["kill -STOP"] = [""]
    touched = screen.countdown(seconds=10)
    assert not touched.is_set()
    assert not adb.commands(holding="getevent")


def test_a_countdown_without_a_cover_is_never_touched(*, adb: FakeAdb) -> None:
    touched = screen.countdown(seconds=10)
    assert not touched.is_set()
    assert adb.asked == []


def test_a_cover_already_up_is_not_pushed_again(*, adb: FakeAdb) -> None:
    adb.answers[screen.COVERED] = [screen.COVERED]
    screen.cover(device=ROOK)
    assert SESSION.screen is not None
    assert screen.RING.covered
    assert not adb.commands(holding="kill -STOP")
    assert not [words for words in adb.asked if words[1] == "push"]


def test_a_cover_draws_the_empty_ring_before_the_rest_is_pushed(
    *, adb: FakeAdb
) -> None:
    covered(adb=adb)
    said = [words[-1] for words in adb.asked]
    pushes = [at for at, words in enumerate(adb.asked) if words[1] == "push"]
    blanked = said.index(screen.BLANKED)
    assert [adb.asked[at][-1] for at in pushes] == [screen.REMOTE, screen.FRAMES]
    assert pushes[0] < blanked < pushes[1]


def test_a_cover_lost_from_sight_is_still_released_at_the_end(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    screen.forget(left=False)
    PROGRESS.begin(estimate=5, label="away")
    PROGRESS.end()
    assert targets(adb=adb) == []
    screen.release()
    assert len(adb.commands(holding="kill -CONT")) == 1


def test_a_cover_that_cannot_stop_twrp_releases_it(*, adb: FakeAdb) -> None:
    adb.answers["kill -STOP"] = [""]
    screen.cover(device=ROOK)
    assert SESSION.screen is None
    assert adb.commands(holding="kill -CONT")
    assert [words[-1] for words in adb.asked if words[1] == "push"] == [screen.REMOTE]


def test_a_cover_that_does_not_draw_resumes_twrp(*, adb: FakeAdb) -> None:
    screen.cover(device=ROOK)
    assert SESSION.screen is None
    assert adb.commands(holding="kill -CONT")


def test_a_cover_whose_frames_do_not_push_releases_twrp(*, adb: FakeAdb) -> None:
    adb.answers["kill -STOP"] = [screen.STARTED]
    adb.answers[screen.FRAMES] = [(1, "adb: error: no devices")]
    screen.cover(device=ROOK)
    assert SESSION.screen is None
    assert adb.commands(holding="kill -CONT")


def test_a_cover_whose_loop_is_gone_is_drawn_again(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    assert adb.commands(holding=f"{screen.HALT}; rm -rf {screen.REMOTE}")


def test_a_device_seen_away_from_twrp_is_not_released(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    screen.forget(left=True)
    screen.release()
    assert not adb.commands(holding="kill -CONT")


def test_a_device_without_a_screen_is_left_alone(*, adb: FakeAdb) -> None:
    screen.cover(device=BISCUIT)
    assert adb.asked == []
    assert SESSION.screen is None


def test_a_failed_push_leaves_twrp_running(*, adb: FakeAdb) -> None:
    adb.answers["firebreak-screen"] = ["", "", (1, "adb: error: no devices")]
    screen.cover(device=ROOK)
    assert SESSION.screen is None
    assert not adb.commands(holding="kill -STOP")


def test_a_missing_adb_does_not_stop_the_run(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    adb.answers["/target"] = [FileNotFoundError("adb")]
    screen.advance(estimate=5)
    assert SESSION.screen is not None


def test_a_push_that_times_out_leaves_twrp_running(*, adb: FakeAdb) -> None:
    adb.answers["firebreak-screen"] = [
        "",
        "",
        subprocess.TimeoutExpired(cmd="adb", timeout=120),
    ]
    screen.cover(device=ROOK)
    assert SESSION.screen is None


def test_a_screen_that_stops_answering_does_not_stop_the_run(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    adb.answers["/target"] = [subprocess.TimeoutExpired(cmd="adb", timeout=20)]
    screen.advance(estimate=5)
    screen.release()
    assert SESSION.screen is None


def test_a_step_past_the_weighed_estimate_holds_the_ring_full(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    PROGRESS.step, PROGRESS.steps = 0, 1
    screen.weigh(seconds=10, steps=1)
    PROGRESS.begin(estimate=30, label="long")
    PROGRESS.begin(estimate=5, label="after")
    PROGRESS.end()
    assert targets(adb=adb)[-2:] == [
        f"echo 0 500 3000 {screen.CAPPED} > {screen.REMOTE}/target",
        f"echo 500 500 500 {screen.CAPPED} > {screen.REMOTE}/target",
    ]


def test_a_tap_at_the_end_of_a_countdown_still_counts(*, adb: FakeAdb) -> None:
    assert not screen.tapped()
    covered(adb=adb)
    screen.countdown(seconds=10)
    adb.answers["/touched ]"] = [screen.TOUCHED]
    assert screen.tapped()


def test_a_tap_in_a_countdown_is_reported(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    adb.answers["getevent"] = [screen.TOUCHED]
    assert screen.countdown(seconds=10).is_set()


def test_an_unknown_step_count_holds_the_ring(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    PROGRESS.step, PROGRESS.steps = 0, 0
    PROGRESS.begin(estimate=10, label="unknown")
    PROGRESS.end()
    assert targets(adb=adb)[-1].startswith("echo 0 0 1000 ")


def test_each_step_fills_its_share_of_the_run(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    PROGRESS.step, PROGRESS.steps = 0, 4
    PROGRESS.begin(estimate=10, label="first")
    PROGRESS.begin(estimate=10, label="second")
    PROGRESS.end()
    assert [command.split()[1:3] for command in targets(adb=adb)] == [
        ["0", "125"],
        ["125", "250"],
    ]


def test_each_whole_frame_is_the_ring_filled_to_its_position(*, adb: FakeAdb) -> None:
    pushed: dict[str, bytes] = {}

    def kept() -> str:
        folder = pathlib.Path(adb.asked[-1][2]) / "running"
        pushed.update({
            path.name: path.read_bytes() for path in (folder / "k").iterdir()
        })
        return ""

    adb.answers["kill -STOP"] = [screen.STARTED]
    adb.answers[screen.FRAMES] = [kept]
    screen.cover(device=ROOK)
    base, deltas = screen.frames(name="running")
    full = bytearray(base)
    for row, data in deltas[: screen.KEYFRAMES * 2]:
        full[row * screen.ROW : row * screen.ROW + len(data)] = data
    assert len(pushed) == screen.POSITIONS // screen.KEYFRAMES
    assert pushed[f"{screen.KEYFRAMES * 2:04d}"] == bytes(full)


def test_releasing_a_cover_resumes_twrp_once(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    screen.release()
    screen.release()
    assert len(adb.commands(holding="kill -CONT")) == 1
    assert SESSION.screen is None


def test_releasing_a_screen_never_covered_sends_nothing(*, adb: FakeAdb) -> None:
    screen.release()
    assert adb.asked == []


def test_resuming_after_a_countdown_redraws_where_the_run_was(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    PROGRESS.step, PROGRESS.steps = 0, 2
    PROGRESS.begin(estimate=10, label="first")
    PROGRESS.begin(estimate=10, label="second")
    PROGRESS.end()
    screen.countdown(seconds=10)
    screen.resume()
    started = adb.commands(holding="kill -STOP")[-1]
    assert "frame=running" in started
    assert "'250 250 0'" in started


def test_resuming_that_does_not_draw_resumes_twrp(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    adb.answers["kill -STOP"] = [""]
    screen.resume()
    assert SESSION.screen is None
    assert adb.commands(holding="kill -CONT")


def test_resuming_without_a_cover_sends_nothing(*, adb: FakeAdb) -> None:
    screen.resume()
    assert adb.asked == []


def test_steps_after_a_weighed_span_fill_by_count(*, adb: FakeAdb) -> None:
    covered(adb=adb)
    PROGRESS.step, PROGRESS.steps = 0, 4
    screen.weigh(seconds=100, steps=2)
    for estimate in (10, 90, 5):
        PROGRESS.begin(estimate=estimate, label="step")
    PROGRESS.end()
    assert [command.split()[1:3] for command in targets(adb=adb)] == [
        ["0", "25"],
        ["25", "250"],
        ["250", "375"],
    ]


def test_the_flood_alternates_two_packets_of_whole_events() -> None:
    flood = screen.flooded(events=((3, 0x35, 1), (0, 0, 0), (3, 0x35, 2), (0, 0, 0)))
    events = [
        screen.EVENT.unpack_from(flood, offset)[2:]
        for offset in range(0, len(flood), screen.EVENT.size)
    ]
    assert len(flood) % screen.EVENT.size == 0
    assert len(events) == 2 * screen.FLOOD
    assert events[:4] == [(3, 0x35, 1), (0, 0, 0), (3, 0x35, 2), (0, 0, 0)]


def test_the_ring_fills_clockwise_from_twelve_o_clock() -> None:
    base, deltas = screen.frames(name="running")
    assert len(deltas) == screen.POSITIONS
    top = pixel(frame=base, x=240, y=240 - RADIUS)
    assert top == TRACK
    first_row, first = deltas[0]
    assert first_row == 240 - RADIUS - WIDTH // 2
    full = bytearray(base)
    for row, data in deltas:
        full[row * screen.ROW : row * screen.ROW + len(data)] = data
    assert pixel(frame=bytes(full), x=240, y=240 - RADIUS) == ARC
    assert pixel(frame=bytes(full), x=240 + RADIUS, y=240) == ARC
    assert pixel(frame=bytes(full), x=0, y=0) == (0, 0, 0)
    quarter = deltas[screen.POSITIONS // 4 - 1][0]
    assert 200 < quarter < 260
    assert first
