from app.core.config import Settings, parse_cors


def test_settings_defaults() -> None:
    settings = Settings(
        SECRET_KEY="test-secret-key-that-is-at-least-32-chars-long",
        PROJECT_NAME="Test AI Security Platform",
        ENVIRONMENT="test",
    )
    assert settings.PROJECT_NAME == "Test AI Security Platform"
    assert settings.ENVIRONMENT == "test"
    assert settings.API_V1_STR == "/api/v1"
    assert "postgresql+asyncpg://" in settings.SQLALCHEMY_DATABASE_URI


def test_cors_parser() -> None:
    # Comma-separated string
    assert parse_cors("http://localhost:3000,http://example.com") == [
        "http://localhost:3000",
        "http://example.com",
    ]
    # Python list
    assert parse_cors(["http://localhost:3000"]) == ["http://localhost:3000"]
    # Invalid / empty
    assert parse_cors(None) == []
