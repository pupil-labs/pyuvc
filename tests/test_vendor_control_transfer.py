import gc
from enum import IntEnum
from unittest.mock import MagicMock

import numpy as np
import pytest
import uvc


@pytest.fixture
def capture():
    # Run __cinit__ only. __init__ would enumerate and open real devices.
    return uvc.Capture.__new__(uvc.Capture, "unused")


@pytest.mark.parametrize(
    "kind, data",
    [(0x40, b""), (0x40, bytes(65535)), (0xC0, 0), (0xC0, 65535)],
    ids=["empty-out", "max-out", "empty-in", "max-in"],
)
def test_closed_capture(capture, kind, data):
    capture.close()
    with pytest.raises(RuntimeError, match="closed"):
        capture.vendor_control_transfer(kind, 255, 65535, 65535, data, timeout=5000)


@pytest.mark.parametrize("kind", [0, 0x80, 0x21, 0xA1, 0x41, 0xC1, 0x42, 0xC2, 0x140])
def test_only_device_vendor_requests(capture, kind):
    with pytest.raises(ValueError, match="request_type"):
        capture.vendor_control_transfer(kind, 0, 0, 0, 1 if kind & 0x80 else b"x")


@pytest.mark.parametrize(
    "field, low, high",
    [
        ("request_type", -1, 256),
        ("request", -1, 256),
        ("value", -1, 65536),
        ("index", -1, 65536),
        ("data_or_length", -1, 65536),
        ("timeout", 0, 5001),
    ],
)
def test_integer_fields(capture, field, low, high):
    args = dict(request_type=0xC0, request=0, value=0, index=0, data_or_length=1)
    for bad in (low, high, 1 << 64):
        args[field] = bad
        with pytest.raises(ValueError):
            capture.vendor_control_transfer(**args)
    for bad in (True, np.bool_(True), 1.5, b"1"):
        args[field] = bad
        with pytest.raises(TypeError):
            capture.vendor_control_transfer(**args)


def test_integer_request_fields(capture):
    class Request(IntEnum):
        READ = 1

    length = MagicMock()
    length.__index__.return_value = 2
    with pytest.raises(RuntimeError, match="closed"):
        capture.vendor_control_transfer(0xC0, Request.READ, np.uint16(0), 0, length)
    length.__index__.assert_called_once_with()


@pytest.mark.parametrize("data", [1, "abc", bytearray(b"abc"), None])
def test_out_requires_bytes(capture, data):
    with pytest.raises(TypeError, match="bytes"):
        capture.vendor_control_transfer(0x40, 0, 0, 0, data)


def test_oversized_out(capture):
    with pytest.raises(ValueError, match="length"):
        capture.vendor_control_transfer(0x40, 0, 0, 0, bytes(65536))


@pytest.mark.filterwarnings("error::pytest.PytestUnraisableExceptionWarning")
def test_collect_capture_cycle():
    cap = uvc.Capture.__new__(uvc.Capture, "unused")
    cap.controls.append(cap)
    del cap
    gc.collect()
