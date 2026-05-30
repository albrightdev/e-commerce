import os
from app import create_app

# Initialize the Flask application using our factory function
app = create_app()

if __name__ == '__main__':
    # Grab the port from environment variables, or default to 5000
    port = int(os.getenv("PORT", 5000))
    
    print(f"\n🚀 Outfit Store Backend API Booting Up...")
    print(f"🔗 Active Endpoints:")
    print(f"   👉 POST http://localhost:{port}/api/auth/register")
    print(f"   👉 POST http://localhost:{port}/api/auth/login\n")
    
    # Run the server on all available network interfaces inside WSL
    app.run(host='0.0.0.0', port=port, debug=True)