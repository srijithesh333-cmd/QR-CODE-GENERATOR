# QRVerse - Smart QR Generation System
**Project Report & Application Implementation**  
**Course:** CGB1121 - Python Programming  
**Author:** MONESH C K (Roll No: 927625BIT058)  
**Supervisor:** Mrs. K. RANI M.E., Assistant Professor / IT  
**Institution:** Department of Information Technology, M. Kumarasamy College of Engineering (Autonomous), Karur  

---

## 🌟 Overview
**QRVerse** is an efficient and smart web application for generating, organizing, and retrieving high-quality QR codes for multiple data formats (URLs, Plain Text, Wi-Fi Networks, Email Addresses, and Phone Numbers). 

It features an intelligent **Exact Match & Records Management Engine** that tracks the total number of QR codes generated and allows users to search any URL or text to instantly retrieve its exact saved QR code without re-generating from scratch.

---

## 🚀 Key Features

### 1. 🔐 Login & Authentication (Module 4.1)
- Modern dark-themed glassmorphism interface matching Figure 5.1 in the project report.
- Protected session authentication (`@login_required`).
- Pre-configured with report credentials:
  - **Username:** `admin`
  - **Password:** `1234`
- Multi-user registration support with secure password hashing (`PBKDF2`).

### 2. 📊 Central Control Dashboard (Module 4.2)
- Real-time statistics:
  - **Total QR Codes Generated**
  - **Last Generated Type** (URL, Text, WiFi, Email, Phone)
  - **Category Breakdown**
- **Smart Exact QR Lookup Box:** Quick input field that retrieves the exact QR code thumbnail, details, and download link for any URL or text.
- Recent creations table with instant modal preview and download buttons.

### 3. ⚡ Multi-Format QR Generator (Module 4.3)
- Contextual input fields:
  - **🌐 URL:** Validates web addresses and automatically ensures `https://` protocol.
  - **📝 Plain Text:** Encodes any string, note, code, or data.
  - **📶 Wi-Fi:** Encodes standard `WIFI:T:WPA;S:...;P:...;;` syntax for 1-tap phone camera Wi-Fi connection.
  - **✉️ Email:** Supports recipient, custom subject, and body (`mailto:...`).
  - **📞 Phone:** Formats telephone links (`tel:...`).
- Color customization: Custom Foreground (Fill) and Background color pickers.
- High error correction (Level M / H) ensuring scanability.

### 4. 👁️ Interactive Live Preview (Module 4.4)
- **Idle State:** Circular radar pulse indicator with prompt *"Enter data to begin"*.
- **Transmitting State:** Real-time client-side rendering with instant visual feedback as the user types.
- **Smart Notification:** Pops up an instant notification if an exact match already exists in the database.

### 5. 🗄️ Smart Records & Exact QR Retrieval
- Backed by an automated SQLite database (`qrverse.db`).
- Search any text or URL to immediately retrieve its exact QR code.
- Filter records by type (`URL`, `Text`, `WiFi`, `Email`, `Phone`).
- One-click high-resolution PNG download and SVG export.
- Export all records to JSON.

---

## 🛠️ Technology Stack
- **Backend:** Python 3.14 + Flask 3.1
- **QR Code Engine:** `qrcode` library + Pillow (PIL)
- **Database:** SQLite3
- **Frontend:** HTML5, CSS3 (Glassmorphism & animations), JavaScript (ES6) + `qrcode.min.js`
- **Validation & Computer Vision:** OpenCV (`cv2.QRCodeDetector`) verified

---

## 🏃 Quick Start Guide

1. Open a terminal / command prompt in this directory:
   ```bash
   cd "c:\Users\monesh\OneDrive\Desktop\QRVerse_Project"
   ```

2. Run the application:
   ```bash
   python app.py
   ```

3. Open your browser and navigate to:
   ```
   http://127.0.0.1:5000
   ```

4. Sign in with:
   - **Username:** `admin`
   - **Password:** `1234`
