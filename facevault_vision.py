"""RGB decoding and nearest-neighbor matching inspired by the original app_full."""
from collections.abc import Iterable

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

DIMENSIONS = 128
TOLERANCE = 0.6
MAX_IMAGE_PIXELS = 4_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class VisionError(ValueError):
    pass


def extract_faces(stream):
    """Return one descriptor and a box per detected face. Read no persistent media."""
    try:
        with Image.open(stream) as source:
            if source.format not in ALLOWED_FORMATS:
                raise VisionError("Choose a JPEG, PNG, or WebP image.")
            if source.width * source.height > MAX_IMAGE_PIXELS:
                raise VisionError("Image exceeds four million pixels.")
            pixels = np.asarray(ImageOps.exif_transpose(source).convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise VisionError("Could not decode the image.") from error

    # Importing loads pretrained native models. A route only pays that cost on demand.
    import face_recognition

    boxes = face_recognition.face_locations(pixels, model="hog")
    encodings = face_recognition.face_encodings(pixels, boxes)
    return list(zip(encodings, boxes))


def validated_encoding(probe):
    try:
        vector = np.asarray(probe, dtype=float)
    except (TypeError, ValueError) as error:
        raise VisionError("Invalid face descriptor.") from error
    if vector.shape != (DIMENSIONS,) or not np.isfinite(vector).all():
        raise VisionError("Invalid face descriptor.")
    return vector


def closest_face(
    probe, gallery: Iterable[tuple[int, list[float]]], tolerance: float = TOLERANCE
) -> tuple[int, float] | None:
    """Compare a query vector to all valid references in a single NumPy pass."""
    vector = validated_encoding(probe)
    references = []
    employee_numbers = []
    for employee_number, reference in gallery:
        try:
            candidate = validated_encoding(reference)
        except VisionError:
            continue
        references.append(candidate)
        employee_numbers.append(employee_number)
    if not references:
        return None
    distances = np.linalg.norm(np.asarray(references) - vector, axis=1)
    best = int(np.argmin(distances))
    distance = float(distances[best])
    return (employee_numbers[best], distance) if distance <= tolerance else None
