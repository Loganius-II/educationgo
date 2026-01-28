import flask
from waitress import serve

app = flask.Flask(__name__)
app.secret_key = "secret"

@app.route('/')
def root():

    return flask.render_template('index.html')

serve(app, port=8001)