import os
import logging
from datetime import datetime
from secrets import token_urlsafe

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, request, session
from flask_cors import CORS

from storage import get_session_maker, init_db
from analytics import api_overview, api_top, api_heatmap
from ingest import spotify_oauth, exchange_code_for_tokens, upsert_user_tokens
from scheduler import start_scheduler


load_dotenv()
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s %(name)s: %(message)s')
log = logging.getLogger('backend')


SessionLocal = get_session_maker()
init_db(SessionLocal)

frontend_origin = os.getenv('FRONTEND_ORIGIN', 'http://localhost:5173')


app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'change-me')
app.config.setdefault('SESSION_COOKIE_SAMESITE', 'Lax')
app.config.setdefault('SESSION_COOKIE_SECURE', False)
CORS(
    app,
    resources={
        r"/api/*": {"origins": frontend_origin},
        r"/auth/*": {"origins": frontend_origin},
    },
    supports_credentials=True,
)


# --------------------------- Auth endpoints ---------------------------
@app.get('/auth/login')
def auth_login():
    state = token_urlsafe(16)
    session['oauth_state'] = state
    url = spotify_oauth().get_authorize_url(state=state)
    return redirect(url)


@app.get('/auth/callback')
def auth_callback():
    error = request.args.get('error')
    if error:
        return f'Auth error: {error}', 400

    received_state = request.args.get('state')
    expected_state = session.pop('oauth_state', None)
    if not received_state or received_state != expected_state:
        return 'Invalid or missing state parameter', 400

    code = request.args.get('code')
    if not code:
        return 'Missing code', 400

    token_data, profile = exchange_code_for_tokens(code)
    with SessionLocal() as s:
        user = upsert_user_tokens(s, profile, token_data)
        s.commit()

    session['user_id'] = user.id
    redirect_target = os.getenv('FRONTEND_REDIRECT_SUCCESS') or frontend_origin
    return redirect(redirect_target)


# ---------------------------- API endpoints ---------------------------
@app.get('/api/overview')
def overview():
    period = request.args.get('period', 'week')
    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'unauthorized'}), 401

    with SessionLocal() as s:
        return jsonify(api_overview(s, int(user_id), period))


@app.get('/api/top')
def top():
    scope = request.args.get('scope', 'artists')
    period = request.args.get('period', 'week')
    try:
        limit = int(request.args.get('limit', '10'))
    except (TypeError, ValueError):
        return jsonify({'error': 'invalid limit'}), 400

    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'unauthorized'}), 401

    with SessionLocal() as s:
        return jsonify(api_top(s, int(user_id), scope, period, limit))


@app.get('/api/heatmap')
def heatmap():
    period = request.args.get('period', 'week')
    artist_id_param = request.args.get('artist_id')
    artist_id = None
    if artist_id_param not in (None, ''):
        try:
            artist_id = int(artist_id_param)
        except (TypeError, ValueError):
            return jsonify({'error': 'invalid artist_id'}), 400

    user_id = session.get('user_id')
    if user_id is None:
        return jsonify({'error': 'unauthorized'}), 401

    with SessionLocal() as s:
        return jsonify(api_heatmap(s, int(user_id), period, artist_id))


@app.get('/api/health')
def health():
    return jsonify({'status': 'ok', 'time': datetime.utcnow().isoformat() + 'Z'})


# ----------------------------- App startup ----------------------------
def _maybe_start_scheduler():
    if os.getenv('START_JOBS', 'true').lower() in ('true', '1', 'yes'):
        start_scheduler(SessionLocal)


if __name__ == '__main__':
    _maybe_start_scheduler()
    port = int(os.getenv('APP_PORT', '8000'))
    host = os.getenv('APP_HOST', '0.0.0.0')
    log.info(f'Starting Flask on http://{host}:{port}')
    app.run(host=host, port=port)
