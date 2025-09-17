# teamtasks/app/routes.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_user, login_required, logout_user, current_user
from .models import User, TaskList, Task, ListShare
from . import db
from .services import (
    create_user, get_user_by_username, create_list, get_user_lists,
    create_task, toggle_task_done, delete_task, share_list, delete_list
)

auth_bp = Blueprint("auth", __name__, template_folder="templates")
main_bp = Blueprint("main", __name__, template_folder="templates")
api_bp = Blueprint("api", __name__)

# AUTH routes
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if create_user(username, password):
            flash("Account created. Please log in.")
            return redirect(url_for("auth.login"))
        flash("Username already exists.")
    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = get_user_by_username(username)
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("main.index"))
        flash("Invalid credentials.")
    return render_template("login.html")

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))

# MAIN views
@main_bp.route("/")
@login_required
def index():
    lists = get_user_lists(current_user)
    return render_template("index.html", lists=lists)

@main_bp.route("/lists/new", methods=["GET", "POST"])
@login_required
def lists_new():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form.get("description", "")
        create_list(current_user, title, description)
        return redirect(url_for("main.index"))
    return render_template("new_list.html")

@main_bp.route("/lists/<int:list_id>")
@login_required
def view_list(list_id):
    l = TaskList.query.get_or_404(list_id)
    # check ownership or share
    if l.owner_id != current_user.id and not any(s.user_id == current_user.id for s in l.shares):
        abort(403)
    return render_template("list.html", list_obj=l)

@main_bp.route("/lists/<int:list_id>/share", methods=["POST"])
@login_required
def share_list_view(list_id):
    l = TaskList.query.get_or_404(list_id)
    if l.owner_id != current_user.id:
        abort(403)
    username = request.form["username"]
    can_edit = bool(request.form.get("can_edit"))
    user = User.query.filter_by(username=username).first()
    if not user:
        flash("User not found.")
        return redirect(url_for("main.view_list", list_id=list_id))
    share_list(list_id, user.id, can_edit)
    flash("List shared.")
    return redirect(url_for("main.view_list", list_id=list_id))

# API endpoints (JSON)
@api_bp.route("/lists", methods=["GET"])
@login_required
def api_get_lists():
    lists = get_user_lists(current_user)
    def serialize_list(l):
        return {"id": l.id, "title": l.title, "description": l.description, "owner": l.owner.username}
    return jsonify({
        "owned": [serialize_list(l) for l in lists["owned"]],
        "shared": [serialize_list(l) for l in lists["shared"]],
    })

@api_bp.route("/lists/<int:list_id>/tasks", methods=["POST"])
@login_required
def api_create_task(list_id):
    l = TaskList.query.get_or_404(list_id)
    # permission check: owner or shared with edit
    can_edit = (l.owner_id == current_user.id) or any(s.user_id == current_user.id and s.can_edit for s in l.shares)
    if not can_edit:
        abort(403)
    data = request.get_json() or {}
    title = data.get("title")
    description = data.get("description", "")
    if not title:
        return jsonify({"error": "title required"}), 400
    t = create_task(l, title, description)
    return jsonify({"id": t.id, "title": t.title, "description": t.description, "done": t.done}), 201

@api_bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def api_toggle_task(task_id):
    t = Task.query.get_or_404(task_id)
    # permission: check list ownership or share edit for the list
    l = t.task_list
    allowed = (l.owner_id == current_user.id) or any(s.user_id == current_user.id and s.can_edit for s in l.shares)
    if not allowed:
        abort(403)
    data = request.get_json() or {}
    done = bool(data.get("done", True))
    t2 = toggle_task_done(task_id, done)
    return jsonify({"id": t2.id, "done": t2.done})

@api_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def api_delete_task(task_id):
    t = Task.query.get_or_404(task_id)
    l = t.task_list
    allowed = (l.owner_id == current_user.id) or any(s.user_id == current_user.id and s.can_edit for s in l.shares)
    if not allowed:
        abort(403)
    success = delete_task(task_id)
    return jsonify({"deleted": success})
