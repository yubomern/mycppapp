// Firebase config
const firebaseConfig = {
    apiKey: "AIzaSyDkF-6ywDfq7nieWVweam1AQA4uaNCJmco",
    authDomain: "gpsapp-23781.firebaseapp.com",
    projectId: "gpsapp-23781",
    storageBucket: "gpsapp-23781.firebasestorage.app",
    messagingSenderId: "481679669725",
    appId: "1:481679669725:web:e54894664296fb14e35e34",
    measurementId: "G-1CFLRJGMNF"
};
firebase.initializeApp(firebaseConfig);
const auth = firebase.auth();

function register(){
  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;
  const role = document.getElementById('role').value;

  auth.createUserWithEmailAndPassword(email, password)
    .then(userCred => {
      fetch('/register', {
        method: 'POST',
        headers: { 'Content-Type':'application/json' },
        body: JSON.stringify({email, password, role})
      }).then(res => res.json()).then(data => {
        document.getElementById('msg').innerText = "Registered!";
      });
    }).catch(err => alert(err.message));
}

function login(){
  const email = document.getElementById('email').value;
  const password = document.getElementById('password').value;
  auth.signInWithEmailAndPassword(email, password)
    .then(() => window.location = "/")
    .catch(err => alert(err.message));
}

// --- Scooter CRUD --- //

async function fetchScooters(){
  const res = await fetch('/scooters');
  const scooters = await res.json();
  const container = document.getElementById('scooters');
  container.innerHTML = '';
  for(let id in scooters){
    container.innerHTML += `<p>${id} - Available: ${scooters[id].available} - Price: ${scooters[id].price_per_15min}</p>`;
  }
}

function addScooter(){
  const scooter_id = document.getElementById('scooter_id').value;
  const price = parseInt(document.getElementById('price').value);
  fetch('/scooters', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({scooter_id, price_per_15min: price})
  }).then(fetchScooters);
}
