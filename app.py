from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'osama_secret_key_2026' # مفتاح تشفير الجلسات

# إعدادات رفع الملفات
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'mov'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# الرمز الخاص بالدخول للوحة التحكم
SECRET_ADMIN_CODE = "1234" # يمكنك تغيير هذا الرمز إلى ما تريد

# إنشاء قاعدة البيانات والجداول إذا لم تكن موجودة
def init_db():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            file_path TEXT,
            file_type TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# الصفحة الرئيسية (عرض المنشورات والمقالات)
@app.route('/')
def index():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM posts ORDER BY created_at DESC')
    posts = cursor.fetchall()
    conn.close()
    return render_template('index.html', posts=posts)

# صفحة تسجيل الدخول للوحة التحكم بالرمز السري
@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        code = request.form.get('admin_code')
        if code == SECRET_ADMIN_CODE:
            session['is_admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('الرمز السري غير صحيح!')
    return render_template('login.html')

# لوحة التحكم (إضافة، تعديل، حذف)
@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM posts ORDER BY created_at DESC')
    posts = cursor.fetchall()
    conn.close()
    return render_template('dashboard.html', posts=posts)

# إضافة منشور جديد
@app.route('/admin/post/add', methods=['POST'])
def add_post():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
        
    title = request.form.get('title')
    content = request.form.get('content')
    file = request.files.get('file')
    
    file_path = None
    file_type = None
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        file_path = f'uploads/{filename}'
        
        ext = filename.rsplit('.', 1)[1].lower()
        file_type = 'video' if ext in ['mp4', 'mov'] else 'image'

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO posts (title, content, file_path, file_type) VALUES (?, ?, ?, ?)',
                   (title, content, file_path, file_type))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

# حذف منشور
@app.route('/admin/post/delete/<int:post_id>')
def delete_post(post_id):
    if not session.get('is_admin'):
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    # جلب مسار الملف لحذفه من السيرفر أيضاً إذا وُجد
    cursor.execute('SELECT file_path FROM posts WHERE id = ?', (post_id,))
    post = cursor.fetchone()
    if post and post[0]:
        try:
            os.remove(os.path.join('static', post[0]))
        except:
            pass
            
    cursor.execute('DELETE FROM posts WHERE id = ?', (post_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_dashboard'))

# تسجيل الخروج
@app.route('/admin/logout')
def logout():
    session.pop('is_admin', None)
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
