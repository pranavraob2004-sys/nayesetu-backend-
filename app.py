import os

from flask import Flask
from controllers.ask_controller import ask_bp
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

app.register_blueprint(ask_bp)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5001"))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"
    host = os.getenv("HOST", "0.0.0.0")
    app.run(debug=debug, host=host, port=port)
