"""C4 Routes: receive requests, call the services and render pages.

This module never talks to the database directly.
"""
from flask import (Blueprint, Response, abort, flash, jsonify, redirect, render_template, request,
                   session, url_for)

from app import auth, complaints, dashboard as reports, notices, profile, support, validation, workflow
from app.errors import NotAllowed, NotFound, RuleError

bp = Blueprint("main", __name__)

HOME_BY_ROLE = {
    "student": "main.my_complaints",
    "admin": "main.admin_complaints",
    "technician": "main.assigned_complaints",
}
STAFF = ("admin", "technician")


@bp.app_errorhandler(NotAllowed)
def not_allowed(_error):
    """Turn a service permission error into HTTP 403."""
    return render_template("error.html", code=403, message="You do not have access to this record."), 403


@bp.app_errorhandler(NotFound)
def not_found(_error):
    """Turn a missing record into HTTP 404."""
    return render_template("error.html", code=404, message="That record does not exist."), 404


def flash_all(error):
    """Show every message of a RuleError."""
    for message in error.messages:
        flash(message, "danger")


def go_home(user):
    """Redirect a user to the first page of their role."""
    return redirect(url_for(HOME_BY_ROLE[user["role"]]))


@bp.get("/")
def index():
    """Public landing page."""
    return render_template("home.html")


@bp.get("/favicon.ico")
def favicon():
    """Send the site icon to browsers that ask for it at the usual address."""
    return redirect(url_for("static", filename="img/favicon-32.png"), code=301)


@bp.get("/health")
def health():
    """Report whether the application can reach the database."""
    connected = reports.is_healthy()
    return jsonify(application="Civora", database=connected), 200 if connected else 503


@bp.route("/register", methods=["GET", "POST"])
def register():
    """Create a student account."""
    status = 200
    if request.method == "POST":
        form = request.form
        try:
            auth.register_user(form.get("full_name", ""), form.get("email", ""),
                               form.get("password", ""), form.get("confirm", ""))
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash("Account created. You can now log in.", "success")
            return redirect(url_for("main.login"))
    return render_template("register.html", form=request.form), status


@bp.route("/login", methods=["GET", "POST"])
def login():
    """Sign a user in and send them to the page for their role."""
    status = 200
    if request.method == "POST":
        try:
            user = auth.authenticate_user(request.form.get("email", ""),
                                          request.form.get("password", ""))
        except RuleError as error:
            flash_all(error)
            status = 401
        else:
            auth.start_session(user)
            return go_home(user)
    elif auth.current_user():
        return go_home(auth.current_user())
    return render_template("login.html", form=request.form), status


@bp.post("/logout")
def logout():
    """End the session."""
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.login"))


@bp.route("/complaints/new", methods=["GET", "POST"])
@auth.require_role("student")
def submit_complaint():
    """UC1: report a facility problem."""
    status = 200
    if request.method == "POST":
        form = request.form
        try:
            number = complaints.create_complaint(
                auth.current_user(), form.get("category", ""), form.get("location", ""),
                form.get("description", ""), form.get("other_detail", ""))
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash(f"Complaint CIV-{number:06d} was submitted.", "success")
            return redirect(url_for("main.complaint_detail", complaint_id=number))
    return render_template("submit.html", categories=validation.CATEGORIES, form=request.form), status


@bp.get("/complaints")
@auth.require_role("student")
def my_complaints():
    """UC2: list the student's own complaints."""
    return render_template("my_complaints.html",
                           complaints=complaints.list_student_complaints(auth.current_user()))


@bp.get("/complaints/<int:complaint_id>")
@auth.require_role("student", "admin", "technician")
def complaint_detail(complaint_id):
    """UC2: show one complaint and its timeline."""
    user = auth.current_user()
    complaint, history = complaints.get_complaint(user, complaint_id)
    return render_template("complaint.html", complaint=complaint, history=history)


@bp.get("/admin/complaints")
@auth.require_role("admin")
def admin_complaints():
    """UC3: search and filter every complaint."""
    filters = {name: request.args.get(name, "") for name in ("keyword", "category", "status", "priority")}
    status, results = 200, []
    try:
        results = complaints.search_complaints(auth.current_user(), **filters)
    except RuleError as error:
        flash_all(error)
        status = 400
    return render_template("admin_list.html", complaints=results, filters=filters,
                           categories=validation.CATEGORIES, statuses=validation.STATUSES,
                           priorities=validation.PRIORITIES), status


@bp.route("/admin/complaints/<int:complaint_id>/assign", methods=["GET", "POST"])
@auth.require_role("admin")
def assign_complaint(complaint_id):
    """UC4: set the priority and assign a technician."""
    user = auth.current_user()
    status = 200
    if request.method == "POST":
        try:
            workflow.prioritise_and_assign(user, complaint_id, request.form.get("priority", ""),
                                           request.form.get("technician_id", ""))
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash("Priority and technician saved.", "success")
            return redirect(url_for("main.complaint_detail", complaint_id=complaint_id))
    complaint, _history = complaints.get_complaint(user, complaint_id)
    return render_template("assign.html", complaint=complaint, priorities=validation.PRIORITIES,
                           technicians=workflow.list_technicians(user)), status


@bp.get("/technician/complaints")
@auth.require_role("technician")
def assigned_complaints():
    """List the jobs assigned to the signed-in technician."""
    return render_template("assigned.html",
                           complaints=complaints.list_assigned_complaints(auth.current_user()))


@bp.route("/complaints/<int:complaint_id>/status", methods=["GET", "POST"])
@auth.require_role(*STAFF)
def change_status(complaint_id):
    """UC5: update the status and add an optional comment."""
    user = auth.current_user()
    complaint, history = complaints.get_complaint(user, complaint_id)
    status = 200
    if request.method == "POST":
        try:
            workflow.update_status(user, complaint_id, request.form.get("status", ""),
                                   request.form.get("comment", ""))
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash("Status updated.", "success")
            return redirect(url_for("main.complaint_detail", complaint_id=complaint_id))
    return render_template("update_status.html", complaint=complaint, history=history,
                           options=workflow.next_statuses(complaint["status"])), status


@bp.get("/admin/dashboard")
@auth.require_role("admin")
def dashboard():
    """UC6: counts of complaints by status and priority."""
    return render_template("dashboard.html", status_counts=reports.get_status_counts(),
                           priority_counts=reports.get_priority_counts())


@bp.get("/cookies")
def cookies():
    """Explain which cookies and browser storage Civora uses."""
    return render_template("cookies.html")


@bp.get("/terms")
def terms():
    """Show the terms and conditions of use."""
    return render_template("terms.html")


@bp.get("/privacy")
def privacy():
    """Explain what data Civora stores and who can see it."""
    return render_template("privacy.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Let anyone send a message to the facilities administrators."""
    user = auth.current_user()
    status = 200
    if request.method == "POST":
        form = request.form
        try:
            support.send_message(user, form.get("name", ""), form.get("email", ""),
                                 form.get("topic", ""), form.get("message", ""))
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash("Thank you. Your message was sent to the administrators.", "success")
            return redirect(url_for("main.contact"))
    form = request.form
    if request.method == "GET" and request.args.get("complaint", "").isdigit():
        form = {"topic": "A complaint I submitted",
                "message": f"About complaint CIV-" + f"{int(request.args['complaint']):06d}: "}
    return render_template("contact.html", topics=support.topics(), form=form,
                           user=user), status


@bp.get("/admin/messages")
@auth.require_role("admin")
def admin_messages():
    """List the messages sent through the contact page."""
    selected = request.args.get("status", "")
    status, results = 200, []
    try:
        results = support.list_messages(auth.current_user(), selected)
    except RuleError as error:
        flash_all(error)
        status = 400
    return render_template("admin_messages.html", messages=results, selected=selected), status


@bp.post("/admin/messages/<int:message_id>/status")
@auth.require_role("admin")
def change_message_status(message_id):
    """Mark one message Open or Closed."""
    try:
        support.set_status(auth.current_user(), message_id, request.form.get("status", ""))
    except RuleError as error:
        flash_all(error)
    else:
        flash("Message updated.", "success")
    return redirect(url_for("main.admin_messages", status=request.form.get("view", "")))


@bp.route("/profile", methods=["GET", "POST"])
@auth.require_role("student", "admin", "technician")
def my_profile():
    """Show and edit the signed-in user's profile, photo and completion score."""
    user, status = auth.current_user(), 200
    if request.method == "POST":
        upload = request.files.get("photo")
        try:
            profile.update_profile(user, request.form, upload.read() if upload and upload.filename else None)
        except RuleError as error:
            flash_all(error)
            status = 400
        else:
            flash("Profile saved.", "success")
            return redirect(url_for("main.my_profile"))
    return render_template("profile.html", profile=profile.get_profile(auth.current_user()),
                           degrees=profile.degrees(), form=request.form, user=auth.current_user()), status


@bp.post("/profile/delete")
@auth.require_role("student")
def delete_account():
    """Delete the signed-in student's account and everything they submitted."""
    try:
        auth.delete_account(auth.current_user(), request.form.get("password", ""),
                            request.form.get("confirm") == "yes")
    except RuleError as error:
        flash_all(error)
        return redirect(url_for("main.my_profile"))
    session.clear()
    flash("Your account and its data have been deleted.", "success")
    return redirect(url_for("main.index"))


@bp.get("/profile/photo")
@auth.require_role("student", "admin", "technician")
def profile_photo():
    """Send the signed-in user's own photo."""
    stored = profile.get_photo(auth.current_user())
    if stored is None:
        abort(404)
    content, kind = stored
    return Response(content, mimetype=f"image/{kind}")


@bp.route("/notifications", methods=["GET", "POST"])
@auth.require_role("student", "admin", "technician")
def my_notifications():
    """List notifications; opening the list or pressing the button marks them read."""
    user = auth.current_user()
    items = notices.list_for(user)
    if request.method == "POST":
        notices.mark_all_read(user)
        return redirect(url_for("main.my_notifications"))
    return render_template("notifications.html", items=items)
