from pydantic import ValidationError

from app.core.settings import Settings


def test_auth_disabled_rejected_in_production() -> None:
    try:
        Settings(environment="production", auth_disabled=True)
    except ValidationError:
        return
    raise AssertionError("AUTH_DISABLED deberia fallar en production")


def test_auth_disabled_rejected_in_staging() -> None:
    try:
        Settings(environment="staging", auth_disabled=True)
    except ValidationError:
        return
    raise AssertionError("AUTH_DISABLED deberia fallar en staging")


def test_auth_disabled_rejected_in_development() -> None:
    try:
        Settings(environment="development", auth_disabled=True)
    except ValidationError:
        return
    raise AssertionError("AUTH_DISABLED deberia fallar en development")


def test_auth_disabled_allowed_in_test() -> None:
    settings = Settings(environment="test", auth_disabled=True)
    assert settings.auth_disabled is True


def test_cors_star_rejected() -> None:
    try:
        Settings(environment="test", cors_origins=["*"])
    except ValidationError:
        return
    raise AssertionError("CORS * deberia fallar")


def test_firebase_required_in_production() -> None:
    try:
        Settings(environment="production", auth_disabled=False, afip_mode="homologacion")
    except ValidationError:
        return
    raise AssertionError("production sin Firebase deberia fallar")


def test_afip_simulated_allowed_in_staging() -> None:
    settings = Settings(
        environment="staging",
        auth_disabled=False,
        firebase_credentials_json="{}",
        afip_mode="simulated",
    )
    assert settings.environment == "staging"
    assert settings.afip_mode == "simulated"


def test_afip_simulated_rejected_in_production() -> None:
    try:
        Settings(
            environment="production",
            auth_disabled=False,
            firebase_credentials_json="{}",
            afip_mode="simulated",
        )
    except ValidationError:
        return
    raise AssertionError("AFIP simulated en production deberia fallar")
