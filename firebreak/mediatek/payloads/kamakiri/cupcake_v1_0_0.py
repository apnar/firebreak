from __future__ import annotations

import time
from typing import TYPE_CHECKING

from firebreak.mediatek.payloads.amonet.payload import BLOCK_SIZE, Command, framed
from firebreak.mediatek.payloads.kamakiri import donut_v1_0_0

if TYPE_CHECKING:
    from collections.abc import Sequence

KICK_EVERY = 8
PACE = 0.001
STAGE1_SHA256 = "174bad4e3bbd0d9e3d45cab478d37ca932466c322214c31eaed70cfea3b9185c"


class Client(donut_v1_0_0.Client):
    SHA256 = "0358545bc4ae88b0c9ed6e368ebcd002930db539a6b2b23a6f0d60d3bd39ccad"

    def _send(self, *, arguments: Sequence[int] = (), command: int) -> None:
        frame = framed(arguments=arguments, command=command)
        for word in range(0, len(frame), 4):
            self.port.write(data=frame[word : word + 4])
            time.sleep(PACE)

    def read_block(self, *, index: int) -> bytes:
        if index % KICK_EVERY == 0:
            self.kick()
        return super().read_block(index=index)

    def read_blocks(self, *, count: int, index: int) -> bytes:
        return b"".join(self.read_block(index=index + each) for each in range(count))

    def write_blocks(self, *, data: bytes, index: int) -> None:
        count, remainder = divmod(len(data), BLOCK_SIZE)
        if remainder:
            message = f"{len(data)} bytes is not a whole number of blocks"
            raise ValueError(message)
        for each in range(count):
            if (index + each) % KICK_EVERY == 0:
                self.kick()
            self._send(arguments=(index + each,), command=Command.WRITE_BLOCK)
            self.port.write(data=data[each * BLOCK_SIZE : (each + 1) * BLOCK_SIZE])
            self._acknowledge(label=f"write of block {index + each}")
