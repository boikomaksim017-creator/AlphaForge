"""Integer pixel geometry for reusable crop rectangles."""

CropBox = tuple[int, int, int, int]


def place_crop(x: int, y: int, width: int, height: int,
               image_width: int, image_height: int) -> CropBox:
    """Move a rectangle inside the source without changing its dimensions."""
    if not (1 <= width <= image_width and 1 <= height <= image_height):
        raise ValueError("Crop dimensions exceed source dimensions")
    left = max(0, min(x, image_width - width))
    top = max(0, min(y, image_height - height))
    return left, top, left + width, top + height
