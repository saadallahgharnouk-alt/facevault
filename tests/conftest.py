import io
import re

import numpy as np
import pytest
from PIL import Image

from app_full import create_app
from facevault_data import Account, Employee, db

TEST_PASSWORD = "fictional-test-password"


def vector(first=0):
    data = np.zeros(128)
    data[0] = first
    return data


def fake_faces(stream):
    pattern = stream.read().decode()
    faces = {"known": [0], "other": [1.5], "unknown": [4], "none": [], "multiple": [0, 1.5]}
    return [(vector(first), (1, 12, 13, 2)) for first in faces[pattern]]


@pytest.fixture
def app():
    sut = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-session-only",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "EXTRACT_FACES": fake_faces,
        "POLICY_EMBEDDINGS": "offline",
        "POLICY_GENERATOR": "extractive",
    })
    with sut.app_context():
        db.create_all()
        first = Employee(number=104, name="Test One", encoding=vector().tolist())
        second = Employee(number=105, name="Test Two", encoding=vector(1.5).tolist())
        db.session.add_all([first, second])
        for name, role, employee in [("admin", "admin", None), ("one", "employee", first),
                                     ("two", "employee", second)]:
            account = Account(username=name, role=role, employee=employee)
            account.set_password(TEST_PASSWORD)
            db.session.add(account)
        db.session.commit()
    return sut


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client, path):
    response = client.get(path)
    csrf_field = re.search(rb'name="csrf" value="([^"]+)"', response.data)
    assert csrf_field, response.status_code
    return csrf_field[1].decode()


def sign_in(client, username):
    token = csrf(client, "/login")
    return client.post("/login", data={
        "username": username, "password": TEST_PASSWORD, "csrf": token,
    })


def image_form(client, path, pattern, **fields):
    return client.post(path, data={
        "csrf": csrf(client, "/capture"), "photo": (io.BytesIO(pattern.encode()), "fixture.png"), **fields,
    })


def png(width=64, height=64):
    image = io.BytesIO()
    Image.new("RGB", (width, height)).save(image, "PNG")
    image.seek(0)
    return image
