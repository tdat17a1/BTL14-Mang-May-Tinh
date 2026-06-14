#!/usr/bin/env python3
"""
BTL14 - Flask Web Server với Access Logging
Người phụ trách: CƯỜNG
Mô tả: Web API server ghi log truy cập vào access.log
"""

import os
import time
import random
import logging
from datetime import datetime
from flask import Flask, request, jsonify, abort

# ============================================================
# CẤU HÌNH
# ============================================================
APP_HOST = "0.0.0.0"
APP_PORT = 5000
LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
LOG_FILE = os.path.join(LOG_DIR, "access.log")

app = Flask(__name__)

# ============================================================
# CUSTOM ACCESS LOGGER
# Ghi log theo format Apache Combined Log Format
# Format: IP - - [timestamp] "METHOD URL PROTOCOL" STATUS SIZE "Referer" "User-Agent" response_time_ms
# ============================================================
def log_access(response):
    """Ghi một dòng log vào access.log sau mỗi request."""
    # Tính response time (ms)
    if hasattr(request, '_start_time'):
        response_time = round((time.time() - request._start_time) * 1000, 2)
    else:
        response_time = 0.0

    timestamp = datetime.now().strftime("%d/%b/%Y:%H:%M:%S %z")
    if not timestamp.endswith("+") and "+" not in timestamp:
        timestamp += " +0700"

    log_line = (
        f'{request.remote_addr} - - [{timestamp}] '
        f'"{request.method} {request.path} HTTP/1.1" '
        f'{response.status_code} {response.content_length or 0} '
        f'"{request.referrer or "-"}" '
        f'"{request.user_agent.string}" '
        f'{response_time}\n'
    )

    os.makedirs(LOG_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line)

    return response


@app.before_request
def before_request_func():
    """Ghi lại thời điểm bắt đầu xử lý request."""
    request._start_time = time.time()


@app.after_request
def after_request_func(response):
    """Ghi log sau khi xử lý xong request."""
    return log_access(response)


# ============================================================
# CÁC ENDPOINT (API)
# ============================================================

@app.route("/")
def index():
    """Trang chủ."""
    return jsonify({
        "message": "Chào mừng đến BTL14 - Web Server",
        "endpoints": ["/", "/about", "/api/data", "/api/users", "/api/users/<id>", "/search?q=keyword"],
        "status": "running"
    })


@app.route("/about")
def about():
    """Trang giới thiệu."""
    return jsonify({
        "project": "BTL14 - Phân tích nhật ký truy cập Web",
        "course": "Mạng máy tính và Truyền số liệu",
        "team": ["Đạt", "Cường", "Vũ"]
    })


@app.route("/api/data")
def api_data():
    """API trả về dữ liệu mẫu. Thỉnh thoảng giả lập lỗi 500."""
    # Giả lập lỗi server ngẫu nhiên (~10% request)
    if random.random() < 0.10:
        abort(500)

    # Giả lập delay ngẫu nhiên (50ms - 500ms) để tạo dữ liệu response time đa dạng
    delay = random.uniform(0.05, 0.5)
    time.sleep(delay)

    data = {
        "items": [
            {"id": i, "name": f"Item_{i}", "value": round(random.uniform(10, 100), 2)}
            for i in range(1, random.randint(3, 10))
        ],
        "generated_at": datetime.now().isoformat()
    }
    return jsonify(data)


@app.route("/api/users")
def api_users():
    """API danh sách user."""
    users = [
        {"id": 1, "name": "Nguyen Van A", "role": "admin"},
        {"id": 2, "name": "Tran Thi B", "role": "user"},
        {"id": 3, "name": "Le Van C", "role": "user"},
        {"id": 4, "name": "Pham Thi D", "role": "moderator"},
    ]
    return jsonify({"users": users, "total": len(users)})


@app.route("/api/users/<int:user_id>")
def api_user_detail(user_id):
    """API chi tiết user. Trả 404 nếu id > 4."""
    if user_id > 4 or user_id < 1:
        abort(404)

    names = {1: "Nguyen Van A", 2: "Tran Thi B", 3: "Le Van C", 4: "Pham Thi D"}
    return jsonify({"id": user_id, "name": names[user_id], "active": True})


@app.route("/search")
def search():
    """API tìm kiếm. Yêu cầu query parameter ?q=..."""
    query = request.args.get("q", "")
    if not query:
        return jsonify({"error": "Missing query parameter 'q'"}), 400

    # Giả lập kết quả tìm kiếm
    results = [
        {"title": f"Kết quả {i} cho '{query}'", "score": round(random.uniform(0.5, 1.0), 3)}
        for i in range(1, random.randint(2, 6))
    ]
    return jsonify({"query": query, "results": results, "count": len(results)})


# ============================================================
# CUSTOM ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not Found", "code": 404}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal Server Error", "code": 500}), 500


@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "Bad Request", "code": 400}), 400


# ============================================================
# CHẠY SERVER
# ============================================================
if __name__ == "__main__":
    os.makedirs(LOG_DIR, exist_ok=True)
    print(f"[*] Flask Server đang chạy tại http://{APP_HOST}:{APP_PORT}")
    print(f"[*] Access log ghi vào: {os.path.abspath(LOG_FILE)}")
    print(f"[*] Nhấn Ctrl+C để dừng server.")
    app.run(host=APP_HOST, port=APP_PORT, debug=False)
