"""The ``core`` lines of ``core.output(...)`` with their values, and the offset between the two clocks."""
import json
import re
from collections import deque
from dataclasses import dataclass
from typing import Deque, Iterator, List, Optional, Union

Value = Union[bool, int, float, str]

WORD = re.compile(r'\S+')
DECODER = json.JSONDecoder(strict=False)  # a control character inside a string does not refuse the value


@dataclass
class CoreLine:
    """A line ``core <values>...`` of ``core.output(...)``, e.g. ``core.output("core.millis motor.position")``."""
    values: List[Value]  # the values after "core", decoded

    @property
    def millis(self) -> Optional[int]:
        """The first value if it is an integer, as when the output starts with ``core.millis`` like in RoSys."""
        first = self.values[0] if self.values else None
        return first if isinstance(first, int) and not isinstance(first, bool) else None


def parse_core_line(text: str) -> Optional[CoreLine]:
    """Parse a line given without checksum, or return None if it is no ``core`` line.

    Each value is read as JSON, which is how the firmware prints them: ``true`` and ``false`` give a bool,
    a string ``"..."`` gives a str with its ``\\"``, ``\\\\``, ``\\n``, ``\\r``, ``\\t``, ``\\b`` and ``\\f`` resolved,
    spaces inside it and all,
    and a number gives an int or a float as printed, since a float with precision 0 prints without a decimal point.
    A word that is no JSON value, e.g. ``nan`` or ``inf``, is a float if Python reads it as one,
    else the word as printed.
    """
    words = text.split(maxsplit=1)
    if not words or words[0] != 'core':
        return None
    return CoreLine(list(_decode_values(words[1] if len(words) > 1 else '')))


def _decode_values(text: str) -> Iterator[Value]:
    pos = 0
    while (match := WORD.search(text, pos)) is not None:
        pos = match.start()
        try:
            value, end = DECODER.raw_decode(text, pos)
        except json.JSONDecodeError:
            value, end = None, -1
        ends_at_space = end == len(text) or (end > pos and text[end].isspace())
        if isinstance(value, (bool, int, float, str)) and ends_at_space:
            yield value
            pos = end
            continue
        word = match.group()  # no JSON value, or one that does not end at a space, e.g. "a"b of a firmware before 0.17
        try:
            yield float(word)
        except ValueError:
            yield word
        pos = match.end()


class ClockOffset:
    """The host time minus the microcontroller's time, averaged over the last samples.

    Feed it the host time a line with ``millis`` arrived at, e.g. of a ``core`` line or a telemetry frame.
    A sample that differs by more than ``jump`` seconds from the average, e.g. after a restart of the
    microcontroller, starts the average anew.
    """

    def __init__(self, history: int = 100, jump: float = 0.1) -> None:
        self.jump = jump
        self._samples: Deque[float] = deque(maxlen=history)
        self.value: Optional[float] = None
        """the offset in seconds, None until the first sample"""

    def update(self, host_time: float, millis: float) -> float:
        """Add a sample and return the new offset in seconds."""
        sample = host_time - millis / 1000
        if self.value is not None and abs(sample - self.value) > self.jump:
            self._samples.clear()
        self._samples.append(sample)
        self.value = sum(self._samples) / len(self._samples)
        return self.value

    def host_time(self, millis: float) -> Optional[float]:
        """Map a time of the microcontroller to host time, or return None while the offset is unknown."""
        return None if self.value is None else millis / 1000 + self.value

    def reset(self) -> None:
        self._samples.clear()
        self.value = None
