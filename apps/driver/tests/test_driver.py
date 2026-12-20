# SPDX-License-Identifier: GPL-3.0-or-later
"""Which driver the GPU runs, from made-up readings, and one real reading of this PC."""

from __future__ import annotations

import sys

import pytest

from gpu_driver import driver
from gpu_driver.driver import Gpu


@pytest.mark.parametrize("gpu, found", [
    (None, (driver.NO_BOARD, "")),
    (Gpu("BasicDisplay", "10.0.26100.1"), (driver.NONE, "")),
    (Gpu(), (driver.NONE, "")),
    *((Gpu("BC250KMD", "40.7.216.1", checksum.upper()), (driver.RIGHT, name)) for checksum, name in driver.BUILDS.items()),
    (Gpu("bc250kmd", "40.7.216.117", "00"), (driver.OTHER, "40.7.216.117")),       # the version alone is not enough
    (Gpu("bc250kmd", "40.7.216.117"), (driver.OTHER, "40.7.216.117")),
])
def test_the_right_driver_is_told_apart(gpu, found):
    assert driver.read(lambda: gpu) == found


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows' registry")
def test_this_pc_answers():
    found, version = driver.read()
    assert found in (driver.NO_BOARD, driver.NONE, driver.OTHER, driver.RIGHT) and isinstance(version, str)
