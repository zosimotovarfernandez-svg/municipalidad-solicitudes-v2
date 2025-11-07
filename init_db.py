# init_db.py - crea la base de datos con usuario admin con password 'adminpass'
import sqlite3
from werkzeug.security import generate_password_hash
import os

DB = os.path.join(os.path.dirname(__file__), 'solicitudes.db')

schema = open('schema.sql','r', encoding='utf-8').read()

conn = sqlite3.connect(DB)
c = conn.cursor()
c.executescript(schema)

pw = generate_password_hash('adminpass')
c.execute("INSERT INTO usuarios (name,email,password,is_admin) VALUES (?,?,?,1)",
          ('Administrador','admin@admin.local', pw))
conn.commit()
conn.close()
print('DB inicializada. Usuario admin: admin@admin.local contraseña: adminpass')
