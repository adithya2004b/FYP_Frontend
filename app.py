import os
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
import mysql.connector
import bcrypt
from functools import wraps
from dotenv import load_dotenv
from flask_mail import Mail, Message


load_dotenv()

app = Flask(__name__, static_folder='static', template_folder='templates')
# ================= MAIL CONFIG =================

app.config['MAIL_SERVER'] = os.getenv("MAIL_SERVER")
app.config['MAIL_PORT'] = int(os.getenv("MAIL_PORT"))
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.getenv("MAIL_USERNAME")
app.config['MAIL_PASSWORD'] = os.getenv("MAIL_PASSWORD")
app.config['MAIL_DEFAULT_SENDER'] = os.getenv("MAIL_DEFAULT_SENDER")

mail = Mail(app)

app.secret_key = os.environ.get('SESSION_SECRET')
CORS(app, supports_credentials=True)


# ================= DB CONNECTION =================

def get_db_connection():
    return mysql.connector.connect(
        host="127.0.0.1",   # FORCE TCP
        user=os.environ.get('DB_USER'),
        password=os.environ.get('DB_PASSWORD'),
        database=os.environ.get('DB_NAME'),
        port=3306,          # Default MySQL port
        auth_plugin='mysql_native_password'
    )



# ================= INIT DATABASE =================

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(255) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT,
            file_name VARCHAR(255) NOT NULL,
            status VARCHAR(50) NOT NULL,
            threat_level VARCHAR(50),
            details TEXT,
            scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    cur.close()
    conn.close()


# ================= LOGIN REQUIRED =================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'message': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated


# ================= ROUTES =================

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/auth')
def auth():
    return render_template('auth.html')


@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth'))
    return render_template('dashboard.html')


# ================= REGISTER =================

@app.route('/api/register', methods=['POST'])
def register():

    data = request.get_json()

    username = data.get('username','').strip()
    email = data.get('email','').strip()
    password = data.get('password','')

    if not username or not email or not password:
        return jsonify({'message':'All fields required'}),400

    if len(password) < 6:
        return jsonify({'message':'Password too short'}),400

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)

        # Check duplicate
        cur.execute("""
            SELECT id FROM users 
            WHERE username=%s OR email=%s
        """,(username,email))

        if cur.fetchone():
            return jsonify({'message':'User already exists'}),400


        # Insert
        cur.execute("""
            INSERT INTO users (username,email,password)
            VALUES (%s,%s,%s)
        """,(username,email,hashed))

        conn.commit()


        cur.execute("""
            SELECT id,username,email FROM users
            WHERE username=%s
        """,(username,))

        user = cur.fetchone()


        session['user_id'] = user['id']
        session['username'] = user['username']


        return jsonify(user),201


    except Exception as e:
        return jsonify({'message':str(e)}),500

    finally:
        cur.close()
        conn.close()


# ================= LOGIN =================

@app.route('/api/login', methods=['POST'])
def login():

    data = request.get_json()

    username = data.get('username','').strip()
    password = data.get('password','')


    if not username or not password:
        return jsonify({'message':'Missing fields'}),400


    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)


        cur.execute("""
            SELECT * FROM users WHERE username=%s
        """,(username,))

        user = cur.fetchone()


        if not user:
            return jsonify({'message':'Invalid credentials'}),401


        if not bcrypt.checkpw(password.encode(), user['password'].encode()):
            return jsonify({'message':'Invalid credentials'}),401


        session['user_id'] = user['id']
        session['username'] = user['username']


        return jsonify(user),200


    except Exception as e:
        return jsonify({'message':str(e)}),500

    finally:
        cur.close()
        conn.close()


# ================= LOGOUT =================

@app.route('/api/logout', methods=['POST'])
def logout():

    session.clear()
    return jsonify({'message':'Logged out'}),200


# ================= CURRENT USER =================

@app.route('/api/user')
@login_required
def get_user():

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)


        cur.execute("""
            SELECT id,username,email,created_at
            FROM users WHERE id=%s
        """,(session['user_id'],))

        user = cur.fetchone()


        return jsonify(user),200


    except Exception as e:
        return jsonify({'message':str(e)}),500

    finally:
        cur.close()
        conn.close()


# ================= GET SCANS =================

@app.route('/api/scans')
@login_required
def get_scans():

    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)


        cur.execute("""
            SELECT * FROM scans
            WHERE user_id=%s
            ORDER BY scanned_at DESC
        """,(session['user_id'],))

        scans = cur.fetchall()


        return jsonify(scans),200


    except Exception as e:
        return jsonify({'message':str(e)}),500

    finally:
        cur.close()
        conn.close()


# ================= CREATE SCAN =================

@app.route('/api/scans', methods=['POST'])
@login_required
def create_scan():

    data = request.get_json()


    file_name = data.get('file_name','')
    status = data.get('status','pending')
    threat = data.get('threat_level','unknown')
    details = data.get('details','')


    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)


        cur.execute("""
            INSERT INTO scans
            (user_id,file_name,status,threat_level,details)
            VALUES (%s,%s,%s,%s,%s)
        """,(session['user_id'],file_name,status,threat,details))


        conn.commit()


        return jsonify({'message':'Scan saved'}),201


    except Exception as e:
        return jsonify({'message':str(e)}),500

    finally:
        cur.close()
        conn.close()

# ================= CONTACT FORM =================

@app.route('/api/contact', methods=['POST'])
def contact():

    data = request.get_json()

    name = data.get('name')
    email = data.get('email')
    message = data.get('message')

    if not name or not email or not message:
        return jsonify({'message': 'All fields required'}), 400


    try:
        # Save to DB
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO contact_messages (name,email,message)
            VALUES (%s,%s,%s)
        """,(name,email,message))

        conn.commit()


        # Send Email
        msg = Message(
            subject="New Contact Message - Malware System",
            recipients=[os.getenv("ADMIN_EMAIL")]
        )

        msg.body = f"""
        New Contact Message

        Name: {name}
        Email: {email}

        Message:
        {message}
        """

        mail.send(msg)


        return jsonify({'message':'Message sent successfully'}),200


    except Exception as e:
        return jsonify({'message':str(e)}),500


    finally:
        cur.close()
        conn.close()


# ================= RUN =================

if __name__ == '__main__':

    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
