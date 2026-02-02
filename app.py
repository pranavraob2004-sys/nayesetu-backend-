from flask import Flask
from controllers.ask_controller import ask_bp
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

app.register_blueprint(ask_bp)

if __name__ == "__main__":
    app.run(debug=True)
