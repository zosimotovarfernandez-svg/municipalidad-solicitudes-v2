from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from functools import wraps
import os

BASE_DIR = os.path.dirname(__file__)
DATABASE = os.path.join(BASE_DIR, 'solicitudes.db')

app = Flask(__name__)
app.secret_key = 'cambio_esta_clave_por_una_segura'  # Cambia esto

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    with app.open_resource('schema.sql') as f:
        db.executescript(f.read().decode('utf8'))
    db.commit()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('is_admin') != 1:
            flash('Acceso no autorizado','danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        db = get_db()
        cur = db.execute('SELECT id FROM usuarios WHERE email = ?', (email,))
        if cur.fetchone():
            flash('Usuario ya registrado','warning')
            return redirect(url_for('register'))
        pw_hash = generate_password_hash(password)
        db.execute('INSERT INTO usuarios (name,email,password,is_admin) VALUES (?,?,?,0)', (name,email,pw_hash))
        db.commit()
        flash('Registro exitoso. Inicia sesión','success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        db = get_db()
        cur = db.execute('SELECT id,name,password,is_admin FROM usuarios WHERE email = ?', (email,))
        user = cur.fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['is_admin'] = user['is_admin']
            flash('Ingreso exitoso','success')
            return redirect(url_for('dashboard'))
        flash('Credenciales inválidas','danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada','info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    if session.get('is_admin')==1:
        cur = db.execute('SELECT * FROM solicitudes ORDER BY created_at DESC')
    else:
        cur = db.execute('SELECT * FROM solicitudes WHERE user_id = ? ORDER BY created_at DESC', (session['user_id'],))
    solicitudes = cur.fetchall()
    return render_template('dashboard.html', solicitudes=solicitudes)

@app.route('/solicitar', methods=['GET','POST'])
@login_required
def solicitar():
    if request.method=='POST':
        topic = request.form['topic'].strip()
        message = request.form['message'].strip()
        db = get_db()
        db.execute('INSERT INTO solicitudes (user_id, topic, message, status) VALUES (?,?,?,?)', (session['user_id'], topic, message, 'Pendiente'))
        db.commit()
        flash('Solicitud enviada','success')
        return redirect(url_for('dashboard'))
    return render_template('solicitar.html')

@app.route('/solicitud/<int:id>')
@login_required
def ver_solicitud(id):
    db = get_db()
    cur = db.execute('SELECT s.*, u.name as user_name FROM solicitudes s JOIN usuarios u ON s.user_id = u.id WHERE s.id = ?', (id,))
    s = cur.fetchone()
    if not s:
        flash('Solicitud no encontrada','warning')
        return redirect(url_for('dashboard'))
    if session.get('is_admin')!=1 and s['user_id'] != session.get('user_id'):
        flash('No autorizado','danger')
        return redirect(url_for('dashboard'))
    return render_template('ver_solicitud.html', s=s)

@app.route('/admin/accion/<int:id>', methods=['POST'])
@admin_required
def admin_accion(id):
    accion = request.form.get('accion')
    comentario = request.form.get('comentario','').strip()
    db = get_db()
    if accion not in ('Aprobado','Rechazado'):
        flash('Acción inválida','warning')
        return redirect(url_for('dashboard'))
    db.execute('UPDATE solicitudes SET status = ?, admin_comment = ? WHERE id = ?', (accion, comentario, id))
    db.commit()
    flash('Acción aplicada','success')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        with app.app_context():
            init_db()
        print('Base de datos creada. Usuario admin: admin@admin.local / contraseña: adminpass')
    app.run(debug=True)
