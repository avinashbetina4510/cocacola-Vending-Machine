"""
Indian SMS Service Module for Coca-Cola Vending Machine
Handles OTP delivery via SMS using MSG91 service (India-specific)
"""

import os
import time
import requests
from typing import Optional, Tuple
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class IndianSMSService:
    """SMS service for sending OTP messages via MSG91 (India-specific)"""
    
    def __init__(self):
        """Initialize SMS service with MSG91 credentials"""
        self.api_key = os.getenv('MSG91_API_KEY')
        self.sender_id = os.getenv('MSG91_SENDER_ID', 'COCACOLA')
        self.route = os.getenv('MSG91_ROUTE', '4')  # 4 = Transactional SMS
        
        # Check if credentials are available
        self.is_configured = bool(self.api_key)
        
        if self.is_configured:
            print("✅ Indian SMS Service initialized with MSG91")
        else:
            print("⚠️  Indian SMS Service running in simulation mode (missing MSG91 credentials)")
    
    def send_otp_sms(self, mobile_number: str, verification_code: str, product_name: str) -> Tuple[bool, str]:
        """
        Send OTP verification code via SMS using MSG91
        
        Args:
            mobile_number: Phone number to send SMS to
            verification_code: 6-digit verification code
            product_name: Name of the product being purchased
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        # Clean and format mobile number for India
        cleaned_number = self._clean_phone_number(mobile_number)
        
        if not cleaned_number:
            return False, "Invalid phone number format"
        
        # Create SMS message
        message_body = self._create_otp_message(verification_code, product_name)
        
        if self.is_configured:
            return self._send_real_sms(cleaned_number, message_body)
        else:
            return self._simulate_sms(cleaned_number, message_body, verification_code, product_name)
    
    def _clean_phone_number(self, phone_number: str) -> Optional[str]:
        """Clean and validate Indian phone number format"""
        if not phone_number:
            return None
        
        # Remove all non-digit characters
        cleaned = ''.join(filter(str.isdigit, phone_number))
        
        # Handle different Indian number formats
        if len(cleaned) == 10:
            # Indian number without country code
            return f"91{cleaned}"
        elif len(cleaned) == 12 and cleaned.startswith('91'):
            # Indian number with country code
            return cleaned
        elif len(cleaned) == 11 and cleaned.startswith('0'):
            # Indian number with leading 0
            return f"91{cleaned[1:]}"
        else:
            return None
    
    def _create_otp_message(self, verification_code: str, product_name: str) -> str:
        """Create the OTP message content for Indian users"""
        return f"Your Coca-Cola verification code is {verification_code}. Valid for 5 minutes. Do not share with anyone. - {self.sender_id}"
    
    def _send_real_sms(self, phone_number: str, message_body: str) -> Tuple[bool, str]:
        """Send real SMS via MSG91 API"""
        try:
            # MSG91 API endpoint
            url = "https://api.msg91.com/api/v5/flow/"
            
            # Prepare headers
            headers = {
                'authkey': self.api_key,
                'Content-Type': 'application/json'
            }
            
            # Prepare data for MSG91
            data = {
                "flow_id": "your_flow_id",  # You need to create a flow in MSG91
                "sender": self.sender_id,
                "mobiles": phone_number,
                "otp": message_body.split()[-1] if "verification code is" in message_body else verification_code
            }
            
            # For simple SMS (not flow-based)
            simple_url = "https://api.msg91.com/api/sendhttp.php"
            params = {
                'authkey': self.api_key,
                'mobiles': phone_number,
                'message': message_body,
                'sender': self.sender_id,
                'route': self.route,
                'country': '91'
            }
            
            response = requests.get(simple_url, params=params, timeout=10)
            
            if response.status_code == 200:
                result = response.text
                if result.isdigit() and len(result) > 10:  # MSG91 returns message ID
                    print(f"✅ SMS sent successfully to {phone_number}")
                    print(f"📱 Message ID: {result}")
                    return True, f"SMS sent successfully to {phone_number}"
                else:
                    print(f"❌ MSG91 API error: {result}")
                    return False, f"MSG91 API error: {result}"
            else:
                print(f"❌ HTTP error: {response.status_code}")
                return False, f"HTTP error: {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            error_msg = f"Network error sending SMS: {str(e)}"
            print(f"❌ {error_msg}")
            return False, error_msg
            
        except Exception as e:
            error_msg = f"Unexpected error sending SMS: {str(e)}"
            print(f"❌ {error_msg}")
            return False, error_msg
    
    def _simulate_sms(self, phone_number: str, message_body: str, verification_code: str, product_name: str) -> Tuple[bool, str]:
        """Simulate SMS sending (fallback when MSG91 not configured)"""
        print("\n" + "="*70)
        print("📱 INDIAN SMS NOTIFICATION SIMULATION (MSG91)")
        print("="*70)
        print(f"📱 TO: +{phone_number}")
        print(f"📱 FROM: {self.sender_id}")
        print(f"📱 TIME: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📱 MESSAGE:")
        print(f"   🥤 Your Coca-Cola verification code is: {verification_code}")
        print(f"   ⏰ Valid for 5 minutes")
        print(f"   🛡️  Do not share with anyone")
        print(f"   📞 Product: {product_name}")
        print("="*70)
        print("✅ SMS DELIVERED SUCCESSFULLY (SIMULATION)")
        print("="*70 + "\n")
        
        return True, f"SMS simulation sent to +{phone_number}"
    
    def validate_phone_number(self, phone_number: str) -> Tuple[bool, str]:
        """Validate Indian phone number format"""
        cleaned = self._clean_phone_number(phone_number)
        
        if not cleaned:
            return False, "Invalid Indian phone number format. Please use format: 9876543210 or +919876543210"
        
        # Validate Indian mobile number (should be 10 digits after country code)
        if len(cleaned) == 12 and cleaned.startswith('91'):
            mobile_part = cleaned[2:]
            if len(mobile_part) == 10 and mobile_part.startswith(('6', '7', '8', '9')):
                return True, "Valid Indian phone number format"
        
        return False, "Invalid Indian mobile number. Must start with 6, 7, 8, or 9"
    
    def get_service_status(self) -> dict:
        """Get SMS service status and configuration"""
        return {
            'configured': self.is_configured,
            'service': 'MSG91' if self.is_configured else 'Simulation',
            'sender_id': self.sender_id,
            'api_key': self.api_key[:8] + '...' if self.api_key else 'Not configured',
            'country': 'India'
        }


# Global SMS service instance
sms_service = IndianSMSService()


def send_verification_sms(mobile_number: str, verification_code: str, product_name: str) -> Tuple[bool, str]:
    """
    Convenience function to send verification SMS
    
    Args:
        mobile_number: Phone number to send SMS to
        verification_code: 6-digit verification code
        product_name: Name of the product being purchased
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    return sms_service.send_otp_sms(mobile_number, verification_code, product_name)


def validate_phone_number(phone_number: str) -> Tuple[bool, str]:
    """
    Convenience function to validate phone number
    
    Args:
        phone_number: Phone number to validate
        
    Returns:
        Tuple of (valid: bool, message: str)
    """
    return sms_service.validate_phone_number(phone_number)


def get_sms_status() -> dict:
    """
    Get SMS service status
    
    Returns:
        Dictionary with service status information
    """
    return sms_service.get_service_status()
