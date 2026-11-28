import os
import time
import hashlib
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash, send_file
import qrcode
from qrcode.constants import ERROR_CORRECT_M, ERROR_CORRECT_H

import database as db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
QR_STORAGE_DIR = os.path.join(STATIC_DIR, "qrcodes")
os.makedirs(QR_STORAGE_DIR, exist_ok=True)

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)
app.secret_key = "qrverse_super_secret_key_college_project_2026"

# Initialize DB on boot
db.init_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("signin"))
        return f(*args, **kwargs)
    return decorated_function

def format_payload(qr_type, form_data):
    """
    Formats the raw user input into standard scannable QR payloads
    based on the QRVerse specification.
    """
    qr_type = qr_type.lower()
    raw_content = ""
    payload = ""
    
    if qr_type == "url":
        url = form_data.get("url", "").strip() or form_data.get("data", "").strip()
        raw_content = url
        if url and not (url.startswith("http://") or url.startswith("https://")):
            payload = "https://" + url
        else:
            payload = url
            
    elif qr_type == "text":
        text = form_data.get("text", "").strip() or form_data.get("data", "").strip()
        raw_content = text
        payload = text
        
    elif qr_type == "wifi":
        ssid = form_data.get("ssid", "").strip()
        password = form_data.get("wifi_password", "").strip()
        security = form_data.get("wifi_security", "WPA").strip()
        raw_content = f"WiFi: {ssid}"
        # Standard WiFi QR Format: WIFI:T:WPA;S:MySSID;P:MyPassword;;
        if security == "nopass":
            payload = f"WIFI:T:nopass;S:{ssid};;"
        else:
            payload = f"WIFI:T:{security};S:{ssid};P:{password};;"
            
    elif qr_type == "email":
        email = form_data.get("email", "").strip()
        subject = form_data.get("email_subject", "").strip()
        body = form_data.get("email_body", "").strip()
        raw_content = email
        if subject or body:
            from urllib.parse import quote
            payload = f"mailto:{email}?subject={quote(subject)}&body={quote(body)}"
        else:
            payload = f"mailto:{email}"
            
    elif qr_type == "phone":
        phone = form_data.get("phone", "").strip() or form_data.get("data", "").strip()
        raw_content = phone
        payload = f"tel:{phone}"
        
    else:
        raw_content = form_data.get("data", "").strip()
        payload = raw_content

    return raw_content, payload

def generate_qr_image(payload, fill_color="black", back_color="white"):
    """
    Generates exact QR image and saves with unique hash filename.
    """
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color=fill_color, back_color=back_color)
    
    # Generate unique filename based on hash and timestamp
    hash_digest = hashlib.md5(f"{payload}_{fill_color}_{back_color}".encode('utf-8')).hexdigest()[:8]
    filename = f"qr_{int(time.time())}_{hash_digest}.png"
    filepath = os.path.join(QR_STORAGE_DIR, filename)
    img.save(filepath)
    
    # Also save to static/qr.png for fallback / backward compatibility
    try:
        img.save(os.path.join(STATIC_DIR, "qr.png"))
    except Exception:
        pass
        
    return filename

# ==========================================
# AUTHENTICATION ROUTES
# ==========================================
@app.route("/", methods=["GET"])
def index():
    if "user" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("signin"))

@app.route("/login", methods=["GET", "POST"])
def signin():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        
        if db.authenticate_user(username, password):
            session["user"] = username
            flash(f"Welcome back, {username}!", "success")
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password. (Hint: admin / 1234)"
            
    return render_template("login.html", error=error)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()
        
        if password != confirm_password:
            error = "Passwords do not match."
        else:
            success, msg = db.register_user(username, password)
            if success:
                session["user"] = username
                flash("Account created successfully! Welcome to QRVerse.", "success")
                return redirect(url_for("dashboard"))
            else:
                error = msg
                
    return render_template("login.html", error=error, is_register=True)

@app.route("/logout")
def logout():
    session.pop("user", None)
    flash("You have been signed out.", "info")
    return redirect(url_for("signin"))

# ==========================================
# DASHBOARD ROUTE
# ==========================================
@app.route("/dashboard")
@login_required
def dashboard():
    stats = db.get_stats(session.get("user"))
    return render_template(
        "dashboard.html",
        user=session.get("user"),
        stats=stats
    )

# ==========================================
# QR GENERATOR ROUTE
# ==========================================
@app.route("/generator", methods=["GET", "POST"])
@login_required
def generator():
    generated_record = None
    exact_match = None
    
    if request.method == "POST":
        qr_type = request.form.get("qr_type", "url")
        fill_color = request.form.get("fill_color", "#000000") or "#000000"
        back_color = request.form.get("back_color", "#ffffff") or "#ffffff"
        
        raw_content, payload = format_payload(qr_type, request.form)
        
        if payload.strip():
            # Check for existing exact match
            existing = db.find_exact_qr(raw_content, session.get("user"))
            
            # Generate new image
            filename = generate_qr_image(payload, fill_color, back_color)
            
            # Save record
            record_id = db.save_qr_record(
                username=session.get("user"),
                qr_type=qr_type,
                raw_content=raw_content,
                payload=payload,
                fill_color=fill_color,
                back_color=back_color,
                filename=filename
            )
            
            generated_record = {
                "id": record_id,
                "qr_type": qr_type,
                "raw_content": raw_content,
                "payload": payload,
                "filename": filename,
                "fill_color": fill_color,
                "back_color": back_color,
                "created_at": "Just now"
            }
            exact_match = existing
            
    stats = db.get_stats(session.get("user"))
    return render_template(
        "generator.html",
        user=session.get("user"),
        generated=generated_record,
        exact_match=exact_match,
        stats=stats
    )

# ==========================================
# RECORDS & EXACT LOOKUP ROUTE
# ==========================================
@app.route("/records")
@login_required
def records():
    search_query = request.args.get("q", "").strip()
    filter_type = request.args.get("type", "all").strip()
    
    # Exact lookup check if user entered a specific string
    exact_match = None
    if search_query:
        exact_match = db.find_exact_qr(search_query, session.get("user"))
        
    records_list = db.search_qr_records(
        query=search_query,
        qr_type=filter_type,
        username=session.get("user")
    )
    
    stats = db.get_stats(session.get("user"))
    return render_template(
        "records.html",
        user=session.get("user"),
        records=records_list,
        stats=stats,
        search_query=search_query,
        filter_type=filter_type,
        exact_match=exact_match
    )

# ==========================================
# ABOUT & SUPPORT ROUTES
# ==========================================
@app.route("/about")
def about():
    return render_template("about.html", user=session.get("user"))

@app.route("/support", methods=["GET", "POST"])
def support():
    message_sent = False
    if request.method == "POST":
        message_sent = True
    return render_template("support.html", user=session.get("user"), message_sent=message_sent)

# ==========================================
# REST / JSON API ENDPOINTS FOR DYNAMIC UI
# ==========================================
@app.route("/api/generate", methods=["POST"])
@login_required
def api_generate():
    try:
        data = request.get_json(force=True) if request.is_json else request.form
        qr_type = data.get("qr_type", "url")
        fill_color = data.get("fill_color", "#000000") or "#000000"
        back_color = data.get("back_color", "#ffffff") or "#ffffff"
        
        raw_content, payload = format_payload(qr_type, data)
        
        if not payload.strip():
            return jsonify({"success": False, "error": "Input content cannot be empty"}), 400
            
        # Check if an exact QR code was already created previously
        exact_record = db.find_exact_qr(raw_content, session.get("user"))
        
        # Generate image
        filename = generate_qr_image(payload, fill_color, back_color)
        
        # Save to database
        record_id = db.save_qr_record(
            username=session.get("user"),
            qr_type=qr_type,
            raw_content=raw_content,
            payload=payload,
            fill_color=fill_color,
            back_color=back_color,
            filename=filename
        )
        
        # Get updated statistics
        stats = db.get_stats(session.get("user"))
        
        return jsonify({
            "success": True,
            "record": {
                "id": record_id,
                "qr_type": qr_type,
                "raw_content": raw_content,
                "payload": payload,
                "filename": filename,
                "image_url": url_for("static", filename=f"qrcodes/{filename}"),
                "fill_color": fill_color,
                "back_color": back_color,
            },
            "exact_match_previous": exact_record,
            "stats": stats
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/lookup", methods=["GET"])
@login_required
def api_lookup():
    """
    Smart Lookup API: Instantly returns the exact QR code record
    for any URL or text passed in query parameter 'q'.
    """
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"found": False, "message": "No query provided"})
        
    exact_match = db.find_exact_qr(query, session.get("user"))
    if exact_match:
        exact_match["image_url"] = url_for("static", filename=f"qrcodes/{exact_match['filename']}")
        return jsonify({"found": True, "record": exact_match})
    return jsonify({"found": False, "message": "No exact match found"})

@app.route("/api/delete/<int:qr_id>", methods=["POST", "DELETE"])
@login_required
def api_delete(qr_id):
    deleted = db.delete_qr_record(qr_id, session.get("user"))
    if deleted:
        stats = db.get_stats(session.get("user"))
        return jsonify({"success": True, "message": "QR Record deleted", "stats": stats})
    return jsonify({"success": False, "message": "Record not found or unauthorized"}), 404

if __name__ == "__main__":
    print("Starting QRVerse on http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
