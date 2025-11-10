import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import socket
from dotenv import load_dotenv
import os
# Your credentials
load_dotenv()
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD") # 16-char app password
TO_EMAIL = input("Enter email:")

# Test different configurations
configs = [
    {"host": "smtp.gmail.com", "port": 587, "method": "TLS"},
    {"host": "smtp.gmail.com", "port": 465, "method": "SSL"},
    {"host": "smtp.gmail.com", "port": 25, "method": "Plain"},
]

print("🔍 Testing SMTP configurations...\n")

for i, config in enumerate(configs, 1):
    print(f"Test {i}: {config['host']}:{config['port']} ({config['method']})")
    
    try:
        # Test connection first
        print(f"  → Testing connection...")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex((config['host'], config['port']))
        sock.close()
        
        if result != 0:
            print(f"  ❌ Cannot connect to {config['host']}:{config['port']}")
            print(f"     Port {config['port']} may be blocked by firewall/antivirus\n")
            continue
        
        print(f"  ✓ Connection successful")
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = TO_EMAIL
        msg['Subject'] = f"Test Email from CloserAI (Port {config['port']})"
        msg.attach(MIMEText(f"This is a test using {config['method']} on port {config['port']}", 'plain'))
        
        # Try to send
        print(f"  → Attempting to send email...")
        
        if config['port'] == 465:
            # SSL connection
            server = smtplib.SMTP_SSL(config['host'], config['port'], timeout=10)
        else:
            # TLS or plain connection
            server = smtplib.SMTP(config['host'], config['port'], timeout=10)
            if config['port'] == 587:
                server.starttls()
        
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_USER, TO_EMAIL, msg.as_string())
        server.quit()
        
        print(f"  ✅ Email sent successfully using port {config['port']}!\n")
        print(f"🎉 SUCCESS! Use these settings:")
        print(f"   SMTP_HOST={config['host']}")
        print(f"   SMTP_PORT={config['port']}")
        break
        
    except smtplib.SMTPAuthenticationError as e:
        print(f"  ❌ Authentication failed: {str(e)}")
        print(f"     Check your email and app password\n")
    except socket.timeout:
        print(f"  ❌ Connection timed out")
        print(f"     Port {config['port']} may be blocked\n")
    except ConnectionRefusedError:
        print(f"  ❌ Connection refused")
        print(f"     Port {config['port']} is blocked by firewall\n")
    except Exception as e:
        print(f"  ❌ Error: {str(e)}\n")

print("\n" + "="*60)
print("TROUBLESHOOTING TIPS:")
print("="*60)
print("1. Check Windows Firewall:")
print("   - Open Windows Defender Firewall")
print("   - Allow Python through firewall")
print()
print("2. Check Antivirus:")
print("   - Temporarily disable antivirus")
print("   - Add Python to antivirus exceptions")
print()
print("3. Try VPN/Different Network:")
print("   - Your ISP might block SMTP ports")
print("   - Try mobile hotspot or different WiFi")
print()
print("4. Alternative: Use SendGrid (free tier):")
print("   - Sign up at https://sendgrid.com/")
print("   - Get API key (easier than SMTP)")
print("="*60)