import os
import base64
from datetime import datetime
import requests
from requests.auth import HTTPBasicAuth
from flask import Blueprint, request, jsonify

mpesa_bp = Blueprint('mpesa', __name__)

# --- CONFIGURATION (Safaricom Sandbox Credentials) ---
CONSUMER_KEY = os.getenv('MPESA_CONSUMER_KEY', 'your_sandbox_consumer_key')
CONSUMER_SECRET = os.getenv('MPESA_CONSUMER_SECRET', 'your_sandbox_consumer_secret')
BUSINESS_SHORT_CODE = "174379"  # Standard Safaricom Sandbox Lipa Na M-Pesa Shortcode
PASSKEY = "bfb2a51651d540129365747055c139c4152b86d793a62944a8434cbd08d68018"  # Sandbox Passkey
CALLBACK_URL = "https://red-signs-worry.loca.lt.ngrok-free.app/api/mpesa/callback" # Will configure this next

def get_mpesa_token():
    """Fetches the mandatory OAuth Access Token from Safaricom Daraja Gateway"""
    url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    try:
        response = requests.get(url, auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET))
        response_data = response.json()
        return response_data.get('access_token')
    except Exception as e:
        print(f"[-] Token Generation Failed: {str(e)}")
        return None

@mpesa_bp.route('/stkpush', methods=['POST'])
def initiate_stk_push():
    """Triggers the Lipa Na M-Pesa STK Push PIN prompt on the customer phone"""
    data = request.get_json()
    phone_number = data.get('phoneNumber') # Format expected: 2547XXXXXXXX
    amount = data.get('amount')
    
    if not phone_number or not amount:
        return jsonify({"error": "Phone number and Amount are required"}), 400
        
    access_token = get_mpesa_token()
    if not access_token:
        return jsonify({"error": "Failed to authenticate with Safaricom gateway"}), 500

    # Generate timestamp formatted as YYYYMMDDHHmmss
    timestamp = datetime.now().strftime('%Y%m%dd%H%M%S')
    
    # Password = Base64(ShortCode + Passkey + Timestamp)
    password_string = f"{BUSINESS_SHORT_CODE}{PASSKEY}{timestamp}"
    password = base64.b64encode(password_string.encode()).decode('utf-8')
    
    headers = {"Authorization": f"Bearer {access_token}"}
    
    payload = {
        "BusinessShortCode": BUSINESS_SHORT_CODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": BUSINESS_SHORT_CODE,
        "PhoneNumber": phone_number,
        "CallbackURL": CALLBACK_URL,
        "AccountReference": "OutfitStore",
        "TransactionDesc": "Payment for clothing order"
    }
    
    url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        response_data = response.json()
        return jsonify(response_data), response.status_code
    except Exception as e:
        return jsonify({"error": f"STK Push processing failure: {str(e)}"}), 500

@mpesa_bp.route('/callback', methods=['POST'])
def mpesa_callback():
    """Safaricom hits this endpoint asynchronously with final payment results"""
    callback_data = request.get_json()
    print("[+] M-Pesa Callback Receipt Payload Saved:")
    print(callback_data)
    
    # Inside here, you extract the ResultCode. 
    # If ResultCode == 0, the payment succeeded! You update the order row status in your DB.
    
    return jsonify({"ResultCode": 0, "ResultDesc": "Confirmation Accepted Successfully"}), 200