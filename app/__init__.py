"""CloudSim Lite application factory."""
import logging
from typing import Optional

from flask import Flask, jsonify

from .config import Config
from .repository import DynamoDBJobRepository, InMemoryJobRepository, JobRepository
from .routes import bp
from .service import JobService


def build_repository(config: Config) -> JobRepository:
    if config.repository == "dynamodb":
        return DynamoDBJobRepository(
            table_name=config.dynamodb_table,
            region=config.aws_region,
            endpoint_url=config.dynamodb_endpoint,
        )
    if config.repository == "memory":
        return InMemoryJobRepository()
    raise ValueError(f"unknown REPOSITORY '{config.repository}' (use 'memory' or 'dynamodb')")


def create_app(config: Optional[Config] = None) -> Flask:
    config = config or Config.from_env()
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = Flask(__name__, static_folder="static")
    app.config["JOB_SERVICE"] = JobService(
        build_repository(config), config.max_workers, config.sync_execution
    )
    app.register_blueprint(bp)

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not found"), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify(error="internal server error"), 500

    return app
