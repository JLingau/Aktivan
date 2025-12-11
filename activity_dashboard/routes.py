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

def create_features(df):
    # Membuat copy dan sorting dari primary key dataset yaitu timestamp
    df = df.copy()
    df = df.sort_values(by='timestamp')

    # Periode waktu atau banyaknya kolom
    periods_1_min = 4
    periods_5_min = 20
    periods_10_min = 40
    periods_15_min = 60
    periods_30_min = 120
    df['hour_of_day'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    df['co2_lag_1min'] = df['co2_ppm'].shift(periods_1_min)
    df['co2_lag_5min'] = df['co2_ppm'].shift(periods_5_min)
    df['co2_lag_10min'] = df['co2_ppm'].shift(periods_10_min)
    df['co2_lag_30min'] = df['co2_ppm'].shift(periods_30_min)
    df['pm2_5_lag_5min'] = df['pm2_5_ug_m3'].shift(periods_5_min)
    df['pm2_5_lag_10min'] = df['pm2_5_ug_m3'].shift(periods_10_min)
    df['pm10_lag_5min'] = df['pm10_0_ug_m3'].shift(periods_5_min)
    df['pm10_lag_10min'] = df['pm10_0_ug_m3'].shift(periods_10_min)
    df['temp_lag_30min'] = df['temperature_c'].shift(periods_30_min)

    # Selisih dari data yang paling berpengaruh, suhu dan kelembapan merupakan nilai sensor yang jarang bergerak di dalam ruangan
    df['co2_delta_1min'] = df['co2_ppm'] - df['co2_lag_1min']
    df['co2_delta_5min'] = df['co2_ppm'] - df['co2_lag_5min']
    df['co2_delta_10min'] = df['co2_ppm'] - df['co2_lag_10min']
    df['co2_delta_30min'] = df['co2_ppm'] - df['co2_lag_30min']
    df['pm1_0_delta_5min'] = df['pm1_0_ug_m3'] - df['pm1_0_ug_m3'].shift(periods_5_min)
    df['pm1_0_delta_10min'] = df['pm1_0_ug_m3'] - df['pm1_0_ug_m3'].shift(periods_10_min)
    df['pm2_5_delta_5min'] = df['pm2_5_ug_m3'] - df['pm2_5_lag_5min']
    df['pm2_5_delta_10min'] = df['pm2_5_ug_m3'] - df['pm2_5_lag_10min']
    df['pm10_delta_5min'] = df['pm10_0_ug_m3'] - df['pm10_lag_5min']
    df['pm10_delta_10min'] = df['pm10_0_ug_m3'] - df['pm10_lag_10min']
    df['temp_delta_30min'] = df['temperature_c'] - df['temp_lag_30min']
    df['humidity_delta_10min'] = df['humidity_percent'] - df['humidity_percent'].shift(periods_10_min)

    # Volatilitas data tercermin dari nilai standar deviasi
    df['pm1_0_std_10min'] = df['pm1_0_ug_m3'].rolling(window=periods_10_min).std()
    df['pm2_5_std_10min'] = df['pm2_5_ug_m3'].rolling(window=periods_10_min).std()
    df['pm10_std_10min'] = df['pm10_0_ug_m3'].rolling(window=periods_10_min).std()
    df['pm1_0_std_15min'] = df['pm1_0_ug_m3'].rolling(window=periods_15_min).std()
    df['pm2_5_std_15min'] = df['pm2_5_ug_m3'].rolling(window=periods_15_min).std()
    df['pm10_std_15min'] = df['pm10_0_ug_m3'].rolling(window=periods_15_min).std()
    df['co2_std_1min'] = df['co2_ppm'].rolling(window=periods_1_min).std()
    df['co2_std_5min'] = df['co2_ppm'].rolling(window=periods_5_min).std()
    df['co2_std_10min'] = df['co2_ppm'].rolling(window=periods_10_min).std()
    df['co2_std_15min'] = df['co2_ppm'].rolling(window=periods_15_min).std()
    
    # Cleanup data yang NAN
    df_features = df.dropna()
    return df_features

# Logic Controller
@main_bp.route('/login', methods=['GET', 'POST'])
def login() : 
    # Cek Session
    if current_user.is_authenticated : 
        return redirect(url_for('main.home'))
    # Validasi form login
    if request.method == 'POST' : 
        user = User.query.filter_by(username = request.form['username']).first()
        if user and user.check_password(request.form['password']) : 
            login_user(user)
            return redirect(url_for('main.home'))
        else : 
            flash('Username atau password tidak cocok !')
    return render_template('login.html')

@main_bp.route('/logout')
@login_required
def logout() : 
    logout_user()
    return redirect(url_for('main.login'))

@main_bp.route('/')
@main_bp.route('/home')
@login_required
def home() : 
    return render_template('home.html')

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

    df_engineered = pd.DataFrame() 
    try:
        csv_file_path = current_app.config['CSV_FILE']
        with current_app.config['DATA_LOCK']:
            # Read last 200 rows for 30min lag (120 rows) + buffer
            df_history = pd.read_csv(csv_file_path, parse_dates=['timestamp']).tail(200)

        # 3. Lakukan feature engineering
        if len(df_history) > 0:
            df_engineered = create_features(df_history)
        
    except Exception as e:
        print(f"Error saat feature engineering: {e}")


    rf_model_10 = current_app.config.get('RF_MODEL')
    xgb_model_10 = current_app.config.get('XGB_MODEL')
    rf_model_4 = current_app.config.get('RF_MODEL_4_SCALE')
    xgb_model_4 = current_app.config.get('XGB_MODEL_4_SCALE')

    prediction_rf_10 = "N/A"
    prediction_xgb_10 = "N/A"
    prediction_rf_4 = "N/A"
    prediction_xgb_4 = "N/A"

    if not df_engineered.empty:
        # Ambil baris *terakhir* dari data yang sudah di-engineer
        features_for_prediction = df_engineered.iloc[[-1]]

        if rf_model_10:
            try:
                rf_features = rf_model_10.feature_names_in_
                prediction_rf_10 = int(rf_model_10.predict(features_for_prediction[rf_features])[0])
            except Exception as e: 
                print(f"Error prediksi RF: {e}")

        if xgb_model_10:
            try:
                xgb_features = xgb_model_10.feature_names_in_
                prediction_xgb_10 = int(xgb_model_10.predict(features_for_prediction[xgb_features])[0]) 
            except Exception as e: 
                print(f"Error prediksi XGB: {e}")

        if rf_model_4:
            try:
                rf_features = rf_model_4.feature_names_in_
                prediction_rf_4 = int(rf_model_4.predict(features_for_prediction[rf_features])[0])
            except Exception as e: 
                print(f"Error prediksi RF (4-Skala): {e}")

        if xgb_model_4:
            try:
                xgb_features = xgb_model_4.feature_names_in_
                prediction_xgb_4 = int(xgb_model_4.predict(features_for_prediction[xgb_features])[0]) 
            except Exception as e: 
                print(f"Error prediksi XGB (4-Skala): {e}")

    else:
        print("Menunggu data history cukup untuk prediksi...")
        prediction_rf_10 = "Calculating..."
        prediction_xgb_10 = "Calculating..."
        prediction_rf_4 = "Calculating..."
        prediction_xgb_4 = "Calculating..."

    # Tambahkan ke array untuk diakses di frontend
    sensor_data['prediction_rf_10'] = prediction_rf_10
    sensor_data['prediction_xgb_10'] = prediction_xgb_10
    sensor_data['prediction_rf_4'] = prediction_rf_4
    sensor_data['prediction_xgb_4'] = prediction_xgb_4

    try:
        current_app.config['LATEST_DATA_HISTORY'].append(sensor_data)
    except Exception as e:
        print(f"Kesalahan saat menyimpan data ke history: {e}")
        return jsonify({"status": "error", "message": "Gagal menyimpan data"}), 500
    
    return jsonify({
        "status": "success", 
        "prediction_rf": prediction_rf_10, 
        "prediction_xgb": prediction_xgb_10,
        "prediction_rf_4": prediction_rf_4, 
        "prediction_xgb_4": prediction_xgb_4
    })

@main_bp.route('/get_latest_data')
def get_latest_data() :
    with current_app.config['DATA_LOCK'] : 
        return jsonify(list(current_app.config['LATEST_DATA_HISTORY']))