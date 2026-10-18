from flask import Blueprint, render_template, abort
from database.models import EngineeringBranch, CSESpecialization

public_bp = Blueprint("public", __name__)

@public_bp.route("/")
def index():
    branches = EngineeringBranch.query.filter_by(is_active=True).all()
    specs = CSESpecialization.query.filter_by(is_active=True).all()
    return render_template("index.html", branches=branches, specializations=specs)

@public_bp.route("/branches")
def branches_directory():
    branches = EngineeringBranch.query.filter_by(is_active=True).all()
    return render_template("directory/branches.html", branches=branches)

@public_bp.route("/branches/<string:branch_code>")
def branch_detail(branch_code):
    branch = EngineeringBranch.query.filter_by(code=branch_code.upper(), is_active=True).first()
    if not branch:
        abort(404)
    # If CSE, also fetch related specializations
    related_specs = []
    if branch.code == "CSE":
        related_specs = CSESpecialization.query.filter_by(is_active=True).all()
    return render_template("directory/branch_detail.html", branch=branch, related_specs=related_specs)

@public_bp.route("/specializations")
def specializations_directory():
    specs = CSESpecialization.query.filter_by(is_active=True).all()
    return render_template("directory/specializations.html", specializations=specs)

@public_bp.route("/about")
def about():
    return render_template("about.html")

@public_bp.route("/privacy-policy")
def privacy_policy():
    return render_template("privacy_policy.html")
