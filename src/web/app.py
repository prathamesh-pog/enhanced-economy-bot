"""Secured Flask web server with authentication and rate limiting."""

import json
import time
import os
import threading
from datetime import datetime, timezone
from functools import wraps
from collections import defaultdict
from flask import Flask, jsonify, request
from threading import Thread
from src.core.config import settings

app = Flask(__name__)
bot_instance = None
start_time = time.time()

# Thread-safe rate limiting storage
request_counts_lock = threading.Lock()
request_counts = defaultdict(list)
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
    """Thread-safe rate limiting decorator."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.remote_addr
        now = time.time()

        with request_counts_lock:  # Thread-safe access
            # Clean old requests
            if client_ip in request_counts:
                request_counts[client_ip] = [
                    req_time for req_time in request_counts[client_ip]
                    if now - req_time < RATE_LIMIT_WINDOW
                ]

            # Check rate limit
            if len(request_counts[client_ip]) >= RATE_LIMIT_REQUESTS:
                return jsonify({
                    "error": "Rate limit exceeded",
                    "message": f"Maximum {RATE_LIMIT_REQUESTS} requests per minute allowed",
                    "retry_after": RATE_LIMIT_WINDOW,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }), 429

            # Add current request
            request_counts[client_ip].append(now)

        return f(*args, **kwargs)
    return decorated_function


@app.after_request
def add_security_headers(response):
    """Add security headers to all responses."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self'"
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


def validate_request():
    """Validate incoming request for security."""
    # Check content length (prevent large payloads)
    if request.content_length and request.content_length > 1024 * 1024:  # 1MB limit
        return jsonify({
            "error": "Payload too large",
            "message": "Request payload exceeds size limit",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 413

    # Check for suspicious headers
    user_agent = request.headers.get('User-Agent', '')
    if len(user_agent) > 500:  # Suspiciously long user agent
        return jsonify({
            "error": "Invalid request",
            "message": "Request headers are malformed",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 400

    return None  # Valid request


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
    # Validate request first
    validation_error = validate_request()
    if validation_error:
        return validation_error

    try:
        uptime_seconds = time.time() - start_time

        # Safe bot instance checks
        bot_ready = False
        guild_count = 0
        user_count = 0
        latency_ms = None

        if bot_instance and hasattr(bot_instance, 'is_ready'):
            try:
                bot_ready = bot_instance.is_ready()
                guild_count = len(bot_instance.guilds) if hasattr(bot_instance, 'guilds') else 0
                latency_ms = round(bot_instance.latency * 1000, 2) if hasattr(bot_instance, 'latency') else None

                # Safely count users
                if hasattr(bot_instance, 'guilds') and bot_instance.guilds:
                    for guild in bot_instance.guilds:
                        member_count = getattr(guild, 'member_count', 0)
                        user_count += member_count if member_count is not None else 0

            except Exception as bot_error:
                # Log bot-specific errors but continue
                print(f"Bot status check error: {bot_error}")

        health_data = {
            "status": "healthy",
            "uptime_seconds": int(uptime_seconds),
            "uptime_hours": round(uptime_seconds / 3600, 2),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "bot_ready": bot_ready,
            "guilds": guild_count,
            "users": user_count,
            "latency_ms": latency_ms
        }

        return jsonify(health_data), 200

    except Exception as e:
        # Log the full error but return sanitized response
        print(f"Health check error: {e}")
        return jsonify({
            "status": "error",
            "error": "Internal server error occurred",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route('/status')
@require_auth
@rate_limit
def status_check():
    """Detailed status endpoint - requires authentication."""
    # Validate request first
    validation_error = validate_request()
    if validation_error:
        return validation_error

    try:
        uptime_seconds = time.time() - start_time

        # Safe metrics collection
        metrics = {
            "commands_total": 0,
            "errors_total": 0, 
            "api_calls_per_minute": 0,
            "memory_usage_mb": 0
        }

        if (bot_instance and hasattr(bot_instance, 'metrics_service') 
                and bot_instance.metrics_service):
            try:
                if hasattr(bot_instance.metrics_service, 'get_current_metrics'):
                    collected_metrics = bot_instance.metrics_service.get_current_metrics()
                    if isinstance(collected_metrics, dict):
                        metrics.update({
                            "commands_total": collected_metrics.get('commands_total', 0),
                            "errors_total": collected_metrics.get('errors_total', 0),
                            "api_calls_per_minute": collected_metrics.get('api_calls_per_minute', 0),
                            "memory_usage_mb": collected_metrics.get('memory_usage_mb', 0)
                        })
            except Exception as metrics_error:
                print(f"Metrics collection error: {metrics_error}")

        # Safe bot info collection
        bot_info = {
            "name": "Unknown",
            "id": None,
            "ready": False,
            "latency_ms": None
        }

        guild_count = 0
        user_count = 0

        if bot_instance:
            try:
                if hasattr(bot_instance, 'user') and bot_instance.user:
                    bot_info.update({
                        "name": str(bot_instance.user.name)[:50],  # Limit name length
                        "id": int(bot_instance.user.id),
                        "ready": bot_instance.is_ready() if hasattr(bot_instance, 'is_ready') else False,
                        "latency_ms": round(bot_instance.latency * 1000, 2) if hasattr(bot_instance, 'latency') else None
                    })

                if hasattr(bot_instance, 'guilds') and bot_instance.guilds:
                    guild_count = len(bot_instance.guilds)
                    for guild in bot_instance.guilds:
                        member_count = getattr(guild, 'member_count', 0)
                        user_count += member_count if member_count is not None else 0

            except Exception as bot_error:
                print(f"Bot info collection error: {bot_error}")

        # Safe service checks
        services = {
            "database": False,
            "backup_service": False,
            "background_tasks": False,
            "health_service": False
        }

        if bot_instance:
            services.update({
                "database": bool(getattr(bot_instance, 'db', None)),
                "backup_service": bool(getattr(bot_instance, 'backup_service', None)),
                "background_tasks": bool(getattr(bot_instance, 'background_tasks', None)),
                "health_service": bool(getattr(bot_instance, 'health_service', None))
            })

        status_data = {
            "bot": bot_info,
            "stats": {
                "guilds": guild_count,
                "users": user_count,
                "uptime_seconds": int(uptime_seconds),
                "uptime_hours": round(uptime_seconds / 3600, 2),
                "uptime_days": round(uptime_seconds / 86400, 2)
            },
            "metrics": metrics,
            "services": services,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        return jsonify(status_data), 200

    except Exception as e:
        # Log the full error but return sanitized response
        print(f"Status check error: {e}")
        return jsonify({
            "status": "error",
            "error": "Internal server error occurred",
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


@app.errorhandler(413)
def request_too_large(error):
    """Custom request too large error handler."""
    return jsonify({
        "error": "Request Too Large",
        "message": "Request payload exceeds maximum size limit",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 413


@app.errorhandler(400)
def bad_request(error):
    """Custom bad request error handler."""
    return jsonify({
        "error": "Bad Request",
        "message": "The server cannot process the request",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 400


@app.errorhandler(429)
def rate_limit_exceeded(error):
    """Custom rate limit error handler."""
    return jsonify({
        "error": "Rate Limit Exceeded",
        "message": f"Maximum {RATE_LIMIT_REQUESTS} requests per minute allowed",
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
    """Run Flask app in separate thread with enhanced error handling."""
    host = host or settings.security.flask_host
    port = port or settings.security.flask_port

    def run_app():
        try:
            # Configure Flask app for production
            app.config.update(
                SECRET_KEY=settings.security.api_secret[:32],  # Use part of API secret
                MAX_CONTENT_LENGTH=1024 * 1024,  # 1MB max request size
                JSON_SORT_KEYS=False,  # Don't sort JSON keys for better performance
                JSONIFY_PRETTYPRINT_REGULAR=False  # Disable pretty printing for production
            )

            print(f"🌐 Starting secured Flask server on {host}:{port}")
            app.run(
                host=host,
                port=port,
                debug=False,
                use_reloader=False,
                threaded=True,
                request_handler=None  # Use default request handler
            )
        except Exception as e:
            print(f"❌ Flask server error: {e}")

    flask_thread = Thread(target=run_app, daemon=True, name="FlaskThread")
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

    # Configure for testing
    app.config.update(
        SECRET_KEY=settings.security.api_secret[:32],
        MAX_CONTENT_LENGTH=1024 * 1024
    )

    app.run(host='0.0.0.0', port=8000, debug=True)
