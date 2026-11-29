from streamlit.testing.v1 import AppTest

from services.api_client import (
    CDSSClient,
    APIError
)


def mock_request(self, method, endpoint, **kwargs):

    if endpoint == "/auth/login":

        payload = kwargs.get("json", {})

        if payload.get("username") != "synthetic-user":

            raise APIError(
                "HTTP 401: Invalid credentials"
            )

        return {
            "access_token": "synthetic-streamlit-token"
        }

    if endpoint == "/auth/me":

        if self.access_token != (
            "synthetic-streamlit-token"
        ):

            raise APIError(
                "HTTP 401: Expired session"
            )

        return {
            "id": 1,
            "username": "synthetic-user",
            "role": "researcher",
            "active": True
        }

    if endpoint == "/auth/logout":

        return {
            "status": "logged_out"
        }

    raise AssertionError(
        f"Unexpected test API endpoint: {endpoint}"
    )


def make_app():

    return AppTest.from_string(
        """
import streamlit as st
from components.security import require_authentication

client, user = require_authentication()

st.success(
    "AUTHENTICATED: " + user["username"]
)
"""
    )


def test_login_page_visible(monkeypatch):

    monkeypatch.setattr(
        CDSSClient,
        "request",
        mock_request
    )

    app = make_app().run()

    assert not app.exception

    assert any(
        field.label == "Username"
        for field in app.text_input
    )

    assert any(
        field.label == "Password"
        for field in app.text_input
    )


def test_streamlit_valid_login(monkeypatch):

    monkeypatch.setattr(
        CDSSClient,
        "request",
        mock_request
    )

    app = make_app().run()

    app.text_input[0].set_value(
        "synthetic-user"
    )

    app.text_input[1].set_value(
        "Synthetic-Test-Password"
    )

    app.button[0].click().run()

    assert not app.exception

    assert any(
        "AUTHENTICATED" in item.value
        for item in app.success
    )


def test_streamlit_invalid_login(monkeypatch):

    monkeypatch.setattr(
        CDSSClient,
        "request",
        mock_request
    )

    app = make_app().run()

    app.text_input[0].set_value(
        "invalid-user"
    )

    app.text_input[1].set_value(
        "invalid-password"
    )

    app.button[0].click().run()

    assert not app.exception

    assert any(
        "Invalid credentials" in item.value
        for item in app.error
    )


def test_streamlit_expired_session(monkeypatch):

    monkeypatch.setattr(
        CDSSClient,
        "request",
        mock_request
    )

    app = make_app()

    app.session_state[
        "cdss_security_token"
    ] = "expired-synthetic-token"

    app.run()

    assert not app.exception

    assert any(
        field.label == "Username"
        for field in app.text_input
    )


def test_streamlit_logout(monkeypatch):

    monkeypatch.setattr(
        CDSSClient,
        "request",
        mock_request
    )

    app = make_app()

    app.session_state[
        "cdss_security_token"
    ] = "synthetic-streamlit-token"

    app.run()

    logout = next(
        button
        for button in app.button
        if button.label == "Sign out"
    )

    logout.click().run()

    assert not app.exception

    assert any(
        field.label == "Username"
        for field in app.text_input
    )
