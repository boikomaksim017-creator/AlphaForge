"""Pixel-space alignment of a reference and a target canvas."""


def reference_origin(target_size: tuple[int, int], reference_size: tuple[int, int],
                     pivot: tuple[int, int]) -> tuple[float, float]:
    """Align normalized pivots without stretching either image."""
    return tuple((target - reference) * percent / 100
                 for target, reference, percent in zip(target_size, reference_size, pivot))
