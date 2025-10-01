# 🥤 Coca-Cola Vending Machine

A modern web-based vending machine application with SMS verification for Indian phone numbers.

## 🚀 Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```bash
   python3 app.py
   ```

3. **Open in browser:**
   ```
   http://localhost:8080
   ```

## ✨ Features

- 🛒 **Product Selection**: Choose from various Coca-Cola beverages
- 💰 **Payment Methods**: Cash and Card payments
- 📱 **SMS Verification**: OTP verification for card payments
- 🇮🇳 **Indian Support**: Optimized for Indian phone numbers
- 📊 **Admin Dashboard**: Sales tracking and inventory management
- 🔄 **Multiple Purchases**: Unlimited transactions

## 📱 SMS Setup

### For Indian Numbers (Recommended)
```bash
python3 scripts/setup_indian_sms.py
```

### For International Numbers
```bash
python3 scripts/setup_twilio.py
```

## 📁 Project Structure

```
CocaColaVendingMachine/
├── app.py                          # Main Flask application
├── coca_cola_vending_machine.py    # Vending machine logic
├── sms_service_india.py            # Indian SMS service (MSG91)
├── sms_service.py                  # International SMS service (Twilio)
├── requirements.txt                # Python dependencies
├── run_web_app.sh                  # Startup script
├── templates/
│   └── index.html                  # Web interface
├── static/
│   └── images/                     # Static assets
├── docs/
│   ├── INDIAN_SMS_SETUP.md         # Indian SMS setup guide
│   ├── TWILIO_SETUP.md             # Twilio setup guide
│   └── SMS_SETUP.md                # General SMS setup
└── scripts/
    ├── setup_indian_sms.py         # Indian SMS configuration
    ├── setup_twilio.py             # Twilio configuration
    └── test_sms.py                 # SMS testing script
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file with your SMS service credentials:

**For MSG91 (India):**
```env
MSG91_API_KEY=your_api_key_here
MSG91_SENDER_ID=COCACOLA
MSG91_ROUTE=4
```

**For Twilio (International):**
```env
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1234567890
```

## 🧪 Testing

Test SMS functionality:
```bash
python3 scripts/test_sms.py
```

## 📞 API Endpoints

- `GET /` - Main web interface
- `GET /api/products` - List all products
- `POST /api/payment/initiate` - Start payment process
- `POST /api/payment/verify` - Verify OTP
- `POST /api/dispense` - Dispense product
- `GET /api/sales` - Sales dashboard

## 🎯 Supported Phone Formats

- **Indian**: `9876543210`, `+919876543210`
- **International**: `+1234567890`, `1234567890`

## 🛠️ Requirements

- Python 3.7+
- Flask 2.3.3
- Flask-CORS 4.0.0
- Twilio 8.10.0 (for international)
- python-dotenv 1.0.0

## 📄 License

This project is for educational purposes.

---

**🎉 Enjoy your Coca-Cola Vending Machine!**
