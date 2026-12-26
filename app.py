from flask import Flask, jsonify

app = Flask(__name__)

EMPLOYEES = [
    {"id": 1, "name": "Dharma", "role": "DevOps Engineer"},
    {"id": 2, "name": "John", "role": "Developer"},
    {"id": 3, "name": "David", "role": "Tester"},
]


@app.get("/")
def home():
    return jsonify({
        "application": "Employee Management API",
        "status": "running",
        "version": "1.0.0",
    })


@app.get("/health")
def health():
    return jsonify({"status": "healthy"}), 200


@app.get("/employees")
def employees():
    return jsonify(EMPLOYEES), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
