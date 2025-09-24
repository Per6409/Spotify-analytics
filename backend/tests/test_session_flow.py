import importlib
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

# Ensure backend package is discoverable when tests run from repo root
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def test_app(monkeypatch, tmp_path):
    db_path = tmp_path / 'test.db'
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_path.as_posix()}')
    monkeypatch.setenv('FRONTEND_ORIGIN', 'http://frontend.test')
    monkeypatch.setenv('FRONTEND_REDIRECT_SUCCESS', 'http://frontend.test/success')
    monkeypatch.setenv('SECRET_KEY', 'test-secret')
    for module in ['app', 'storage', 'analytics', 'ingest', 'models']:
        sys.modules.pop(module, None)
    app_module = importlib.import_module('app')
    client = app_module.app.test_client()
    return app_module, client


def test_overview_requires_session(test_app):
    _, client = test_app
    response = client.get('/api/overview')
    assert response.status_code == 401
    assert response.get_json() == {'error': 'unauthorized'}


def test_auth_flow_sets_session_and_allows_api(monkeypatch, test_app):
    app_module, client = test_app

    def fake_exchange(code: str):
        assert code == 'auth-code'
        return (
            {
                'access_token': 'access-token',
                'refresh_token': 'refresh-token',
                'expires_in': 3600,
            },
            {
                'id': 'test_user',
                'display_name': 'Test User',
            },
        )

    monkeypatch.setattr(app_module, 'exchange_code_for_tokens', fake_exchange)

    login_response = client.get('/auth/login')
    assert login_response.status_code == 302
    spotify_url = login_response.headers['Location']
    assert 'state=' in spotify_url

    with client.session_transaction() as sess:
        state = sess['oauth_state']

    callback_response = client.get('/auth/callback', query_string={'code': 'auth-code', 'state': state})
    assert callback_response.status_code == 302
    assert callback_response.headers['Location'] == 'http://frontend.test/success'

    from models import Album, Artist, Listen, Track, User

    SessionLocal = app_module.SessionLocal
    with SessionLocal() as session:
        user = session.query(User).filter(User.spotify_id == 'test_user').one()
        user_id = user.id
        now = datetime.now(timezone.utc)
        artist = Artist(spotify_id='artist-1', name='Artist 1')
        session.add(artist)
        session.flush()
        album = Album(spotify_id='album-1', name='Album 1')
        session.add(album)
        session.flush()
        track = Track(
            spotify_id='track-1',
            name='Track 1',
            artist_id=artist.id,
            album_id=album.id,
            duration_ms=180000,
            isrc=None,
        )
        session.add(track)
        session.flush()
        session.add(
            Listen(
                user_id=user_id,
                track_spotify_id=track.spotify_id,
                played_at_utc=now,
                ms_played=60000,
                source='recent',
                device_type=None,
                context_type=None,
                context_id=None,
                progress_ms_at_log=None,
            )
        )
        session.commit()

    with client.session_transaction() as sess:
        assert sess.get('user_id') == user_id

    overview = client.get('/api/overview')
    assert overview.status_code == 200
    data = overview.get_json()
    assert data['total_plays'] == 1
    assert data['minutes'] == 1
