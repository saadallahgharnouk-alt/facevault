"""Compatibility launcher for the canonical FaceVault development application."""
from app_full import app

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
