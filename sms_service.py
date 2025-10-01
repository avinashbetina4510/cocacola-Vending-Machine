"""
SMS Service Module for Coca-Cola Vending Machine
Handles OTP delivery via SMS using Twilio service
"""

import os
import time
from typing import Optional, Tuple
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class SMSService:
    """SMS service for sending OTP messages via Twilio"""
    
    def __init__(self):
        """Initialize SMS service with Twilio credentials"""
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.from_number = os.getenv('TWILIO_PHONE_NUMBER')
        
        # Check if credentials are available
        self.is_configured = all([self.account_sid, self.auth_token, self.from_number])
        
        if self.is_configured:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                print("✅ SMS Service initialized with Twilio")
            except Exception as e:
                print(f"❌ Failed to initialize Twilio client: {e}")
                self.is_configured = False
        else:
            print("⚠️  SMS Service running in simulation mode (missing Twilio credentials)")
            self.client = None
    
    def send_otp_sms(self, mobile_number: str, verification_code: str, product_name: str) -> Tuple[bool, str]:
        """
        Send OTP verification code via SMS
        
        Args:
            mobile_number: Phone number to send SMS to
            verification_code: 6-digit verification code
            product_name: Name of the product being purchased
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        # Clean and format mobile number
        cleaned_number = self._clean_phone_number(mobile_number)
        
        if not cleaned_number:
            return False, "Invalid phone number format"
        
        # Create SMS message
        message_body = self._create_otp_message(verification_code, product_name)
        
        if self.is_configured and self.client:
            return self._send_real_sms(cleaned_number, message_body)
        else:
            return self._simulate_sms(cleaned_number, message_body, verification_code, product_name)
    
    def _clean_phone_number(self, phone_number: str) -> Optional[str]:
        """Clean and validate phone number format"""
        if not phone_number:
            return None
        
        # Remove all non-digit characters
        cleaned = ''.join(filter(str.isdigit, phone_number))
        
        # Handle different formats
        if len(cleaned) == 10:
            # Check if it's an Indian number (starts with 6,7,8,9)
            if cleaned.startswith(('6', '7', '8', '9')):
                return f"+91{cleaned}"
            else:
                # US number without country code
                return f"+1{cleaned}"
        elif len(cleaned) == 11 and cleaned.startswith('1'):
            # US number with country code
            return f"+{cleaned}"
        elif len(cleaned) == 12 and cleaned.startswith('91'):
            # Indian number with country code
            return f"+{cleaned}"
        elif len(cleaned) > 11:
            # International number
            return f"+{cleaned}"
        else:
            return None
    
    def _create_otp_message(self, verification_code: str, product_name: str) -> str:
        """Create the OTP message content"""
        return f"""🥤 Coca-Cola Vending Machine
Your verification code: {verification_code}
Product: {product_name}
Code expires in 5 minutes.
Do not share this code with anyone.
Reply STOP to opt out."""
    
    def _send_real_sms(self, phone_number: str, message_body: str) -> Tuple[bool, str]:
        """Send real SMS via Twilio"""
        try:
            message = self.client.messages.create(
                body=message_body,
                from_=self.from_number,
                to=phone_number
            )
            
            print(f"✅ SMS sent successfully to {phone_number}")
            print(f"📱 Message SID: {message.sid}")
            
            return True, f"SMS sent successfully to {phone_number}"
            
        except TwilioException as e:
            error_msg = f"Twilio SMS error: {str(e)}"
            print(f"❌ {error_msg}")
            return False, error_msg
            
        except Exception as e:
            error_msg = f"Unexpected error sending SMS: {str(e)}"
            print(f"❌ {error_msg}")
            return False, error_msg
    
    def _simulate_sms(self, phone_number: str, message_body: str, verification_code: str, product_name: str) -> Tuple[bool, str]:
        """Simulate SMS sending (fallback when Twilio not configured)"""
        print("\n" + "="*70)
        print("📱 SMS NOTIFICATION SIMULATION")
        print("="*70)
        print(f"📱 TO: {phone_number}")
        print(f"📱 FROM: Coca-Cola Vending Machine ({self.from_number or '+1-800-COCA-COLA'})")
        print(f"📱 TIME: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📱 MESSAGE:")
        print(f"   🥤 Your verification code for {product_name} is: {verification_code}")
        print(f"   ⏰ This code expires in 5 minutes")
        print(f"   🛡️  Do not share this code with anyone")
        print(f"   📞 Need help? Call +1-800-COCA-COLA")
        print("="*70)
        print("✅ SMS DELIVERED SUCCESSFULLY (SIMULATION)")
        print("="*70 + "\n")
        
        return True, f"SMS simulation sent to {phone_number}"
    
    def validate_phone_number(self, phone_number: str) -> Tuple[bool, str]:
        """Validate phone number format"""
        cleaned = self._clean_phone_number(phone_number)
        
        if not cleaned:
            return False, "Invalid phone number format. Please use format: +1234567890 or 1234567890"
        
        # Basic validation for common formats
        if len(cleaned) < 10 or len(cleaned) > 15:
            return False, "Phone number must be between 10-15 digits"
        
        return True, "Valid phone number format"
    
    def get_service_status(self) -> dict:
        """Get SMS service status and configuration"""
        return {
            'configured': self.is_configured,
            'service': 'Twilio' if self.is_configured else 'Simulation',
            'from_number': self.from_number or 'Not configured',
            'account_sid': self.account_sid[:8] + '...' if self.account_sid else 'Not configured'
        }


# Global SMS service instance
sms_service = SMSService()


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
