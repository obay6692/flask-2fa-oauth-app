from flask import Flask, render_template, redirect, url_for, session, jsonify
from authlib.integrations.flask_client import OAuth
from auth import auth_bp
from db import init_db, get_db_connection
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Initialiser databasen ved oppstart
init_db()

# Configure OAuth2 with Authlib.
# GitHub Client ID and Secret are loaded from environment variables.
# Create a .env file (see .env.example) or export them in your shell:
#   export GITHUB_CLIENT_ID=...
#   export GITHUB_CLIENT_SECRET=...
oauth = OAuth(app)
github = oauth.register(
    name='github',
    client_id=os.environ.get('GITHUB_CLIENT_ID'),
    client_secret=os.environ.get('GITHUB_CLIENT_SECRET'),
    access_token_url='https://github.com/login/oauth/access_token',
    authorize_url='https://github.com/login/oauth/authorize',
    authorize_params=None,
    redirect_uri='http://localhost:5000/auth/github/callback',
    client_kwargs={'scope': 'user:email'}
)


@app.route('/login/github')
def login_with_github():
    redirect_uri = url_for('github_callback', _external=True)
    print("Redirect URI:", redirect_uri)  # Sjekk at denne URI-en er riktig
    return github.authorize_redirect(redirect_uri=redirect_uri)


@app.route('/auth/github/callback')
def github_callback():
    try:
        token = github.authorize_access_token()  # Henter access token fra GitHub
        print("Access Token:", token)  # Logg access token for å se om det hentes riktig

        # Bruk full URL for GitHub API-endepunktet
        user_info = github.get('https://api.github.com/user').json()
        print("User Info:", user_info)  # Logg brukerinfo for å sjekke innholdet

        return oauth_login_user(user_info)

    except Exception as e:
        print("Error during GitHub OAuth callback:", e)
        return jsonify({"error": "Internal Server Error"}), 500




def oauth_login_user(user_info):
    username = user_info.get('login')
    email = user_info.get('email')

    if email is None:
        email = f"{username}@github.com"

    with get_db_connection() as conn:
        user = conn.execute("SELECT * FROM users WHERE username = ? AND provider = ?", (username, 'github')).fetchone()
        if not user:
            conn.execute("INSERT INTO users (username, email, provider) VALUES (?, ?, ?)",
                         (username, email, 'github'))
            conn.commit()

    session['username'] = username
    print("User logged in:", username)
    return redirect(url_for('dashboard'))



# Registrer auth blueprints
app.register_blueprint(auth_bp)

# Server GUI for registrering og innlogging
@app.route("/")
def home():
    return render_template("index.html")

# Rute for dashboard
@app.route("/dashboard")
def dashboard():
    if 'username' in session:
        return render_template("dashboard.html", username=session['username'])
    return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.pop('username', None)
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)


