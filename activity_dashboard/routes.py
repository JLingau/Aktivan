import pandas as pd
import csv
import os
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user
from .models import db, User

# Object blueprint untuk pemanggilan pada app.py
main_bp = Blueprint('main', __name__)

# Helper function untuk write file CSV
def log_to_csv(data_dict) : 
    csv_file_path = current_app.config['CSV_FILE']
    data_lock = current_app.config['DATA_LOCK']

    fieldnames = [
        'timestamp', 'temperature_c', 'humidity_percent', 'co2_ppm', 
        'pm1_0_ug_m3', 'pm2_5_ug_m3', 'pm10_0_ug_m3'
    ]

    with data_lock : 
        try : 
            file_exists = os.path.isfile(csv_file_path)
            with open(csv_file_path, mode='a', newline='', encoding='utf-8') as f :
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                if not file_exists : 
                    writer.writeheader()
                writer.writerow(data_dict)
        except Exception as e : 
            print(f"Gagal menulis ke CSV : {e}")

# Logic Controller
@main_bp.route('/login', methods=['GET', 'POST'])
def login() : 
    # Cek Session
    if current_user.is_authenticated : 
        return redirect(url_for('main.dashboard'))
    # Validasi form login
    if request.method == 'POST' : 
        user = User.query.filter_by(username = request.form['username']).first()
        if user and user.check_password(request.form['password']) : 
            login_user(user)
            return redirect(url_for('main.dashboard'))
        else : 
            flash('Username atau password tidak cocok !')
    return render_template('login.html')

@main_bp.route('/logout')
@login_required
def logout() : 
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/')
@main_bp.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@main_bp.route('/report')
@login_required
def report() : 
    return render_template('report.html')

# Menerima POST request dari ESP32
@main_bp.route('/update_data', methods=['POST'])
def update_data() : 
    try:
        data_in = request.form
        
        # Ambil data dari POST Request ESP32 dan konversi ke tipe data yang benar
        sensor_data = {
            'timestamp': data_in.get('timestamp'),
            'temperature_c': float(data_in.get('temperature')),
            'humidity_percent': float(data_in.get('humidity')),
            'co2_ppm': int(data_in.get('co2')),
            'pm1_0_ug_m3': int(data_in.get('pm1_0')),
            'pm2_5_ug_m3': int(data_in.get('pm2_5')),
            'pm10_0_ug_m3': int(data_in.get('pm10_0'))
        }
    except Exception as e:
        print(f"Data tidak diterima : {e}")
        return jsonify({"status": "error", "message": "Data tidak valid atau hilang"}), 400
        
    print(f"Menerima data sensor: {sensor_data}")

    # Simpan data sensor ke CSV dengan helper function.
    try:
        log_to_csv(sensor_data)
        print("Data mentah berhasil disimpan ke CSV.")
    except Exception as e:
        print(f"Kesalahan saat menyimpan ke CSV: {e}")

    features_full = pd.DataFrame([sensor_data])
    feature_names_for_model = ['temperature_c', 'humidity_percent', 'co2_ppm']
    try:
        features_to_predict = features_full[feature_names_for_model]
    except KeyError as e:
        print(f"ERROR ! Fitur Menunjukkan  : {e}")
        return jsonify({"status": "error", "message": "Mismatch Fitur !"}), 500

    # Load .pkl file model
    rf_model = current_app.config.get('RF_MODEL')
    xgb_model = current_app.config.get('XGB_MODEL')

    prediction_rf = "N/A"
    prediction_xgb = "N/A"

    if rf_model:
        try:
            prediction_rf = int(rf_model.predict(features_to_predict)[0])
        except Exception as e: 
            print(f"Error prediksi RF: {e}")
    
    if xgb_model:
        try:
            prediction_xgb = int(xgb_model.predict(features_to_predict)[0])
        except Exception as e: 
            print(f"Error prediksi XGB: {e}")

    # Tambahkan ke array untuk diakses di frontend
    sensor_data['prediction_rf'] = prediction_rf
    sensor_data['prediction_xgb'] = prediction_xgb

    try:
        current_app.config['LATEST_DATA_HISTORY'].append(sensor_data)
    except Exception as e:
        print(f"Kesalahan saat menyimpan data ke history: {e}")
        return jsonify({"status": "error", "message": "Gagal menyimpan data"}), 500
    
    return jsonify({
        "status": "success", 
        "prediction_rf": prediction_rf, 
        "prediction_xgb": prediction_xgb
    })

@main_bp.route('/get_latest_data')
def get_latest_data() :
    with current_app.config['DATA_LOCK'] : 
        return jsonify(list(current_app.config['LATEST_DATA_HISTORY']))