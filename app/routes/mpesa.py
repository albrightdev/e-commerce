import os
import base64
from datetime import datetime
import requests
from requests.auth import HTTPBasicAuth
from flask import Blueprint, request, jsonify

mpesa_bp = Blueprint('mpesa', __name__)

# --- Safaricom Daraja Sandbox Credentials ---
# Standard public credentials for Daraja testing environment
CONSUMER_KEY = os.getenv('MPESA_CONSUMER_KEY', 'wG7GuY88A6M6K77AwG9X7A8G8G77AzwG')
CONSUMER_SECRET = os.getenv('MPESA_CONSUMER_SECRET', 'A7G7AwG8A7G7AwG8')
BUSINESS_SHORT_CODE = "174379"  # Standard Sandbox Paybill/Till number
PASSKEY = "bfb2a51651d540129365747055c139c4152b86d793a62944a8434cbd08d68018"

# Update this URL string with your active ngrok link during live testing
CALLBACK_URL = "https://your-ngrok-url-here.ngrok-free.app/api/mpesa/callback"

def get_mpesa_access_token():
    """Generates the mandatory OAuth2 access token required to authorize Daraja requests"""
    url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
    try:
        response = requests.get(url, auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET))
        if response.status_code == 200:
            return response.json().get('access_token')
        print(f"[-] Token Error: Status Code {response.status_code}")
        return None
    except Exception as e:
        print(f"[-] Token Exception: {str(e)}")
        return None

@mpesa_bp.route('/stkpush', methods=['POST'])
def initiate_stk_push():
    """Triggers the secure STK Push PIN prompt on the customer's phone"""
    data = request.get_json() or {}
    phone_number = data.get('phoneNumber')  # Format: 2547XXXXXXXX or 2541XXXXXXXX
    amount = data.get('amount')

    if not phone_number or not amount:
        return jsonify({"error": "phoneNumber and amount are required"}), 400

    # 1. Fetch valid bearer token
    access_token = get_mpesa_access_token()
    if not access_token:
        return jsonify({"error": "Failed to authenticate with Safaricom gateway"}), 500

    # 2. Build time-dependent security credentials
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password_string = f"{BUSINESS_SHORT_CODE}{PASSKEY}{timestamp}"
    password = base64.b64encode(password_string.encode()).decode('utf-8')

    # 3. Construct Daraja Payload
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "BusinessShortCode": BUSINESS_SHORT_CODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(float(amount)),  # Ensures amount parses correctly into an integer
        "PartyA": phone_number,
        "PartyB": BUSINESS_SHORT_CODE,
        "PhoneNumber": phone_number,
        "CallbackURL": CALLBACK_URL,
        "AccountReference": "OutfitStore_Order",
        "TransactionDesc": "E-Commerce Goods Payment"
    }

    url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

    try:
        response = requests.post(url, json=payload, headers=headers)
        response_data = response.json()
        return jsonify(response_data), response.status_code
    except Exception as e:
        return jsonify({"error": f"Failed to send request: {str(e)}"}), 500

@mpesa_bp.route('/callback', methods=['POST'])
def mpesa_callback():
    """Endpoint hit asynchronously by Safaricom once the customer responds to the prompt"""
    callback_data = request.get_json()
    
    print("\n======================= MPESA CALLBACK RECEIVED =======================")
    print(callback_data)
    print("========================================================================\n")
    
    try:
        stk_callback = callback_data['Body']['stkCallback']
        result_code = stk_callback.get('ResultCode')
        result_desc = stk_callback.get('ResultDesc')
        merchant_request_id = stk_callback.get('MerchantRequestID')
        checkout_request_id = stk_callback.get('CheckoutRequestID')

        if result_code == 0:
            print(f"[+] Payment SUCCESS for CheckoutID: {checkout_request_id}")
            # Extract specific payment parameters from meta array
            callback_metadata = stk_callback['CallbackMetadata']['Item']
            
            amount = next((item['Value'] for item in callback_metadata if item['Name'] == 'Amount'), None)
            mpesa_receipt_number = next((item['Value'] for item in callback_metadata if item['Name'] == 'MpesaReceiptNumber'), None)
            transaction_date = next((item['Value'] for item in callback_metadata if item['Name'] == 'TransactionDate'), None)
            phone_number = next((item['Value'] for item in callback_metadata if item['Name'] == 'PhoneNumber'), None)

            print(f"Receipt: {mpesa_receipt_number} | Amount: KES {amount} | Phone: {phone_number}")
            # TODO: Add logic here to update order table status to 'Paid' inside database
        else:
            print(f"[-] Payment CANCELLED/FAILED ({result_code}): {result_desc}")
            # TODO: Mark order status as 'Failed' inside database
            
    except KeyError as e:
        print(f"[-] Malformed callback payload: Missing structural key {str(e)}")

    # Safaricom expects a standard JSON acknowledgment response
    return jsonify({"ResultCode": 0, "ResultDesc": "Callback processed successfully"}), 200