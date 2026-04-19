import os
import re
import PyPDF2
import docx
import bcrypt
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_resume_screening_system'

# Database Configuration
DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = '1234' # Updated password
DB_NAME = 'resume_screening'

DB_CONFIG = {
    'host': DB_HOST,
    'user': DB_USER,
    'password': DB_PASSWORD,
    'database': DB_NAME
}

# Upload Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    """Automatically create the database and tables if they don't exist on startup."""
    print("Checking and initializing database...")
    try:
        # First connect without database to create it if missing
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()
        
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME};")
        cursor.execute(f"USE {DB_NAME};")

        # Table: users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        ''')

        # Table: resumes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resumes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                filename VARCHAR(255) NOT NULL,
                extracted_text TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        ''')

        # Table: jobs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(100) NOT NULL,
                skills_required TEXT NOT NULL,
                description TEXT
            );
        ''')

        # Insert Default Jobs if jobs table is empty
        cursor.execute("SELECT COUNT(*) FROM jobs;")
        if cursor.fetchone()[0] == 0:
            default_jobs = [
                ('Python Developer', 'python, django, flask, sql, api, git, rest', 'Develop and maintain backend systems using Python.'),
                ('Web Developer', 'html, css, javascript, react, node.js, api', 'Create responsive web applications.'),
                ('Data Analyst', 'python, sql, excel, tableau, statistics, machine learning', 'Analyze data to discover trends and insights.'),
                ('UI/UX Designer', 'figma, adobe xd, wireframing, prototyping, html, css', 'Design intuitive user interfaces and user experiences.'),
                ('Java Developer', 'java, spring boot, sql, hibernate, api', 'Develop robust enterprise applications using Java.')
            ]
            cursor.executemany(
                "INSERT INTO jobs (title, skills_required, description) VALUES (%s, %s, %s)", 
                default_jobs
            )

        # Table: results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS results (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                resume_id INT NOT NULL,
                job_id INT NOT NULL,
                score INT NOT NULL,
                matched_skills TEXT,
                missing_skills TEXT,
                status VARCHAR(50) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
            );
        ''')

        conn.commit()
        cursor.close()
        conn.close()
        print("Database and tables are ready!")
    except mysql.connector.Error as err:
        print(f"Database initialization failed. Is MySQL running? Error: {err}")

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Database Connection Error: {err}")
        return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(filepath):
    text = ""
    try:
        with open(filepath, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    except Exception as e:
        print(f"Error reading PDF: {e}")
    return text

def extract_text_from_docx(filepath):
    text = ""
    try:
        doc = docx.Document(filepath)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX: {e}")
    return text

def extract_text_from_txt(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading TXT: {e}")
    return ""

def process_resume(filepath, filename):
    ext = filename.rsplit('.', 1)[1].lower()
    if ext == 'pdf':
        return extract_text_from_pdf(filepath)
    elif ext == 'docx':
        return extract_text_from_docx(filepath)
    elif ext == 'txt':
        return extract_text_from_txt(filepath)
    return ""

def match_skills(resume_text, required_skills_str):
    resume_text_lower = resume_text.lower()
    resume_words = set(re.findall(r'\b\w+\b', resume_text_lower))
    
    required_skills = [s.strip().lower() for s in required_skills_str.split(',')]
    matched_skills = []
    missing_skills = []
    
    for skill in required_skills:
        if skill in resume_text_lower:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)
            
    score = 0
    if required_skills:
        score = int((len(matched_skills) / len(required_skills)) * 100)
        
    return score, matched_skills, missing_skills

# --- ROUTES ---

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))

        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        conn = get_db_connection()
        
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
                if cursor.fetchone():
                    flash('Email already registered. Please log in.', 'danger')
                    return redirect(url_for('register'))

                cursor.execute('INSERT INTO users (name, email, password) VALUES (%s, %s, %s)', (name, email, hashed_password))
                conn.commit()
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                flash(f'An error occurred: {e}', 'danger')
            finally:
                cursor.close()
                conn.close()
        else:
            flash('Database connection failed! Please make sure MySQL is running.', 'danger')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
            user = cursor.fetchone()
            cursor.close()
            conn.close()

            if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                flash('Login successful!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password.', 'danger')
        else:
            flash('Database connection failed! Please make sure MySQL is running.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    stats = {'total_uploads': 0, 'selected': 0, 'rejected': 0}
    recent_results = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT COUNT(*) as count FROM resumes WHERE user_id = %s', (session['user_id'],))
        stats['total_uploads'] = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM results WHERE user_id = %s AND status = %s', (session['user_id'], 'Selected'))
        stats['selected'] = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM results WHERE user_id = %s AND status = %s', (session['user_id'], 'Rejected'))
        stats['rejected'] = cursor.fetchone()['count']
        
        cursor.execute('''
            SELECT r.*, j.title as job_title 
            FROM results r 
            JOIN jobs j ON r.job_id = j.id 
            WHERE r.user_id = %s 
            ORDER BY r.created_at DESC LIMIT 5
        ''', (session['user_id'],))
        recent_results = cursor.fetchall()
        cursor.close()
        conn.close()
    else:
        flash('Could not load dashboard data because database connection failed.', 'danger')
        
    return render_template('dashboard.html', stats=stats, recent_results=recent_results)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    user = None
    if conn:
        cursor = conn.cursor(dictionary=True)
        
        if request.method == 'POST':
            name = request.form['name']
            new_password = request.form['new_password']
            
            if new_password:
                hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                cursor.execute('UPDATE users SET name = %s, password = %s WHERE id = %s', (name, hashed_password, session['user_id']))
            else:
                cursor.execute('UPDATE users SET name = %s WHERE id = %s', (name, session['user_id']))
                
            conn.commit()
            session['user_name'] = name
            flash('Profile updated successfully!', 'success')
            
        cursor.execute('SELECT id, name, email, created_at FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
    else:
        flash('Could not load profile. Database connection failed.', 'danger')
        
    return render_template('profile.html', user=user)

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    jobs = []
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT id, title FROM jobs')
        jobs = cursor.fetchall()
        cursor.close()
        conn.close()
    else:
        flash('Database connection failed. Cannot fetch jobs.', 'danger')

    if request.method == 'POST':
        job_id = request.form.get('job_id')
        
        if 'resume' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
            
        file = request.files['resume']
        
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            extracted_text = process_resume(filepath, filename)
            
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor(dictionary=True)
                cursor.execute('INSERT INTO resumes (user_id, filename, extracted_text) VALUES (%s, %s, %s)', 
                               (session['user_id'], filename, extracted_text))
                resume_id = cursor.lastrowid
                
                cursor.execute('SELECT skills_required FROM jobs WHERE id = %s', (job_id,))
                job = cursor.fetchone()
                
                if job:
                    required_skills = job['skills_required']
                    score, matched, missing = match_skills(extracted_text, required_skills)
                    status = 'Selected' if score >= 60 else 'Rejected'
                    matched_str = ', '.join(matched)
                    missing_str = ', '.join(missing)
                    
                    cursor.execute('''
                        INSERT INTO results (user_id, resume_id, job_id, score, matched_skills, missing_skills, status) 
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ''', (session['user_id'], resume_id, job_id, score, matched_str, missing_str, status))
                    
                    result_id = cursor.lastrowid
                    conn.commit()
                    cursor.close()
                    conn.close()
                    
                    flash('Resume scanned successfully!', 'success')
                    return redirect(url_for('result', result_id=result_id))
                    
                cursor.close()
                conn.close()
            else:
                flash('Database connection failed while processing resume.', 'danger')

        else:
            flash('Allowed file types are PDF, DOCX, TXT', 'danger')
            return redirect(request.url)
            
    return render_template('upload.html', jobs=jobs)

@app.route('/result/<int:result_id>')
def result(result_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    result_data = None
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('''
            SELECT r.*, j.title as job_title, j.description as job_description, res.filename
            FROM results r
            JOIN jobs j ON r.job_id = j.id
            JOIN resumes res ON r.resume_id = res.id
            WHERE r.id = %s AND r.user_id = %s
        ''', (result_id, session['user_id']))
        result_data = cursor.fetchone()
        cursor.close()
        conn.close()
    else:
        flash('Database connection failed.', 'danger')
        
    if not result_data:
        flash('Result not found.', 'danger')
        return redirect(url_for('dashboard'))
        
    matched = result_data['matched_skills'].split(', ') if result_data['matched_skills'] else []
    missing = result_data['missing_skills'].split(', ') if result_data['missing_skills'] else []
        
    return render_template('result.html', result=result_data, matched=matched, missing=missing)

@app.route('/jobs')
def jobs():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    all_jobs = []
    recommended_jobs = []
    
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT * FROM jobs')
        all_jobs = cursor.fetchall()
        
        cursor.execute('''
            SELECT matched_skills 
            FROM results 
            WHERE user_id = %s 
            ORDER BY created_at DESC LIMIT 1
        ''', (session['user_id'],))
        
        latest_skills_row = cursor.fetchone()
        if latest_skills_row and latest_skills_row['matched_skills']:
            user_skills = set(latest_skills_row['matched_skills'].split(', '))
            for job in all_jobs:
                req_skills = set([s.strip() for s in job['skills_required'].split(',')])
                overlap = len(user_skills.intersection(req_skills))
                if overlap > 0:
                    job['overlap'] = overlap
                    recommended_jobs.append(job)
            
            recommended_jobs.sort(key=lambda x: x['overlap'], reverse=True)
            
        cursor.close()
        conn.close()
    else:
        flash('Database connection failed. Cannot fetch recommendations.', 'danger')
        
    return render_template('jobs.html', all_jobs=all_jobs, recommended_jobs=recommended_jobs)

if __name__ == '__main__':
    # Automatically initialize the database on startup
    init_db()
    # Note: If port 5000 is occupied or fails, you can change it here.
    app.run(debug=True, port=5000)
