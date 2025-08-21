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
            "users": sum(guild.member_count for guild in bot_instance.guilds) if bot_instance else 0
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
                "users": sum(guild.member_count for guild in bot_instance.guilds) if bot_instance else 0,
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


def run_flask_app(host='0.0.0.0', port=8000):
    """Run Flask app in separate thread."""
    def run_app():
        app.run(host=host, port=port, debug=False, use_reloader=False)

    flask_thread = Thread(target=run_app, daemon=True)
    flask_thread.start()
    return flask_thread
