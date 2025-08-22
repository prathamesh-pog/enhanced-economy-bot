"""Flask web server for health monitoring."""

import json
import time
from datetime import datetime, timezone
from flask import Flask, jsonify
from threading import Thread

app = Flask(__name__)
bot_instance = None
start_time = time.time()


def create_flask_app(bot):
    """Initialize Flask app with bot reference."""
    global bot_instance
    bot_instance = bot
    return app


@app.route('/')
def index():
    """Root endpoint - fixes 404 when accessing base URL."""
    return jsonify({
        "message": "Spirit Bot Enterprise Edition API",
        "version": "1.0.0",
        "status": "running",
        "available_endpoints": [
            "/",
            "/health",
            "/status",
            "/ping"
        ],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.route('/health')
def health_check():
    """Health check endpoint."""
    try:
        uptime_seconds = time.time() - start_time

        health_data = {
            "status": "healthy",
            "uptime_seconds": int(uptime_seconds),
            "uptime_hours": round(uptime_seconds / 3600, 1),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "bot_ready": bot_instance.is_ready() if bot_instance else False,
            "guilds": len(bot_instance.guilds) if bot_instance else 0,
            # FIXED: Handle None member_count safely
            "users": sum(getattr(guild, 'member_count', 0) or 0 for guild in bot_instance.guilds) if bot_instance else 0
        }

        return jsonify(health_data), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route('/status')
def status_check():
    """Detailed status endpoint."""
    try:
        uptime_seconds = time.time() - start_time

        if bot_instance and hasattr(bot_instance, 'metrics_service') and bot_instance.metrics_service:
            metrics = bot_instance.metrics_service.get_current_metrics()
        else:
            metrics = {}

        status_data = {
            "bot": {
                "name": bot_instance.user.name if bot_instance and bot_instance.user else "Unknown",
                "id": bot_instance.user.id if bot_instance and bot_instance.user else None,
                "ready": bot_instance.is_ready() if bot_instance else False,
                "latency": round(bot_instance.latency * 1000, 2) if bot_instance else None
            },
            "stats": {
                "guilds": len(bot_instance.guilds) if bot_instance else 0,
                # FIXED: Handle None member_count safely
                "users": sum(getattr(guild, 'member_count', 0) or 0 for guild in bot_instance.guilds) if bot_instance else 0,
                "uptime_seconds": int(uptime_seconds),
                "uptime_hours": round(uptime_seconds / 3600, 1)
            },
            "metrics": {
                "commands_total": metrics.get('commands_total', 0),
                "errors_total": metrics.get('errors_total', 0),
                "api_calls_per_minute": metrics.get('api_calls_per_minute', 0)
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        return jsonify(status_data), 200

    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }), 500


@app.route('/ping')
def ping():
    """Simple ping endpoint."""
    return jsonify({
        "message": "pong",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 200


@app.errorhandler(404)
def not_found(error):
    """Custom 404 error handler."""
    return jsonify({
        "error": "Not Found",
        "message": "The requested URL was not found on the server.",
        "available_endpoints": [
            "GET /",
            "GET /health", 
            "GET /status",
            "GET /ping"
        ],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Custom 500 error handler."""
    return jsonify({
        "error": "Internal Server Error",
        "message": "The server encountered an internal error.",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }), 500


def run_flask_app(host='0.0.0.0', port=8000):
    """Run Flask app in separate thread."""
    def run_app():
        app.run(host=host, port=port, debug=False, use_reloader=False)

    flask_thread = Thread(target=run_app, daemon=True)
    flask_thread.start()
    return flask_thread


# For testing the Flask app independently
if __name__ == '__main__':
    print("🌐 Testing Flask server on http://localhost:8000")
    print("Available endpoints:")
    print("  GET / - API information")
    print("  GET /health - Health check")
    print("  GET /status - Detailed status")
    print("  GET /ping - Simple ping")
    app.run(host='0.0.0.0', port=8000, debug=True)
