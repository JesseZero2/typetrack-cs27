# TypeTrack - CS-27
# Flask extensions module
# ELEC4 Python Case Study Project

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect


# Database ORM
db = SQLAlchemy()

# Database migrations
migrate = Migrate()

# User authentication
login_manager = LoginManager()

# Protection against cross-site request forgery
csrf = CSRFProtect()