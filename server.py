from flask  import Flask, request, jsonify,render_template,send_file
import os
import firebase_admin
from firebase_admin import credentials, firestore,db,auth
import datetime
import threading

import asyncio 
cred = credentials.Certificate("cred.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://gpsapp-23781-default-rtdb.firebaseio.com/'
})
firestore_db = firestore.client()
realtime_db = db.reference('/')
app = Flask(__name__)
lock = threading.Lock()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    user = auth.create_user(email=data['email'], password=data['password'])
    db.reference(f'/users/{user.uid}').set({
        'email': data['email'],
        'role': data.get('role', 'client')
    })
    return jsonify({"success": True, "uid": user.uid})



@app.route('/login', methods=['POST'])
def login():
    # For client-side, Firebase Auth JS handles login
    return jsonify({"message": "Use Firebase JS auth for login"})

@app.route('/scooters', methods=['GET'])
def list_scooters():
    scooters = db.reference('/scooters').get()
    return jsonify(scooters)

@app.route('/rent', methods=['POST'])
def rent_scooter():
    data = request.json
    scooter = db.reference(f'/scooters/{data["scooter_id"]}').get()
    if not scooter or not scooter['available']:
        return jsonify({"error": "Scooter not available"}), 400

    # Calculate price
    price = (data['duration'] // 15) * scooter['price_per_15min']

    rental_id = db.reference('/rentals').push({
        "user_id": data['user_id'],
        "scooter_id": data['scooter_id'],
        "time_start": data['time_start'],
        "time_end": data['time_end'],
        "duration": data['duration'],
        "price": price
    }).key

    db.reference(f'/scooters/{data["scooter_id"]}').update({"available": False})
    return jsonify({"success": True, "rental_id": rental_id, "price": price})

@app.route('/track/<scooter_id>', methods=['GET'])
def track_scooter(scooter_id):
    scooter = db.reference(f'/scooters/{scooter_id}').get()
    if not scooter:
        return jsonify({"error": "Scooter not found"}), 404
    return jsonify({"lat": scooter['last_lat'], "lng": scooter['last_lng']})

if __name__ == '__main__':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    t1= threading.Thread(target=lambda: app.run(port=5001)).start()


    t1.join()
    print("After flask app")

    