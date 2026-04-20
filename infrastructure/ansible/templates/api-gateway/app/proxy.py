from flask import Blueprint, request, jsonify, Response

import os
import requests

INVENTORY_URI = os.getenv("INV_URI")

bp = Blueprint("proxy", __name__)

HOP_BY_HOP_HEADERS = {
    'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
    'te', 'trailers', 'transfer-encoding', 'upgrade'
}

@bp.route('/<path:path>', methods=["GET", "POST", "PUT", "DELETE"])
def gateway(path: str):
    service_mapping = {"movies": INVENTORY_URI}

    path_parts = path.split('/')
    service_name = path_parts[1] if len(path_parts) > 1 else None
    target_service = service_mapping.get(service_name)

    if target_service:
        try:
            upstream = requests.request(
                method=request.method,
                url=f"{target_service}/{path}",
                headers=request.headers,
                data=request.get_data(),
                params=request.args
            )
            clean_headers = {
                k: v for k, v in upstream.headers.items()
                if k.lower() not in HOP_BY_HOP_HEADERS
            }
            return Response(upstream.content, status=upstream.status_code, headers=clean_headers)

        except Exception as e:
            return jsonify(error=f"{e}"), 500
    else:
        return jsonify({'error': 'Service not found'}), 404
