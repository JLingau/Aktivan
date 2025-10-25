import os
import joblib
import threading
from flask import Flask
from collections import deque
from xgboost import XGBClassifier
from .models import db, login_manager

def create_app():
    app = Flask(__name__)
    
    # Path ProjectRoot
    project_root = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))

    # Konfigurasi DB MySQL
    DB_USER = 'root'
    DB_PASS = ''
    DB_HOST = 'localhost'
    DB_NAME = 'activity_db'

    app.config['SECRET_KEY'] = 'd4a8f7b1e3e7f9a1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7'
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    try:
        rf_path = os.path.join(project_root, 'random_forest_activity_model_kamar.pkl')
        app.config['RF_MODEL'] = joblib.load(rf_path)
        print("Random Forest Model Loaded !")
    except Exception as e:
        app.config['RF_MODEL'] = None
        print(f"Error : {e}")

    try:
        xgb_path = os.path.join(project_root, 'xgboost_activity_model_kamar.json') 
        xgb_model_instance = XGBClassifier()
        xgb_model_instance.load_model(xgb_path)
        app.config['XGB_MODEL'] = xgb_model_instance
        print("XGBoost Model Loaded !")
    except Exception as e:
        app.config['XGB_MODEL'] = None
        print(f"Error : {e}")

    # Baca dan simpan 20 data terakhir untuk grafik sensor
    app.config['LATEST_DATA_HISTORY'] = deque(maxlen=20)
    app.config['DATA_LOCK'] = threading.Lock()

    # Nama file CSV utk disave
    app.config['CSV_FILE'] = os.path.join(project_root, 'sensor_kamar.csv')

    # INIT App
    db.init_app(app)
    login_manager.init_app(app)

    from . import routes
    app.register_blueprint(routes.main_bp)

    return app