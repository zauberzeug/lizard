import math

from pytest import approx

from lizard_host import ClockOffset, parse_core_line


def test_parse_core_line():
    line = parse_core_line('core 12345 1.500 true')
    assert line is not None and (line.millis, line.values) == (12345, [12345, 1.5, True])
    assert parse_core_line('core') is not None and parse_core_line('core').millis is None
    assert parse_core_line('bus[1]: core 1') is None


def test_parse_core_line_with_strings():
    line = parse_core_line('core 12345 "my \\"robot\\"" "C:\\\\x" "" "tab\there" "two\\nlines\\r\\t\\b\\f" false')
    assert line is not None and line.values == [
        12345, 'my "robot"', 'C:\\x', '', 'tab\there', 'two\nlines\r\t\b\f', False]
    error = '"startup skipped after 2 failed boots (module \\"b\\" (Output): pin 13 is already used by module \\"a\\")"'
    line = parse_core_line(f'core {error} 1.50')
    assert line is not None and line.values == [
        'startup skipped after 2 failed boots (module "b" (Output): pin 13 is already used by module "a")', 1.5]


def test_parse_core_line_with_words_that_are_no_json():
    line = parse_core_line('core nan -nan inf -inf 1.50')
    assert line is not None and len(line.values) == 5
    assert all(isinstance(value, float) for value in line.values)
    assert [math.isnan(value) for value in line.values] == [True, True, False, False, False]  # type: ignore[arg-type]
    assert line.values[2:] == [math.inf, -math.inf, 1.5]
    line = parse_core_line('core "a"b\\c" 1 "a b"c"')  # a firmware before 0.17.0 does not escape
    assert line is not None and line.values == ['"a"b\\c"', 1, '"a', 'b"c"']
    assert parse_core_line('core true 1') is not None and parse_core_line('core true 1').millis is None


def test_clock_offset():
    offset = ClockOffset()
    assert offset.host_time(1000) is None
    assert offset.update(101.0, 1000) == 100.0
    assert offset.update(102.02, 2000) == approx(100.01)
    assert offset.host_time(3000) == approx(103.01)
    assert offset.update(50.0, 3000) == 47.0  # a restart starts anew
