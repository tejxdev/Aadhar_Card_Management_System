import csv
import io
import os
import re
import traceback
import uuid
from io import BytesIO

import mysql.connector
from flask import Flask, render_template, request, redirect, session, url_for, send_file
from functools import wraps
from mysql.connector import errors as mysql_errors
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics import renderPDF
from werkzeug.utils import secure_filename
from db_config import get_connection, format_query, is_mysql_enabled, get_db_type

app = Flask(__name__)

def create_tables():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        db_type = get_db_type()
        if db_type == 'sqlite':
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                dob TEXT NOT NULL,
                gender TEXT NOT NULL,
                address TEXT,
                phone TEXT,
                aadhaar_number TEXT UNIQUE NOT NULL,
                photo_path TEXT,
                fingerprint_path TEXT
            )
            """)
        elif db_type == 'postgres':
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                dob DATE NOT NULL,
                gender VARCHAR(10) NOT NULL,
                address TEXT,
                phone VARCHAR(15),
                aadhaar_number VARCHAR(12) UNIQUE NOT NULL,
                photo_path VARCHAR(255),
                fingerprint_path VARCHAR(255)
            )
            """)
        else:  # mysql
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                dob DATE NOT NULL,
                gender VARCHAR(10) NOT NULL,
                address TEXT,
                phone VARCHAR(15),
                aadhaar_number VARCHAR(12) UNIQUE NOT NULL,
                photo_path VARCHAR(255),
                fingerprint_path VARCHAR(255)
            )
            """)
        conn.commit()
        conn.close()
        print(f"[DB] Tables initialized successfully using {db_type}")
    except Exception as e:
        print(f"[DB] Warning: Could not create tables: {e}")
        print("[DB] If using Render, make sure MySQL environment variables are properly configured.")

# Enable debug mode when FLASK_DEBUG=1 (useful for Render troubleshooting)
if os.environ.get("FLASK_DEBUG", "0") == "1":
    app.debug = True

# Secret key should be set via environment in production
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change_this_to_a_strong_secret")

create_tables()

# Upload configuration
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_PHOTO_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
ALLOWED_FINGERPRINT_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Admin credentials (update these values before deploying to production)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


def allowed_file(filename: str, allowed: set) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed


def save_upload(file_storage, allowed_extensions):
    if not file_storage or file_storage.filename == '':
        return None
    filename = secure_filename(file_storage.filename)
    if not allowed_file(filename, allowed_extensions):
        return None
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    destination = os.path.join(UPLOAD_FOLDER, unique_name)
    file_storage.save(destination)
    return f"uploads/{unique_name}"


def normalize_aadhaar(aadhaar: str) -> str:
    """Return only digits from the Aadhaar input."""
    if not aadhaar:
        return ''
    return re.sub(r"\D", "", aadhaar)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


@app.errorhandler(Exception)
def handle_exception(e):
    """Log exceptions and display full traceback so we can see what is failing on Render."""
    trace = traceback.format_exc()
    app.logger.error("Unhandled exception:\n%s", trace)

    # Always show the stack trace so we can diagnose deploy/runtime issues quickly.
    # (Remove or disable once the app runs successfully in production.)
    return f"<pre>{trace}</pre>", 500


@app.route('/login', methods=['GET', 'POST'])
def login():
    if session.get("admin_logged_in"):
        return redirect(url_for('dashboard'))

    next_page = request.args.get('next') or request.form.get('next') or url_for('dashboard')
    error = None

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            return redirect(next_page)
        error = 'Invalid username or password'

    return render_template('login.html', error=error, next_page=next_page)


@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(format_query("SELECT COUNT(*) FROM users"))
    total_users = cursor.fetchone()[0] or 0

    cursor.execute(format_query("SELECT COUNT(*) FROM users WHERE gender = 'Male'"))
    male_users = cursor.fetchone()[0] or 0

    cursor.execute(format_query("SELECT COUNT(*) FROM users WHERE gender = 'Female'"))
    female_users = cursor.fetchone()[0] or 0

    cursor.execute(format_query("SELECT id, name, dob, gender, aadhaar_number FROM users ORDER BY id DESC LIMIT 5"))
    recent_entries = cursor.fetchall()

    conn.close()
    return render_template(
        'dashboard.html',
        total_users=total_users,
        male_users=male_users,
        female_users=female_users,
        recent_entries=recent_entries,
    )


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
@login_required
def index():
    # Search filters (via query parameters)
    name_filter = request.args.get('name', '').strip()
    aadhaar_filter = normalize_aadhaar(request.args.get('aadhaar', '').strip())

    query = "SELECT * FROM users"
    params = []
    conditions = []

    if aadhaar_filter:
        conditions.append("aadhaar_number = %s")
        params.append(aadhaar_filter)
    if name_filter:
        conditions.append("name LIKE %s")
        params.append(f"%{name_filter}%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(format_query(query), tuple(params))
    users = cursor.fetchall()
    conn.close()

    return render_template('index.html', users=users, name_filter=name_filter, aadhaar_filter=aadhaar_filter)

@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_user():
    error = None
    if request.method == 'POST':
        name = request.form['name']
        dob = request.form['dob']
        gender = request.form['gender']
        address = request.form['address']
        phone = request.form['phone']
        aadhaar_raw = request.form['aadhaar']
        aadhaar = normalize_aadhaar(aadhaar_raw)

        if len(aadhaar) != 12:
            error = 'Aadhaar must contain exactly 12 digits (e.g. 1234 5678 9123).'
            return render_template('add_user.html', error=error)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(format_query("SELECT COUNT(*) FROM users WHERE aadhaar_number = %s"), (aadhaar,))
        if cursor.fetchone()[0] > 0:
            conn.close()
            error = 'Aadhaar already exists.'
            return render_template('add_user.html', error=error)

        photo_file = request.files.get('photo')
        fingerprint_file = request.files.get('fingerprint')
        photo_path = save_upload(photo_file, ALLOWED_PHOTO_EXTENSIONS)
        fingerprint_path = save_upload(fingerprint_file, ALLOWED_FINGERPRINT_EXTENSIONS)

        # If a file was provided but could not be saved (invalid file type, etc.), show an error
        if photo_file and photo_file.filename and not photo_path:
            error = f"Invalid photo file. Allowed extensions: {', '.join(sorted(ALLOWED_PHOTO_EXTENSIONS))}."
            return render_template('add_user.html', error=error)

        try:
            cursor.execute(
                format_query("INSERT INTO users (name, dob, gender, address, phone, aadhaar_number, photo_path, fingerprint_path) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"),
                (name, dob, gender, address, phone, aadhaar, photo_path, fingerprint_path),
            )
            conn.commit()
        except mysql_errors.ProgrammingError:
            # Fall back when columns do not exist (older schema)
            cursor.execute(
                format_query("INSERT INTO users (name, dob, gender, address, phone, aadhaar_number) VALUES (%s, %s, %s, %s, %s, %s)"),
                (name, dob, gender, address, phone, aadhaar),
            )
            conn.commit()
        except Exception:
            # Ensure connection is closed on unexpected exceptions
            conn.close()
            raise
        else:
            conn.close()
            return redirect('/')

    return render_template('add_user.html', error=error)

@app.route('/update/<int:id>', methods=['GET', 'POST'])
@login_required
def update_user(id):
    conn = get_connection()
    cursor = conn.cursor()

    # Fetch existing upload paths so we can keep them if not replaced
    existing_photo = None
    existing_fingerprint = None
    try:
        cursor.execute(format_query("SELECT photo_path, fingerprint_path FROM users WHERE id=%s"), (id,))
        existing = cursor.fetchone() or (None, None)
        existing_photo, existing_fingerprint = existing
    except mysql.connector.Error:
        # Older schema without upload columns
        existing_photo = None
        existing_fingerprint = None

    error = None
    if request.method == 'POST':
        name = request.form['name']
        dob = request.form['dob']
        gender = request.form['gender']
        address = request.form['address']
        phone = request.form['phone']
        aadhaar_raw = request.form['aadhaar']
        aadhaar = normalize_aadhaar(aadhaar_raw)

        if len(aadhaar) != 12:
            error = 'Aadhaar must contain exactly 12 digits (e.g. 1234 5678 9123).'
            cursor.execute(format_query("SELECT * FROM users WHERE id=%s"), (id,))
            user = cursor.fetchone()
            conn.close()
            return render_template('update_user.html', user=user, error=error)

        photo_path = save_upload(request.files.get('photo'), ALLOWED_PHOTO_EXTENSIONS) or existing_photo
        fingerprint_path = save_upload(request.files.get('fingerprint'), ALLOWED_FINGERPRINT_EXTENSIONS) or existing_fingerprint

        cursor.execute(format_query("SELECT COUNT(*) FROM users WHERE aadhaar_number = %s AND id != %s"), (aadhaar, id))
        if cursor.fetchone()[0] > 0:
            conn.close()
            error = 'Aadhaar already exists.'
            cursor.execute(format_query("SELECT * FROM users WHERE id=%s"), (id,))
            user = cursor.fetchone()
            return render_template('update_user.html', user=user, error=error)

        try:
            cursor.execute(
                format_query("UPDATE users SET name=%s, dob=%s, gender=%s, address=%s, phone=%s, aadhaar_number=%s, photo_path=%s, fingerprint_path=%s WHERE id=%s"),
                (name, dob, gender, address, phone, aadhaar, photo_path, fingerprint_path, id),
            )
            conn.commit()
            conn.close()
            return redirect('/')
        except mysql_errors.ProgrammingError:
            cursor.execute(
                format_query("UPDATE users SET name=%s, dob=%s, gender=%s, address=%s, phone=%s, aadhaar_number=%s WHERE id=%s"),
                (name, dob, gender, address, phone, aadhaar, id),
            )
            conn.commit()
            conn.close()
            return redirect('/')
        except Exception:
            conn.close()
            raise

    cursor.execute(format_query("SELECT * FROM users WHERE id=%s"), (id,))
    user = cursor.fetchone()
    conn.close()
    return render_template('update_user.html', user=user, error=error)

@app.route('/delete/<int:id>')
@login_required
def delete_user(id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(format_query("DELETE FROM users WHERE id=%s"), (id,))
    conn.commit()
    conn.close()
    return redirect('/')


@app.route('/export/csv')
@login_required
def export_csv():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(format_query("SELECT id, name, dob, gender, address, phone, aadhaar_number FROM users"))
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Name", "DOB", "Gender", "Address", "Phone", "Aadhaar Number"])
    for row in rows:
        writer.writerow(row)

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        download_name='aadhaar_records.csv',
        as_attachment=True,
    )


@app.route('/export/excel')
@login_required
def export_excel():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(format_query("SELECT id, name, dob, gender, address, phone, aadhaar_number FROM users"))
    rows = cursor.fetchall()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Aadhaar Records"

    headers = ["ID", "Name", "DOB", "Gender", "Address", "Phone", "Aadhaar Number"]
    ws.append(headers)

    for row in rows:
        ws.append(row)

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        download_name='aadhaar_records.xlsx',
        as_attachment=True,
    )



@app.route('/download/<int:id>')
@login_required
def download_aadhaar(id):
    conn = get_connection()
    # sqlite cursor() does not support `dictionary=True`, so we use row_factory in db_config
    # and only request dict-style cursor for MySQL.
    if is_mysql_enabled():
        cursor = conn.cursor(dictionary=True)
    else:
        cursor = conn.cursor()

    cursor.execute(format_query("SELECT * FROM users WHERE id=%s"), (id,))
    user = cursor.fetchone()
    conn.close()

    # sqlite3.Row does not implement `.get()`; convert to dict so template code works
    if user is not None and not isinstance(user, dict):
        try:
            user = dict(user)
        except Exception:
            pass

    if not user:
        return "User not found", 404

    # Create PDF in memory using a standard page size so the viewer renders it properly.
    # The Aadhaar card is then drawn centered on the page.
    buffer = BytesIO()
    card_width = 85.6 * mm
    card_height = 53.98 * mm
    page_width, page_height = letter
    from reportlab.pdfgen import canvas as pdf_canvas

    # Create a PDF canvas on a standard letter page so viewers render it reliably.
    c = pdf_canvas.Canvas(buffer, pagesize=letter)

    # Normalize fields for display
    aadhaar_number = str(user.get('aadhaar_number', '') or '')
    name = str(user.get('name', '') or '')
    dob = str(user.get('dob', '') or '')
    gender = str(user.get('gender', '') or '')
    address = str(user.get('address', '') or '')
    phone = str(user.get('phone', '') or '')

    # Photo if exists (drawn on canvas)
    photo_path = user.get('photo_path')
    photo_full_path = None
    if photo_path:
        possible = os.path.join(app.root_path, 'static', photo_path)
        if os.path.exists(possible):
            photo_full_path = possible

    # Helper to draw the card centered on page
    def draw_card(canvas):
        margin = 6 * mm
        card_x = (page_width - card_width) / 2
        card_y = (page_height - card_height) / 2

        # Background
        canvas.setFillColor(colors.white)
        canvas.rect(0, 0, page_width, page_height, fill=1, stroke=0)

        # Outer border
        canvas.setStrokeColor(colors.HexColor('#0B4F6C'))
        canvas.setLineWidth(1.5)
        canvas.roundRect(card_x + margin / 2, card_y + margin / 2, card_width - margin, card_height - margin, 8, stroke=1, fill=0)

        # Header band
        header_height = 11 * mm
        canvas.setFillColor(colors.HexColor('#0B4F6C'))
        canvas.rect(card_x + margin, card_y + card_height - margin - header_height, card_width - 2 * margin, header_height, fill=1, stroke=0)

        # Logo (use real image if available, else fallback to placeholder circle)
        logo_x = card_x + margin + 4 * mm
        logo_y = card_y + card_height - margin - header_height / 2
        logo_path = os.path.join(app.root_path, 'static', 'aadhaar_logo.png')
        if os.path.exists(logo_path):
            logo_w = 8 * mm
            logo_h = 8 * mm
            canvas.drawImage(logo_path, logo_x - logo_w / 2, logo_y - logo_h / 2, logo_w, logo_h, mask='auto')
        else:
            canvas.setFillColor(colors.white)
            canvas.circle(logo_x, logo_y, 3.5 * mm, stroke=0, fill=1)
            canvas.setFillColor(colors.HexColor('#0B4F6C'))
            canvas.setFont('Helvetica-Bold', 5)
            canvas.drawCentredString(logo_x, logo_y - 1.25 * mm, 'UID')

        # Header text
        canvas.setFillColor(colors.white)
        canvas.setFont('Helvetica-Bold', 7)
        canvas.drawString(card_x + margin + 15 * mm, card_y + card_height - margin - 6.5 * mm, 'UNIQUE IDENTIFICATION AUTHORITY OF INDIA')
        canvas.setFont('Helvetica-Bold', 9)
        canvas.drawString(card_x + margin + 15 * mm, card_y + card_height - margin - 10.5 * mm, 'AADHAAR')

        # User photo
        if photo_full_path:
            img_w = 22 * mm
            img_h = 24 * mm
            canvas.drawImage(
                photo_full_path,
                card_x + card_width - margin - img_w,
                card_y + card_height - margin - header_height - img_h + 4 * mm,
                img_w,
                img_h,
                preserveAspectRatio=True,
                mask='auto',
            )

        # Text fields
        text_x = card_x + margin + 2 * mm
        text_y = card_y + card_height - margin - header_height - 4 * mm
        line_height = 6.5 * mm
        canvas.setFillColor(colors.black)
        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y, 'Name:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y, name)

        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y - line_height, 'DOB:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y - line_height, dob)

        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y - 2 * line_height, 'Gender:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y - 2 * line_height, gender)

        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y - 3 * line_height, 'Address:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y - 3 * line_height, address)

        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y - 4 * line_height, 'Phone:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y - 4 * line_height, phone)

        canvas.setFont('Helvetica-Bold', 6.5)
        canvas.drawString(text_x, text_y - 5 * line_height, 'Aadhaar No:')
        canvas.setFont('Helvetica', 6.5)
        canvas.drawString(text_x + 18 * mm, text_y - 5 * line_height, aadhaar_number)

        # QR code
        try:
            qr = QrCodeWidget(aadhaar_number or '000000000000')
            bounds = qr.getBounds()
            qr_size = 22 * mm
            d = Drawing(qr_size, qr_size, transform=[qr_size / (bounds[2] - bounds[0]), 0, 0, qr_size / (bounds[3] - bounds[1]), 0, 0])
            d.add(qr)
            render_x = card_x + card_width - margin - qr_size
            render_y = card_y + margin + 4 * mm
            renderPDF.draw(d, canvas, render_x, render_y)
        except Exception:
            # If QR fails, skip it silently
            pass

    draw_card(c)
    c.showPage()
    c.save()
    buffer.seek(0)

    # Use the user's name for the download filename; ensure it is safe even if missing
    user_name = str(user.get('name') or 'user').strip() or 'user'
    safe_name = user_name.replace(' ', '_')

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Aadhaar_Card_{safe_name}.pdf",
        mimetype='application/pdf',
    )

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=app.debug)