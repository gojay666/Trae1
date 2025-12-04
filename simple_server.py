from flask import Flask

app = Flask(__name__)

@app.route('/')
def index():
    return 'Hello, World!'

if __name__ == '__main__':
    print("Starting server on http://0.0.0.0:5005")
    app.run(host='0.0.0.0', port=5005, debug=False)
