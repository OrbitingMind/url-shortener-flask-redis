"""
Application entry point. Run with:

    python app.py

or via a WSGI server:

    gunicorn 'app:create_app()'
"""
from flask import Flask, jsonify, render_template

from routes import bp as shortener_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(shortener_bp)

    @app.route("/", methods=["GET"])
    def home():
        return render_template("index.html")

    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"}), 200

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)