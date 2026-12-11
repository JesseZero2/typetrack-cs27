# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Disposable loopback browser verification; never uses an existing DB

import os
from unittest.mock import patch

from app import create_app
from extensions import db
from models import User, Classroom, ClassMembership, PracticeText
from scripts.seed import seed_data
from services.historical_seed import seed_history


PASSWORD = 'BrowserFixturePassword123!'


def create_browser_app():
    """Create only an in-memory SQLite app, with fictional fixture credentials."""
    with patch.dict(os.environ, {'APP_ENV': 'development', 'DATABASE_URL': 'sqlite:///:memory:'}), patch('app.load_dotenv'):
        app = create_app({
            'TESTING': True, 'SECRET_KEY': 'disposable-browser-fixture-only',
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'WTF_CSRF_ENABLED': True
        })
    with app.app_context():
        if db.engine.url.database != ':memory:':
            raise RuntimeError('Browser fixtures require an in-memory database.')
        db.create_all()
        seed_data(PASSWORD)
        seed_history()
        owner = db.session.scalar(db.select(User).where(User.email == 'seed.instructor01@example.com'))
        student = db.session.scalar(db.select(User).where(User.email == 'seed.student01@example.com'))
        classroom = db.session.scalar(db.select(Classroom).where(Classroom.instructor_id == owner.id))
        for number in range(1, 25):
            user = User(full_name=f'Browser Demo {number:02d}', email=f'browser{number:02d}@example.com',
                        role='student', password_hash=student.password_hash, is_demo=True)
            db.session.add(user)
            db.session.flush()
            db.session.add(ClassMembership(class_id=classroom.id, student_id=user.id))
            extra_class = Classroom(instructor_id=owner.id, class_name=f'Browser Class {number:02d}', section='FIXTURE')
            db.session.add(extra_class)
            db.session.flush()
            db.session.add(ClassMembership(class_id=extra_class.id, student_id=student.id))
            db.session.add(PracticeText(created_by=owner.id, title=f'Browser Passage {number:02d}',
                                       content='abc abc abc abc abc abc', difficulty='beginner'))
        db.session.commit()
        print(f'Disposable class join code: {classroom.join_code}', flush=True)
    return app


def fixture_definition(word):
    return {'word': word, 'phonetic': None,
            'definitions': [{'part_of_speech': 'noun', 'definition': 'A disposable dictionary fixture for browser verification.'}],
            'source': 'Local test double (not a live provider check)'}


if __name__ == '__main__':
    application = create_browser_app()
    with patch('services.dictionary_service.fetch_provider', side_effect=fixture_definition):
        application.run(host='127.0.0.1', port=8765, debug=False, use_reloader=False)
