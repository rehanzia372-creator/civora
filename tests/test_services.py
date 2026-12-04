"""Units U3 to U5 (C6 complaints, C7 workflow, C8 dashboard)."""
import pytest

from app import complaints, dashboard, data, workflow
from app.errors import NotAllowed, NotFound, RuleError
from conftest import new_complaint


def assign(users, number, tech="tech", priority="High"):
    workflow.prioritise_and_assign(users["admin"], number, priority, str(users[tech]["user_id"]))


def only(number):
    return data.fetch_complaints(complaint_id=number)[0]


# C6 complaint service
def test_tc_c01_create_saves_pending_with_first_history(users):
    number = new_complaint(users["student"], "  Room 1  ", "line1\r\nline2")
    complaint, history = complaints.get_complaint(users["student"], number)
    assert (complaint["status"], complaint["priority"]) == ("Pending", None)
    assert (complaint["location"], complaint["description"]) == ("Room 1", "line1\nline2")
    assert [h["new_status"] for h in history] == ["Pending"]


def test_tc_c02_invalid_or_wrong_role_saves_nothing(users):
    with pytest.raises(RuleError):
        new_complaint(users["student"], location="")
    with pytest.raises(NotAllowed):
        new_complaint(users["admin"])
    assert data.fetch_complaints() == []


def test_tc_c03_students_and_technicians_see_only_their_own(users):
    first = new_complaint(users["student"])
    new_complaint(users["student"])
    assert len(complaints.list_student_complaints(users["student"])) == 2
    assert complaints.list_student_complaints(users["student2"]) == []
    assign(users, first)
    assert [c["complaint_id"] for c in complaints.list_assigned_complaints(users["tech"])] == [first]
    assert complaints.list_assigned_complaints(users["tech2"]) == []


@pytest.mark.parametrize("filters, expected", [
    pytest.param({}, 3, id="TC-C04-no-filter"),
    pytest.param({"category": "IT and Wi-Fi", "status": "Pending"}, 1, id="TC-C05-category-status"),
    pytest.param({"keyword": "library"}, 1, id="TC-C06-keyword-case-insensitive"),
    pytest.param({"keyword": "zzz"}, 0, id="TC-C07-no-match"),
    pytest.param({"keyword": "100%"}, 1, id="TC-C08-percent-is-literal"),
    pytest.param({"keyword": "_"}, 0, id="TC-C09-underscore-is-literal"),
    pytest.param({"keyword": "' OR 1=1 --"}, 0, id="TC-C10-sql-text-is-data"),
    pytest.param({"priority": "High"}, 1, id="TC-C11-priority"),
])
def test_search(users, filters, expected):
    new_complaint(users["student"], "Library", "Wi-Fi is weak", "IT and Wi-Fi")
    new_complaint(users["student"], "Hall", "Chair 100% broken", "Furniture")
    assign(users, new_complaint(users["student"], "Lab", "No light", "Electrical and lighting"))
    assert len(complaints.search_complaints(users["admin"], **filters)) == expected


@pytest.mark.parametrize("filters", [
    pytest.param({"category": "x"}, id="TC-C12-bad-category"),
    pytest.param({"status": "x"}, id="TC-C13-bad-status"),
    pytest.param({"priority": "x"}, id="TC-C14-bad-priority"),
    pytest.param({"keyword": "k" * 101}, id="TC-C15-long-keyword"),
])
def test_search_rejects_bad_filters(users, filters):
    with pytest.raises(RuleError):
        complaints.search_complaints(users["admin"], **filters)


def test_tc_c16_only_admin_searches(users):
    with pytest.raises(NotAllowed):
        complaints.search_complaints(users["student"])


def test_tc_c17_record_access_by_ownership_and_assignment(users):
    number = new_complaint(users["student"])
    assign(users, number)
    for who in ("student", "admin", "tech"):
        assert complaints.get_complaint(users[who], number)[0]["complaint_id"] == number
    for who in ("student2", "tech2"):
        with pytest.raises(NotAllowed):
            complaints.get_complaint(users[who], number)
    with pytest.raises(NotFound):
        complaints.get_complaint(users["admin"], 999)


# C7 workflow
def test_tc_w01_priority_and_technician_saved(users):
    number = new_complaint(users["student"])
    assign(users, number, priority="Medium")
    assert (only(number)["priority"], only(number)["technician_name"]) == ("Medium", "Tech A")
    assert [t["full_name"] for t in workflow.list_technicians(users["admin"])] == ["Tech A", "Tech B"]


@pytest.mark.parametrize("priority, who", [
    pytest.param("Urgent", "tech", id="TC-W02-bad-priority"),
    pytest.param("High", "student", id="TC-W03-not-a-technician"),
    pytest.param("High", None, id="TC-W04-no-technician"),
])
def test_assignment_is_all_or_nothing(users, priority, who):
    number = new_complaint(users["student"])
    technician = users[who]["user_id"] if who else "99999999999"
    with pytest.raises(RuleError):
        workflow.prioritise_and_assign(users["admin"], number, priority, technician)
    assert (only(number)["priority"], only(number)["assigned_to"]) == (None, None)


def test_tc_w05_only_admin_assigns(users):
    number = new_complaint(users["student"])
    with pytest.raises(NotAllowed):
        workflow.prioritise_and_assign(users["tech"], number, "High", users["tech"]["user_id"])
    with data.get_connection() as connection, pytest.raises(NotAllowed):
        workflow.assign_technician(connection, users["tech"], number, users["tech"]["user_id"])
    with pytest.raises(NotAllowed):
        workflow.list_technicians(users["tech"])


def test_tc_w06_unknown_complaint(users):
    with pytest.raises(NotFound):
        assign(users, 999)
    with pytest.raises(NotFound):
        workflow.update_status(users["admin"], 999, "In Progress")


def test_tc_w07_full_lifecycle_records_history(users):
    number = new_complaint(users["student"])
    assign(users, number)
    workflow.update_status(users["tech"], number, "In Progress", "On my way")
    workflow.update_status(users["tech"], number, "In Progress", "Part ordered")
    workflow.update_status(users["admin"], number, "Resolved", "Checked")
    history = data.fetch_history(number)
    assert [h["new_status"] for h in history] == ["Pending", "In Progress", "In Progress", "Resolved"]
    assert history[-1]["role"] == "admin" and history[1]["staff_comment"] == "On my way"
    with pytest.raises(RuleError, match="resolved"):
        assign(users, number)
    with pytest.raises(RuleError):
        workflow.update_status(users["admin"], number, "In Progress")


@pytest.mark.parametrize("status", [
    pytest.param("Pending", id="TC-W08-pending-to-pending"),
    pytest.param("Resolved", id="TC-W09-pending-to-resolved"),
    pytest.param("Closed", id="TC-W10-unknown-status"),
])
def test_illegal_transitions(users, status):
    number = new_complaint(users["student"])
    assign(users, number)
    with pytest.raises(RuleError):
        workflow.update_status(users["tech"], number, status)
    assert only(number)["status"] == "Pending"


def test_tc_w11_status_needs_assigned_technician(users):
    number = new_complaint(users["student"])
    with pytest.raises(RuleError, match="Assign a technician"):
        workflow.update_status(users["admin"], number, "In Progress")


@pytest.mark.parametrize("who", [
    pytest.param("student", id="TC-W12-student"),
    pytest.param("tech2", id="TC-W13-other-technician"),
])
def test_status_refused_for_others(users, who):
    number = new_complaint(users["student"])
    assign(users, number)
    with pytest.raises(NotAllowed):
        workflow.update_status(users[who], number, "In Progress")
    assert only(number)["status"] == "Pending"


def test_tc_w14_failure_between_update_and_history_rolls_back(users, monkeypatch):
    """NFR07: neither change remains."""
    number = new_complaint(users["student"])
    assign(users, number)

    def fail(*_args):
        raise data.DatabaseError("simulated failure")
    monkeypatch.setattr(data, "_insert_history", fail)
    with pytest.raises(data.DatabaseError):
        workflow.update_status(users["tech"], number, "In Progress", "x")
    assert only(number)["status"] == "Pending"
    assert len(data.fetch_history(number)) == 1


def test_tc_w15_failed_submission_leaves_no_complaint(users, monkeypatch):
    def fail(*_args):
        raise data.DatabaseError("simulated failure")
    monkeypatch.setattr(data, "_insert_history", fail)
    with pytest.raises(data.DatabaseError):
        new_complaint(users["student"])
    assert data.fetch_complaints() == []


# C8 dashboard
def test_tc_d01_counts_start_at_zero():
    assert dashboard.get_status_counts() == {"Pending": 0, "In Progress": 0, "Resolved": 0}
    assert dashboard.get_priority_counts() == {"Low": 0, "Medium": 0, "High": 0, "Not set": 0}


def test_tc_d02_counts_match_records(users):
    numbers = [new_complaint(users["student"]) for _ in range(3)]
    assign(users, numbers[0], priority="Low")
    workflow.update_status(users["tech"], numbers[0], "In Progress")
    assert dashboard.get_status_counts() == {"Pending": 2, "In Progress": 1, "Resolved": 0}
    assert dashboard.get_priority_counts() == {"Low": 1, "Medium": 0, "High": 0, "Not set": 2}
