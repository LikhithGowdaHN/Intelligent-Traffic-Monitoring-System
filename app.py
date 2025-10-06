from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
import NoPlate_scanner as sc
import facerecognition as fr
from flask_sqlalchemy import SQLAlchemy
import re
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Configure SQLite database (store it locally in the project folder)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///localdb.db'  # Local database file
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # To avoid unnecessary overhead
app.config['SECRET_KEY'] = 'your-secret-key'  # Secret key for session
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='user')

# Create the database tables if they don't exist
with app.app_context():
    db.create_all()

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Password'
app.config['MYSQL_DB'] = 'itms'

mysql = MySQL(app)


@app.route('/', methods=['GET', 'POST'])
def Home():
    if 'user_id' not in session:
        return redirect(url_for('login')) 

    if request.method == "POST":
        if "RC" in request.form:
            return render_template('Numberplate_Search.html')
        elif "DL" in request.form:
            return render_template('DrivingLicense_Search.html')

    return render_template('Home.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('admin_dashboard.html')


@app.route('/logout')
def logout():
    # Remove user from the session
    session.pop('user_id', None)
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role 

            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('Home'))
        else:
            return render_template('login.html', error='Invalid credentials.')

    return render_template('login.html')



@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = request.form.get('role', 'user')  # Default to 'user' if not provided

        if password != confirm_password:
            return render_template('register.html', error='Passwords do not match.')

        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return render_template('register.html', error='Username already exists.')

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, password=hashed_password, role=role)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/add_rc', methods=['GET', 'POST'])
def add_rc():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        data = request.form
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO rc (
                Vehicle_Number, Vehicle_Name, Registering_Authority, Person_Name,
                Chassis_no, Engine_no, Vehicle_color, Maker_Name, Model_Name,
                Fuel_type, Vehicle_Class, Insurance_Policy, PUC,
                Insurance_valid_upto, PUC_valid_upto
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data['Vehicle_Number'], data['Vehicle_Name'], data['Registering_Authority'], data['Person_Name'],
            data['Chassis_no'], data['Engine_no'], data['Vehicle_color'], data['Maker_Name'],
            data['Model_Name'], data['Fuel_type'], data['Vehicle_Class'], data['Insurance_Policy'],
            data['PUC'], data['Insurance_valid_upto'], data['PUC_valid_upto']
        ))
        mysql.connection.commit()
        cur.close()
        flash('RC record added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('add_rc.html')

@app.route('/add_dl', methods=['GET', 'POST'])
def add_dl():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        data = request.form
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO dl (
                Name, Status, License_Number, Issue_date, Validity,
                Vehicle_class, License_Authority, License_code, DOB,
                Blood_Gr, Address, Sex
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data['Name'], data['Status'], data['License_Number'], data['Issue_date'],
            data['Validity'], data['Vehicle_class'], data['License_Authority'],
            data['License_code'], data['DOB'], data['Blood_Gr'], data['Address'], data['Sex']
        ))
        mysql.connection.commit()
        cur.close()
        flash('DL record added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('add_dl.html')


@app.route('/scan')
def scan():
    scdata = sc.Scanner()
    print(scdata)

    # Clean scdata by removing all special characters including newlines
    if isinstance(scdata, list):
        # Remove all non-alphanumeric characters from each item
        cleaned_data = [re.sub(r'[^\w]', '', item) for item in scdata]
    else:
        # If it's a single string
        cleaned_data = re.sub(r'[^\w]', '', str(scdata))

    total = 10

    if isinstance(cleaned_data, list):
        if len(cleaned_data) > 10:
            total = len(cleaned_data) - total
            finaldata = cleaned_data[:-total]
        else:
            finaldata = cleaned_data
    else:
        finaldata = cleaned_data  # wrap in list for consistent rendering

    return render_template('Numberplate_Search.html', data1=finaldata)


@app.route('/search', methods=['GET', 'POST'])
def search():
    Num = request.form['number']
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM rc WHERE Vehicle_Number='" + Num + "'")
    fetchdata = cur.fetchall()
    cur.close()
    if not fetchdata:
        flash('FAKE NUMBERPLATE!!!!', 'failure')
        return render_template('Numberplate_Search.html', data="FAKE NUMBERPLATE!!!!")
    else:
        return render_template('RC_Info.html', data=fetchdata)


@app.route('/verified')
def verified():
    return render_template('Numberplate_Search.html')


@app.route('/License_search', methods=['GET', 'POST'])
def License_search():
    L_Num = request.form['L_number']
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM dl WHERE License_Number='" + L_Num + "'")
    fetchdata1 = cur.fetchall()
    cur.close()
    if not fetchdata1:
        return render_template('DrivingLicense_Search.html', datal="Data Not Exists")
    else:
        return render_template('DL_info.html', data=fetchdata1)


@app.route('/DL_info')
def DL_info():
    return render_template('DrivingLicense_Search.html')


@app.route('/Face_scan')
def Face_scan():
    face_id = fr.face_recognize()
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM dl WHERE id='" + str(face_id) + "'")
    fetchdata2 = cur.fetchall()
    cur.close()
    if not fetchdata2:
        return render_template('DrivingLicense_Search.html', dataf=face_id)
    else:
        return render_template('DL_info.html', data=fetchdata2)


@app.route('/Main')
def Main():
    return render_template('Home.html')




if __name__ == '__main__':
    app.run(debug=True)
