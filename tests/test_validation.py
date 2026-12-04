"""Unit U1 (C9 validation): every partition and boundary in the test plan."""
import pytest

from app import validation as v


@pytest.mark.parametrize("category, location, description, valid", [
    pytest.param("IT and Wi-Fi", "A", "x", True, id="TC-V01-minimum"),
    pytest.param("Furniture", "L" * 120, "x" * 1000, True, id="TC-V02-maximum"),
    pytest.param("Furniture", "L" * 121, "x", False, id="TC-V03-location-121"),
    pytest.param("Furniture", "Room", "x" * 1001, False, id="TC-V04-description-1001"),
    pytest.param("Furniture", "   ", "x", False, id="TC-V05-blank-location"),
    pytest.param("Furniture", "Room", "", False, id="TC-V06-blank-description"),
    pytest.param("Parking", "Room", "x", False, id="TC-V07-unknown-category"),
    pytest.param("Furniture", None, None, False, id="TC-V08-missing-values"),
])
def test_validate_complaint(category, location, description, valid):
    assert (v.validate_complaint(category, location, description) == []) is valid


@pytest.mark.parametrize("status, comment, valid", [
    pytest.param("Pending", "", True, id="TC-V09-known-status"),
    pytest.param("Resolved", "c" * 500, True, id="TC-V10-comment-500"),
    pytest.param("Resolved", "c" * 501, False, id="TC-V11-comment-501"),
    pytest.param("Closed", "", False, id="TC-V12-unknown-status"),
])
def test_validate_status(status, comment, valid):
    assert (v.validate_status(status, comment) == []) is valid


@pytest.mark.parametrize("priority, valid", [
    pytest.param("Low", True, id="TC-V13-low"),
    pytest.param("High", True, id="TC-V14-high"),
    pytest.param("Urgent", False, id="TC-V15-urgent"),
    pytest.param("", False, id="TC-V16-empty"),
])
def test_validate_priority(priority, valid):
    assert (v.validate_priority(priority) == []) is valid


@pytest.mark.parametrize("name, email, password, confirm, valid", [
    pytest.param("Al", "a@b.co", "abcdef12", "abcdef12", True, id="TC-V17-minimum"),
    pytest.param("A", "a@b.co", "abcdef12", "abcdef12", False, id="TC-V18-short-name"),
    pytest.param("Al", "not-an-email", "abcdef12", "abcdef12", False, id="TC-V19-bad-email"),
    pytest.param("Al", "a@b.co", "abc12", "abc12", False, id="TC-V20-short-password"),
    pytest.param("Al", "a@b.co", "abcdefgh", "abcdefgh", False, id="TC-V21-no-number"),
    pytest.param("Al", "a@b.co", "12345678", "12345678", False, id="TC-V22-no-letter"),
    pytest.param("Al", "a@b.co", "a1" * 36, "a1" * 36, True, id="TC-V23-72-bytes"),
    pytest.param("Al", "a@b.co", "a1" * 36 + "x", "a1" * 36 + "x", False, id="TC-V24-73-bytes"),
    pytest.param("Al", "a@b.co", "abcdef12", "abcdef13", False, id="TC-V25-mismatch"),
])
def test_validate_registration(name, email, password, confirm, valid):
    assert (v.validate_registration(name, email, password, confirm) == []) is valid
