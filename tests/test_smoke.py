from fastapi.testclient import TestClient

def test_import_app():
    from app.main import app

    assert app.title == "Tomato Live API"

    routes = [
        route.path
        for route in app.routes
        if hasattr(route, "path")
    ]

    assert "/health" in routes
