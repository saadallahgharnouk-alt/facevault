import io

import pytest

from facevault_vision import VisionError, closest_face, extract_faces
from conftest import png, vector


def test_nearest_inclusive_and_unknown():
    gallery = [(105, vector(1.3)), (104, vector(0.6))]
    assert closest_face(vector(), gallery) == (104, 0.6)
    assert closest_face(vector(), gallery, 0.59) is None
    assert closest_face(vector(4), gallery) is None
    assert closest_face(vector(), []) is None


def test_malformed_gallery_and_probe():
    assert closest_face(vector(), [(188, ["bad"]), (150, [0])]) is None
    with pytest.raises(VisionError):
        closest_face([0], [])


def test_bad_image_and_decoded_pixel_limit():
    with pytest.raises(VisionError, match="decode"):
        extract_faces(io.BytesIO(b"no pixels"))
    with pytest.raises(VisionError, match="four million"):
        extract_faces(png(2001, 2000))


def test_native_blank_image():
    pytest.importorskip("face_recognition")
    assert extract_faces(png()) == []
