"""Assertion helpers shared across the suite."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterable


def points_approx(points: Iterable[tuple[float, float]]) -> list[object]:
    """Wrap each point in ``pytest.approx`` so a point sequence compares coordinate-wise.

    ``pytest.approx`` refuses nested containers from 9.2 on, and every motif
    yields points, so the tolerance has to sit on each coordinate rather than
    on the list.
    """
    return [pytest.approx(point) for point in points]
