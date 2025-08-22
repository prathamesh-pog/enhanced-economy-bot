"""Secured Flask web server with authentication and rate limiting."""

import json
import time
import os
from datetime import datetime, timezone
from functools import wraps
from flask import Flask, jsonify, request
from threading import Thread
from src.core.config import settings

app = Flask(__name__)
bot_instance = None
start_time = time.time()

# Simple rate limiting storage
request_counts = {}
RATE_LIMIT_REQUESTS = settings.security.rate_limit_requests
RATE_LIMIT_WINDOW = settings.security.rate_limit_window


def require_auth(f):
    """Authentication decorator for sensitive endpoints."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or auth_header != f"Bearer {settings.security.api_secret}":
            return jsonify({
                "error": "Unauthorized",
                "message": "Valid API key required"
            }), 401
        return f(*args, **kwargs)

    return decorated_function


def rate_limit(f):
    """Simple rate limiting decorator."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.remote_addr
        now = time.time()

        if client_ip in request_counts:
            request_counts[client_ip] = [
                req_time for req_time in request_counts[client_ip]
                if now - req_time < RATE_LIMIT_WINDOW
            ]
        else:
            request_counts[client_ip] = []

        if len(request_counts[client_ip]) >= RATE_LIMIT_REQUESTS:
            return jsonify({
                "error":
                "Rate limit exceeded",
                "message":
                f"Maximum {RATE_LIMIT_REQUESTS} requests per minute"
            }), 429

        request_counts[client_ip].append(now)
        return f(*args, **kwargs)

    return decorated_function


def create_flask_app(bot):
    """Initialize Flask app with bot reference."""
    global bot_instance
    bot_instance = bot
    return app


@app.route('/')
@rate_limit
def index():
    """Public root endpoint."""
    return jsonify({
        "message": "Spirit Bot Enterprise Edition API",
        "version": "1.0.0",
        "status": "running",
        "public_endpoints": ["/", "/ping"],
        "authenticated_endpoints": ["/health", "/status"],
        "authentication": "Bearer token required for sensitive endpoints",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.route('/ping')
@rate_limit
def ping():
    """Simple ping endpoint - public access."""
    return jsonify({
        "message": "pong",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.route('/health')
@require_auth
@rate_limit
def health_check():
    """Health check endpoint - requires authentication."""
    try:
        uptime_seconds = time.time() - start_time

        bot_ready = bot_instance.is_ready() if bot_instance else False
        guild_count = len(bot_instance.guilds) if bot_instance else 0

        user_count = 0
        if bot_instance:
            for guild in bot_instance.guilds:
                member_count = getattr(guild, 'member_count', 0)
                user_count += member_count if member_count is not None else 0

        health_data = {
            "status":
            "healthy",
            "uptime_seconds":
            int(uptime_seconds),
            "uptime_hours":
            round(uptime_seconds / 3600, 2),
            "timestamp":
            datetime.now(timezone.utc).isoformat(),
            "bot_ready":
            bot_ready,
            "guilds":
            guild_count,
            "users":
            user_count,
            "latency_ms":
            round(bot_instance.latency * 1000, 2) if bot_instance else None
        }

        return jsonify(health_data), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e)[:200],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route('/status')
@require_auth
@rate_limit
def status_check():
    """Detailed status endpoint - requires authentication."""
    try:
        uptime_seconds = time.time() - start_time

        metrics = {}
        if (bot_instance and hasattr(bot_instance, 'metrics_service')
                and bot_instance.metrics_service):
            try:
                if hasattr(bot_instance.metrics_service,
                           'get_current_metrics'):
                    metrics = bot_instance.metrics_service.get_current_metrics(
                    )
            except Exception as metrics_error:
                metrics = {"error": str(metrics_error)[:100]}

        bot_info = {
            "name": "Unknown",
            "id": None,
            "ready": False,
            "latency_ms": None
        }

        if bot_instance and bot_instance.user:
            bot_info.update({
                "name": bot_instance.user.name,
                "id": bot_instance.user.id,
                "ready": bot_instance.is_ready(),
                "latency_ms": round(bot_instance.latency * 1000, 2)
            })

        guild_count = len(bot_instance.guilds) if bot_instance else 0
        user_count = 0
        if bot_instance:
            for guild in bot_instance.guilds:
                member_count = getattr(guild, 'member_count', 0)
                user_count += member_count if member_count is not None else 0

        status_data = {
            "bot": bot_info,
            "stats": {
                "guilds": guild_count,
                "users": user_count,
                "uptime_seconds": int(uptime_seconds),
                "uptime_hours": round(uptime_seconds / 3600, 2),
                "uptime_days": round(uptime_seconds / 86400, 2)
            },
            "metrics": {
                "commands_total": metrics.get('commands_total', 0),
                "errors_total": metrics.get('errors_total', 0),
                "api_calls_per_minute": metrics.get('api_calls_per_minute', 0),
                "memory_usage_mb": metrics.get('memory_usage_mb', 0)
            },
            "services": {
                "database":
                bool(getattr(bot_instance, 'db', None)),
                "backup_service":
                bool(getattr(bot_instance, 'backup_service', None)),
                "background_tasks":
                bool(getattr(bot_instance, 'background_tasks', None)),
                "health_service":
                bool(getattr(bot_instance, 'health_service', None))
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        return jsonify(status_data), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e)[:200],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Custom 404 error handler."""
    return jsonify({
        "error": "Not Found",
        "message": "The requested URL was not found on the server.",
        "available_endpoints": {
            "public": ["GET /", "GET /ping"],
            "authenticated": ["GET /health", "GET /status"]
        },
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 404


@app.errorhandler(429)
def rate_limit_exceeded(error):
    """Custom rate limit error handler."""
    return jsonify({
        "error": "Rate Limit Exceeded",
        "message":
        f"Maximum {RATE_LIMIT_REQUESTS} requests per minute allowed",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 429


@app.errorhandler(500)
def internal_error(error):
    """Custom 500 error handler."""
    return jsonify({
        "error": "Internal Server Error",
        "message": "The server encountered an internal error.",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 500


def run_flask_app(host=None, port=None):
    """Run Flask app in separate thread with error handling."""
    host = host or settings.security.flask_host
    port = port or settings.security.flask_port

    def run_app():
        try:
            app.run(host=host,
                    port=port,
                    debug=False,
                    use_reloader=False,
                    threaded=True)
        except Exception as e:
            print(f"Flask server error: {e}")

    flask_thread = Thread(target=run_app, daemon=True)
    flask_thread.start()
    return flask_thread


if __name__ == '__main__':
    print("🌐 Testing secured Flask server on http://localhost:8000")
    print("Available endpoints:")
    print(" GET / - API information (public)")
    print(" GET /ping - Simple ping (public)")
    print(" GET /health - Health check (requires auth)")
    print(" GET /status - Detailed status (requires auth)")
    print(f" Use header: Authorization: Bearer {settings.security.api_secret}")
    app.run(host='0.0.0.0', port=8000, debug=True)
