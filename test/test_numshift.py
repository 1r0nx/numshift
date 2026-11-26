"""Tests for numshift. Run from the repo root with `python3 -m pytest`."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
import numshift as N  # noqa: E402

SCRIPT = os.path.join(ROOT, "numshift.py")


def cli(*args, stdin=b""):
    return subprocess.run([sys.executable, SCRIPT, *args], input=stdin,
                          capture_output=True, timeout=30)


@pytest.mark.parametrize("value,src,dst,expected", [
    ("ff", 16, 10, "255"),
    ("255", 10, 2, "11111111"),
    ("777", 8, 16, "1FF"),
    ("-10", 2, 10, "-2"),
    ("0", 10, 16, "0"),
    ("11111111", 2, 16, "FF"),
])
def test_convert_known_values(value, src, dst, expected):
    assert N.convert(value, src, dst) == expected


@pytest.mark.parametrize("value,src", [("g", 16), ("2", 2), ("", 10), ("1.5", 10)])
def test_convert_rejects_invalid_numbers(value, src):
    assert N.convert(value, src, 10) is None


@pytest.mark.parametrize("token,expected", [
    ("bin", (2, "bin")), ("HEX", (16, "hex")), ("8", (8, "oct")), ("10", (10, "dec")),
    ("3", (None, None)), ("hexa", (None, None)), ("", (None, None)),
])
def test_resolve_base(token, expected):
    assert N.resolve_base(token) == expected


def test_split_numbers_accepts_spaces_and_commas():
    assert N.split_numbers("1, 2  ,3\n4") == ["1", "2", "3", "4"]


def test_cli_converts_arguments():
    r = cli("ff", "10", "-f", "hex", "-t", "dec")  # 0x10 = 16
    assert r.returncode == 0 and r.stdout.decode().strip() == "255 16"


def test_cli_converts_stdin():
    r = cli("-f", "dec", "-t", "hex", stdin=b"255\n16\n")
    assert r.returncode == 0 and r.stdout.decode().strip() == "FF 10"


def test_cli_invalid_base_is_usage_error():
    r = cli("1", "-f", "base7", "-t", "dec")
    assert r.returncode == 2 and b"invalid input base" in r.stderr


def test_cli_only_invalid_numbers_fails():
    r = cli("zz", "-f", "hex", "-t", "dec")
    assert r.returncode == 1 and b"is not a hex number" in r.stderr


def test_cli_mixed_valid_and_invalid_keeps_valid_results():
    r = cli("ff", "zz", "-f", "hex", "-t", "dec")
    assert r.returncode == 0
    assert r.stdout.decode().strip() == "255"
    assert b"'zz' is not a hex number" in r.stderr
