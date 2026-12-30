from shared import auth
from tests.fakes import principal


def test_email_from_entra_principal():
    assert auth.caller_email({"x-ms-client-principal": principal("PB@Scope.test")}) == "pb@scope.test"


def test_allow_and_approver_lists():
    assert auth.is_allowed("staff@scope.test") and not auth.is_approver("staff@scope.test")
    assert auth.is_approver("pb@scope.test")
    assert not auth.is_allowed("") and not auth.is_allowed("someone@else.test")
