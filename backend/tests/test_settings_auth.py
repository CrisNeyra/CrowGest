from pydantic import ValidationError

from app.core.settings import Settings


def test_auth_disabled_rejected_in_production() -> None:
    try:
        Settings(environment="production", auth_disabled=True)
    except ValidationError:
        return
    raise AssertionError("AUTH_DISABLED deberia fallar en production")


def test_auth_disabled_allowed_in_test() -> None:
    settings = Settings(environment="test", auth_disabled=True)
    assert settings.auth_disabled is True
