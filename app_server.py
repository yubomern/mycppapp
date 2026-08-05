from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, db, auth
import datetime

# Initialize Firebase Admin
cred = credentials.Certificate("cred.json")
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://gpsapp-23781-default-rtdb.firebaseio.com/'  # Replace with your Firebase DB URL
})

app = Flask(__name__)
CORS(app)

# --- ROUTES --- #

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    try:
        user = auth.create_user(email=data['email'], password=data['password'])
        db.reference(f'/users/{user.uid}').set({
            'email': data['email'],
            'role': data.get('role', 'client')
        })
        return jsonify({"success": True, "uid": user.uid})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/login', methods=['POST'])
def login():
    return jsonify({"message": "Use Firebase JS Auth on client side for login"})

# --- SCOOTER CRUD --- #

@app.route('/scooters', methods=['GET'])
def get_scooters():
    scooters = db.reference('/scooters').get() or {}
    return jsonify(scooters)

@app.route('/scooters', methods=['POST'])
def add_scooter():
    data = request.json
    scooter_id = data['scooter_id']
    db.reference(f'/scooters/{scooter_id}').set({
        'available': True,
        'price_per_15min': data.get('price_per_15min', 7),
        'last_lat': data.get('last_lat', 36.8),
        'last_lng': data.get('last_lng', 10.2)
    })
    return jsonify({"success": True})

@app.route('/scooters/<scooter_id>', methods=['PUT'])
def update_scooter(scooter_id):
    data = request.json
    db.reference(f'/scooters/{scooter_id}').update(data)
    return jsonify({"success": True})

@app.route('/scooters/<scooter_id>', methods=['DELETE'])
def delete_scooter(scooter_id):
    db.reference(f'/scooters/{scooter_id}').delete()
    return jsonify({"success": True})

# --- RENTAL --- #

@app.route('/rent', methods=['POST'])
def rent_scooter():
    data = request.json
    scooter = db.reference(f'/scooters/{data["scooter_id"]}').get()
    if not scooter or not scooter['available']:
        return jsonify({"error": "Scooter not available"}), 400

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

if __name__ == "__main__":
    app.run(debug=True,port=5002)
    import asyncio
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())