"""
Simple test to verify Flask and basic imports work.
"""
print("Testing Flask import...")
from flask import Flask
print("✅ Flask imported")

print("Testing settings import...")
from src.config.settings import settings
print(f"✅ Settings loaded. OpenAI key present: {bool(settings.openai_api_key)}")

print("\nTesting Flask app creation...")
app = Flask(__name__)

@app.route('/')
def index():
    return "Hello from CloserAI!"

@app.route('/test')
def test():
    return {"status": "ok", "message": "API working"}

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 CloserAI Test Server")
    print("="*60)
    print("\n📍 Starting at: http://localhost:5000")
    print("   Test page: http://localhost:5000")
    print("   Test API: http://localhost:5000/test")
    print("\n💡 Press Ctrl+C to stop")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
