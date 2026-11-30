from pytest import approx

from lizard_host import ClockOffset, parse_core_line, unquote


def test_parse_core_line():
    line = parse_core_line('core 12345 1.500 true')
    assert line is not None and (line.millis, line.values) == (12345, ['12345', '1.500', 'true'])
    assert parse_core_line('core') is not None and parse_core_line('core').millis is None
    assert parse_core_line('bus[1]: core 1') is None


def test_parse_core_line_with_strings():
    line = parse_core_line('core 12345 "my \\"robot\\"" "C:\\\\x" "" true')
    assert line is not None and line.values == ['12345', '"my \\"robot\\""', '"C:\\\\x"', '""', 'true']
    assert [unquote(value) for value in line.values] == ['12345', 'my "robot"', 'C:\\x', '', 'true']
    error = '"startup skipped after 2 failed boots (module \\"b\\" (Output): pin 13 is already used by module \\"a\\")"'
    line = parse_core_line(f'core {error} 1.50')
    assert line is not None and line.values == [error, '1.50']
    assert unquote(error) == ('startup skipped after 2 failed boots '
                              '(module "b" (Output): pin 13 is already used by module "a")')
    assert unquote('"unterminated') == '"unterminated'


def test_clock_offset():
    offset = ClockOffset()
    assert offset.host_time(1000) is None
    assert offset.update(101.0, 1000) == 100.0
    assert offset.update(102.02, 2000) == approx(100.01)
    assert offset.host_time(3000) == approx(103.01)
    assert offset.update(50.0, 3000) == 47.0  # a restart starts anew
