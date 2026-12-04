"""Compare rectangular regions of caller-supplied, packed pixel buffers."""
from hashlib import sha256


def region_digest(pixels: bytes, *, image_width: int, image_height: int,
                  x: int, y: int, width: int, height: int, bytes_per_pixel: int = 4) -> str:
    """Hash the selected rows of a top-down buffer with tightly packed pixels."""
    if any(type(value) is not int for value in (
        image_width, image_height, x, y, width, height, bytes_per_pixel
    )):
        raise TypeError("Dimensions and coordinates must be integers.")
    if (min(image_width, image_height, width, height, bytes_per_pixel) < 1
            or min(x, y) < 0 or x + width > image_width or y + height > image_height):
        raise ValueError("Region must be inside the image.")
    stride = image_width * bytes_per_pixel
    if len(pixels) != stride * image_height:
        raise ValueError("Buffer length does not match image dimensions.")
    data = memoryview(pixels)
    digest = sha256()
    for row in range(y, y + height):
        start = row * stride + x * bytes_per_pixel
        digest.update(data[start:start + width * bytes_per_pixel])
    return digest.hexdigest()
