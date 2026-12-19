from __future__ import annotations

import struct

import pytest
from conftest import FakePort

from firebreak.mediatek.payloads.amonet.payload import PAYLOAD_MAGIC, Command
from firebreak.mediatek.payloads.kamakiri import cupcake_v1_0_0
from firebreak.mediatek.payloads.kamakiri.donut_v1_0_0 import DonutCommand

ACK = b"\xd0\xd0\xd0\xd0"
BLOCK = bytes(range(256)) * 2
IMPORTED = frozenset({"BLOCK_SIZE", "TYPE_CHECKING"})
MEASURED = {
    "KICK_EVERY": 8,
    "PACE": 0.001,
    "STAGE1_SHA256": "174bad4e3bbd0d9e3d45cab478d37ca932466c322214c31eaed70cfea3b9185c",
}


@pytest.fixture
def paced(*, monkeypatch: pytest.MonkeyPatch) -> list[float]:
    pauses: list[float] = []
    monkeypatch.setattr(name="sleep", target=cupcake_v1_0_0.time, value=pauses.append)
    return pauses


def framed(*, arguments: tuple[int, ...] = (), command: int) -> bytes:
    return struct.pack(f">{2 + len(arguments)}I", PAYLOAD_MAGIC, command, *arguments)


def payload_port(*, replies: bytes = b"") -> tuple[cupcake_v1_0_0.Client, FakePort]:
    port = FakePort(replies=replies)
    return cupcake_v1_0_0.Client(port=port, timeout=0), port


def test_a_command_goes_out_one_word_at_a_time(paced: list[float]) -> None:
    client, port = payload_port()
    client.kick()
    frame = framed(command=DonutCommand.KICK_WATCHDOG)
    assert bytes(port.written) == frame
    assert paced == [cupcake_v1_0_0.PACE] * (len(frame) // 4)


@pytest.mark.usefixtures("paced")
def test_a_read_kicks_the_watchdog_every_eighth_block() -> None:
    client, port = payload_port(replies=BLOCK * 3)
    assert client.read_blocks(count=3, index=7) == BLOCK * 3
    assert bytes(port.written) == (
        framed(arguments=(7,), command=Command.READ_BLOCK)
        + framed(command=DonutCommand.KICK_WATCHDOG)
        + framed(arguments=(8,), command=Command.READ_BLOCK)
        + framed(arguments=(9,), command=Command.READ_BLOCK)
    )


def test_a_write_of_a_part_block_is_refused() -> None:
    client, port = payload_port()
    with pytest.raises(expected_exception=ValueError, match="513 bytes"):
        client.write_blocks(data=BLOCK + b"\0", index=0)
    assert not port.written


@pytest.mark.usefixtures("paced")
def test_a_write_sends_one_block_at_a_time_and_kicks_every_eighth() -> None:
    client, port = payload_port(replies=ACK * 2)
    client.write_blocks(data=BLOCK + BLOCK[::-1], index=15)
    assert bytes(port.written) == (
        framed(arguments=(15,), command=Command.WRITE_BLOCK)
        + BLOCK
        + framed(command=DonutCommand.KICK_WATCHDOG)
        + framed(arguments=(16,), command=Command.WRITE_BLOCK)
        + BLOCK[::-1]
    )


def test_every_constant_is_pinned_by_hand() -> None:
    names = {name for name in vars(cupcake_v1_0_0) if name.isupper()}
    assert names - IMPORTED == set(MEASURED)
    for name, value in MEASURED.items():
        assert getattr(cupcake_v1_0_0, name) == value, name
    assert cupcake_v1_0_0.Client.SHA256 == (
        "0358545bc4ae88b0c9ed6e368ebcd002930db539a6b2b23a6f0d60d3bd39ccad"
    )
