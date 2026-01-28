from flask import Flask, jsonify, abort, render_template, flash, get_flashed_messages, send_from_directory, url_for, session, request, redirect
from os.path import exists
from werkzeug.security import generate_password_hash, check_password_hash
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired
from flask_wtf import FlaskForm
import os
import sys
import json
from flask_wtf.csrf import CSRFProtect
from waitress import serve
from threading import Thread
import time


app = Flask(__name__)
app.secret_key = "SECRET"

# global app variables ---
announcements =""

with open('users.json', 'r') as f:
    users = json.load(f)
# ------

CSRFProtect(app)

class LogForm(FlaskForm):
    username = StringField('username', validators=[DataRequired()])
    password = PasswordField('password', validators=[DataRequired()])
    submit = SubmitField('submit') # try adding a submit name to the
                                   # login.html if im getting errors here

class AdminForm(FlaskForm):
    textfield = StringField('field')
    submit = SubmitField('announce')

    submit_restart = SubmitField('restart server')
    shutdown = SubmitField('shutdown server')

@app.route("/get_my_ip", methods=["GET"])
def get_my_ip():
    return jsonify({'ip': request.remote_addr}), 200

@app.route('/')
def root():
    print(request.environ['REMOTE_ADDR'])
    try:
        if session['username']:
            return redirect(url_for('home', username=session.get('username'), announcements=announcements))
            #return render_template('home.html', username=session.get('username'), announcements=announcements)
    except:
         #return redirect(url_for('login'))
         return render_template('edu.html')


@app.route('/home/<username>')
def home(username):
     if 'username' not in session:
        return redirect(url_for('login'))
     elif session['username'] != username:
        return redirect(url_for('serve_game', game=username))
     else:
        return render_template('home.html', announcements=announcements, username=username)
        #return redirect(url_for('root'))

@app.route('/game')
def last_game():
    recent_game = session.get('last_game')
    if recent_game:
        return redirect(url_for('serve_game', game=recent_game))
    abort(404, description="No Recent Game Selected")

@app.route('/<game>/')
def serve_game(game):
    # Save most recent game to session
    if 'username' not in session:
        return redirect(url_for('login'))
    else:

        # 1. Check for a templated HTML game
        template_path = f'templates/{game}/index.html'
        if exists(template_path):
            game_url = url_for('static', filename=f'{game}/index.html')
            return render_template('game_wrapper.html', game=game, game_url=game_url)

        # 2. Check for static HTML game
        static_index_path = f'static/{game}/index.html'
        if exists(static_index_path):
            game_url = url_for('serve_game_static', game=game, filename='index.html')
            session['last_game'] = game
            return render_template('game_wrapper.html', game=game, game_url=game_url)

        abort(404, description="Game Not Found")


@app.route('/<game>/<path:filename>')
def serve_game_static(game, filename):
    static_file_path = f'static/{game}/{filename}'
    if exists(static_file_path):
        return send_from_directory(f'static/{game}', filename)
    abort(404, "File Not Found")

# Admin panel -----
def restart_server():
    time.sleep(3)
    os.execv(sys.executable, ['python'] + sys.argv)

def shutdown():
    time.sleep(3)
    sys.exit(0)

@app.route('/admin')
def admin():
    if session['username'] == 'admin':
        form = AdminForm()
        try:
            status = get_flashed_messages()
            status = status[0]
        except IndexError:
            status = ""
        return render_template('admin.html', form=form, status=status)
    else:
        abort(403, "Access Forbidden")

@app.route('/admin_change', methods=['POST'])
def admin_change():
    global announcements
    form = AdminForm()

    if form.validate_on_submit() and form.submit.data:
        announcements = form.textfield.data
        flash("announcements successfully updated")

    elif form.submit_restart.data:
        flash("server restarting...")
        t = Thread(target=restart_server)
        t.start()

    elif form.shutdown.data:
        flash("server shutting down...")
        t = Thread(target=shutdown)
        t.start()

    return redirect(url_for('admin'))


# Login ------
@app.route('/login')
def login():
    form = LogForm()
    return render_template('login.html', form=form)

@app.route('/lg', methods=['POST'])
def lg():
    # implementing CSRF protection
    form = LogForm()

    if request.method == 'POST' and form.validate():
        username = form.username.data
        password = form.password.data

        print(username, password)
        if username in users and check_password_hash(users[username],password):
            session['username'] = username
            if username != 'admin':
                return redirect(url_for('home', username=username, announcements=announcements))
            else:
                form = AdminForm()
                return redirect(url_for('admin'))
        else:
            return render_template('login.html', form=form, invalid="invalid credentials")
# Register ------
@app.route('/register')
def register():
    reg = LogForm()
    return render_template('register.html', form=reg)

@app.route('/rg', methods=['POST'])
def rg():
    reg = LogForm()
    if request.method == 'POST' and reg.validate():
        username = reg.username.data
        password = reg.password.data
        if username in users:
            return render_template('register.html', form=reg, invalid="username taken")
        else:
            users[username] = generate_password_hash(password)
            with open('users.json', 'w') as f:
                json.dump(users, f, indent=4)

            session['username'] = username

            return """
                <html>
                <head>
                    <meta http-equiv="refresh" content="1;url=/home/{}">
                </head>
                <body>
                    
                </body>
                </html>
            """.format(username)

# logout ---
@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('login'))

# errors ---
@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="Page not found"), 404

@app.errorhandler(403)
def forbidden(error):
    return render_template("forbidden.html"), 403

@app.errorhandler(Exception)
def error(error):
    code = getattr(error, 'code', 500)
    message = str(error)
    return render_template("error.html", code=code, message=message), code


if __name__ == '__main__':
    serve(app, port=5000)
