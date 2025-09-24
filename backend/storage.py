import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base


_engine = None
_SessionLocal = None


def get_session_maker():
	global _engine, _SessionLocal
	if _SessionLocal is None:
		url = os.getenv('DATABASE_URL', 'sqlite:///tracker.db')
		connect_args = {'check_same_thread': False} if url.startswith('sqlite') else {}
		_engine = create_engine(url, echo=False, future=True, connect_args=connect_args)
		_SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
	return _SessionLocal


def init_db(SessionLocal):
	# Ensure engine exists then create tables
	_ = get_session_maker()
	global _engine
	if _engine is None:
		# Should not happen, but safeguard
		url = os.getenv('DATABASE_URL', 'sqlite:///tracker.db')
		connect_args = {'check_same_thread': False} if url.startswith('sqlite') else {}
		_engine = create_engine(url, echo=False, future=True, connect_args=connect_args)
	Base.metadata.create_all(bind=_engine)
