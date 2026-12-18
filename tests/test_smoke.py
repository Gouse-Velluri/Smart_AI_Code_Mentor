from app import create_app
def test_health_route_exists():
    app = create_app()
    assert app.test_client().get("/").status_code in (200, 302)
