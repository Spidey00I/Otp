from flask import Flask, request, jsonify
from flask_cors import CORS
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import random
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Gmail Configuration
GMAIL_USER = "Spidey01yt@gmail.com"
GMAIL_APP_PASSWORD = "pdqm mtbf uchc ynnb"  # App password (spaces removed when using)

# Store OTPs temporarily (in production, use Redis or database)
otp_storage = {}
# Store users (in production, use database)
users_file = 'users.json'

def load_users():
    """Load users from JSON file"""
    if os.path.exists(users_file):
        with open(users_file, 'r') as f:
            return json.load(f)
    return {}

def save_users(users):
    """Save users to JSON file"""
    with open(users_file, 'w') as f:
        json.dump(users, f, indent=2)

def generate_otp():
    """Generate a 6-digit OTP"""
    return str(random.randint(100000, 999999))

def send_email(to_email, subject, body):
    """Send email using Gmail SMTP"""
    try:
        # Create message
        msg = MIMEMultipart()
        msg['From'] = GMAIL_USER
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Attach body
        msg.attach(MIMEText(body, 'html'))
        
        # Send email
        # Remove spaces from app password if present
        app_password = GMAIL_APP_PASSWORD.replace(" ", "")
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(GMAIL_USER, app_password)
        server.send_message(msg)
        server.quit()
        
        return True, "Email sent successfully"
    except Exception as e:
        print(f"Email error: {str(e)}")
        return False, str(e)

@app.route('/send_otp', methods=['POST'])
def send_otp():
    """Send OTP to user's email"""
    try:
        data = request.json
        email = data.get('email')
        username = data.get('username')
        
        if not email:
            return jsonify({'success': False, 'message': 'Email is required'}), 400
        
        # Generate OTP
        otp = generate_otp()
        
        # Store OTP with expiration (5 minutes)
        otp_storage[email] = {
            'otp': otp,
            'expires_at': datetime.now() + timedelta(minutes=5),
            'username': username
        }
        
        # Create HTML email content
        email_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background-color: #f4f4f4;
                    margin: 0;
                    padding: 0;
                }}
                .container {{
                    max-width: 500px;
                    margin: 20px auto;
                    background: white;
                    border-radius: 10px;
                    box-shadow: 0 4px 8px rgba(0,0,0,0.1);
                    overflow: hidden;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px;
                    text-align: center;
                }}
                .content {{
                    padding: 30px;
                    text-align: center;
                }}
                .otp-code {{
                    font-size: 36px;
                    font-weight: bold;
                    color: #667eea;
                    background: #f0f0f0;
                    padding: 15px;
                    border-radius: 8px;
                    letter-spacing: 5px;
                    margin: 20px 0;
                    font-family: monospace;
                }}
                .footer {{
                    background: #f8f9fa;
                    padding: 15px;
                    text-align: center;
                    font-size: 12px;
                    color: #666;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h2>Email Verification</h2>
                </div>
                <div class="content">
                    <p>Hello <strong>{username}</strong>,</p>
                    <p>Thank you for registering! Please use the following OTP to verify your email address:</p>
                    <div class="otp-code">{otp}</div>
                    <p>This OTP is valid for <strong>5 minutes</strong>.</p>
                    <p>If you didn't request this, please ignore this email.</p>
                </div>
                <div class="footer">
                    <p>This is an automated message, please do not reply.</p>
                    <p>&copy; 2026 Nexus Authentication System</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        # Send email
        success, message = send_email(
            email,
            f"Your OTP for Nexus Registration - {otp}",
            email_body
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': f'OTP sent to {email}',
                'otp_preview': otp  # Remove in production, only for testing
            })
        else:
            return jsonify({'success': False, 'message': f'Failed to send email: {message}'}), 500
                
    except Exception as e:
        print(f"Error in send_otp: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/register', methods=['POST'])
def register():
    """Register user with OTP verification"""
    try:
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        otp = data.get('otp')
        
        # Validate input
        if not all([username, email, password, otp]):
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        # Check if OTP exists and is valid
        if email not in otp_storage:
            return jsonify({'success': False, 'message': 'No OTP requested for this email'}), 400
        
        otp_data = otp_storage[email]
        
        # Check if OTP expired
        if datetime.now() > otp_data['expires_at']:
            del otp_storage[email]
            return jsonify({'success': False, 'message': 'OTP has expired. Please request a new one.'}), 400
        
        # Verify OTP
        if otp_data['otp'] != otp:
            return jsonify({'success': False, 'message': 'Invalid OTP. Please try again.'}), 400
        
        # Load existing users
        users = load_users()
        
        # Check if username already exists
        if username in users:
            return jsonify({'success': False, 'message': 'Username already exists'}), 400
        
        # Check if email already registered
        for user_data in users.values():
            if user_data.get('email') == email:
                return jsonify({'success': False, 'message': 'Email already registered'}), 400
        
        # Save user (in production, hash the password!)
        users[username] = {
            'username': username,
            'email': email,
            'password': password,  # WARNING: In production, hash this!
            'registered_at': datetime.now().isoformat()
        }
        save_users(users)
        
        # Clean up OTP
        del otp_storage[email]
        
        return jsonify({
            'success': True,
            'message': 'Registration successful! You can now login.'
        })
        
    except Exception as e:
        print(f"Error in register: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'success': False, 'message': 'Username and password required'}), 400
        
        # Load users
        users = load_users()
        
        # Check credentials
        if username in users and users[username]['password'] == password:
            return jsonify({
                'success': True,
                'message': f'Welcome back, {username}!',
                'user': {
                    'username': username,
                    'email': users[username]['email']
                }
            })
        else:
            return jsonify({'success': False, 'message': 'Invalid username or password'}), 401
            
    except Exception as e:
        print(f"Error in login: {str(e)}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("=" * 50)
    print("Nexus Authentication Server")
    print("=" * 50)
    print(f"Gmail User: {GMAIL_USER}")
    print(f"Server running on: http://localhost:5000")
    print("Endpoints:")
    print("  POST /send_otp  - Send OTP to email")
    print("  POST /register  - Register with OTP verification")
    print("  POST /login     - Login user")
    print("  GET  /health    - Health check")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000)