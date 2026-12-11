import pytest
from backend.security import accounts
from backend.security.local_setup import create_first_admin,validate_pin,setup,SetupRequest
from fastapi import HTTPException
from starlette.requests import Request
@pytest.fixture
def isolated(tmp_path,monkeypatch):
    monkeypatch.setattr(accounts,"DB_PATH",tmp_path/"security.db");accounts.initialize()
@pytest.mark.parametrize("pin",["12345","123456789","abcdef","123 456"])
def test_invalid_pin(pin):
    with pytest.raises(ValueError):validate_pin(pin)
def test_signup_and_no_second_admin(isolated):
    user=create_first_admin("testadmin","58301947")
    assert accounts.verify_credentials("testadmin","58301947")["id"]==user["id"]
    assert user["role"]=="administrator"
    with pytest.raises(ValueError):create_first_admin("otheradmin","837405")
    with pytest.raises(ValueError):accounts.create_user("researcher","58301947","researcher")
def test_disabled_setup(isolated,monkeypatch):
    monkeypatch.delenv("CDSS_LOCAL_SETUP",raising=False)
    request=Request({"type":"http","client":("127.0.0.1",1234),"headers":[]})
    data=SetupRequest(username="testadmin",pin="58301947",confirmation="58301947",setup_code="test")
    with pytest.raises(HTTPException) as error:setup(data,request)
    assert error.value.status_code==403
    assert accounts.list_users()==[]
