"""HTTP routes (REST API)."""
from flask import Blueprint, current_app, jsonify, request, send_from_directory

from .models import SimulationParams

bp = Blueprint("api", __name__)


def _service():
    return current_app.config["JOB_SERVICE"]


@bp.get("/")
def index():
    return send_from_directory(current_app.static_folder, "index.html")


@bp.get("/health")
def health():
    return jsonify(status="ok")


@bp.post("/api/jobs")
def create_job():
    try:
        params = SimulationParams.from_dict(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    job = _service().submit(params)
    return jsonify(job.to_dict()), 202


@bp.get("/api/jobs")
def list_jobs():
    limit = request.args.get("limit", default=50, type=int)
    jobs = _service().list(max(1, min(limit, 200)))
    # The list view leaves out the (large) timeline.
    slim = []
    for job in jobs:
        data = job.to_dict()
        if data.get("result"):
            data["result"] = {"summary": data["result"]["summary"]}
        slim.append(data)
    return jsonify(jobs=slim)


@bp.get("/api/jobs/<job_id>")
def get_job(job_id: str):
    job = _service().get(job_id)
    if job is None:
        return jsonify(error="job not found"), 404
    return jsonify(job.to_dict())
