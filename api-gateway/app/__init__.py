import logging
import os

from flask import Flask, request, jsonify
from app.queue_sender import send_message_to_billing_queue
from app.proxy import bp as bp_proxy

log_dir = os.getenv("LOG_DIR", "/var/log/api-gateway")
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(
    filename=f"{log_dir}/access.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def create_app():

    app = Flask(__name__)

    app.register_blueprint(bp_proxy)

    @app.after_request
    def log_request(response):
        logger.info(f"{request.method} {request.path} - {response.status_code}")
        return response

    @app.errorhandler(Exception)
    def unhandled_exception(error):
        response = jsonify({"error": f"{error}"})
        response.status_code = 500
        return response

    @app.errorhandler(404)
    def not_found_error(error):
        response = jsonify({"error": "Not Found"})
        response.status_code = 404
        return response

    @app.route("/api/billing/", methods=["POST"])
    def send_to_billing_queue():
        if not request.is_json:
            return jsonify(error="Body must be JSON"), 400

        body = request.get_json()
        send_message_to_billing_queue(body)
        return jsonify(message=f"{body} sent"), 200

    return app
