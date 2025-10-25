from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, LoginManager
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'main.login'

@login_manager.user_loader
def load_user(user_id) :
    return User.query.get(int(user_id))

# Model User
class User(UserMixin, db.Model) :
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    def set_password(self, password) :
        self.password_hash = generate_password_hash(password)

    def check_password(self, password) : 
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self) : 
        return f'<User {self.username}>'