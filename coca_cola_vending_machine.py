

import sys
import time
import json
import hashlib
import uuid
import os
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, date, timedelta


class PaymentMethod(Enum):
    CASH = "cash"
    CARD = "card"


@dataclass
class Product:
    """Represents a product in the vending machine"""
    name: str
    price: float
    quantity: int
    code: str
    description: str = ""
    initial_quantity: int = 0


@dataclass
class Payment:
    """Represents a payment transaction"""
    amount: float
    method: PaymentMethod
    timestamp: float = 0.0
    transaction_id: str = ""
    verification_code: str = ""
    status: str = "pending"  # pending, verified, failed, refunded
    card_last_four: str = ""
    verification_attempts: int = 0
    product_name: str = ""
    product_code: str = ""


class VendingMachine:
    """Main vending machine class"""
    
    def __init__(self):
        self.products = self._initialize_products()
        self.cash_register = 0.0
        self.sales_history = []
        self.current_payment = 0.0
        self.payment_transactions = []
        self.verification_codes = {}  # Store verification codes temporarily
        self.data_file = "sales_data.json"
        self.data_retention_days = 45  # Keep data for 45 days
        self._load_sales_data()
        self._cleanup_old_data()  # Clean up old data on startup
        
    def _initialize_products(self) -> Dict[str, Product]:
        """Initialize the product inventory"""
        products = {
            # Beverages
            "A1": Product("Coca-Cola Classic", 125.00, 20, "A1", "Original Coca-Cola taste", 20),
            "A2": Product("Coca-Cola Zero", 125.00, 15, "A2", "Zero sugar, zero calories", 15),
            "A3": Product("Diet Coke", 125.00, 18, "A3", "Light and refreshing", 18),
            "A4": Product("Coca-Cola Cherry", 145.00, 12, "A4", "Cherry flavored cola", 12),
            "A5": Product("Coca-Cola Vanilla", 145.00, 10, "A5", "Vanilla flavored cola", 10),
            "B1": Product("Sprite", 105.00, 25, "B1", "Lemon-lime soda", 25),
            "B2": Product("Fanta Orange", 105.00, 22, "B2", "Orange flavored soda", 22),
            "B3": Product("Fanta Grape", 105.00, 20, "B3", "Grape flavored soda", 20),
            "B4": Product("Minute Maid Lemonade", 125.00, 15, "B4", "Refreshing lemonade", 15),
            "C1": Product("Dasani Water", 85.00, 30, "C1", "Pure water", 30),
            "C2": Product("Vitamin Water", 165.00, 8, "C2", "Enhanced water with vitamins", 8),
            
            # Food Products
            "D1": Product("Premium Chocolates", 250.00, 15, "D1", "Luxury assorted chocolates", 15),
            "D2": Product("Gourmet Cookies", 180.00, 20, "D2", "Artisanal baked cookies", 20),
            "D3": Product("Energy Bars", 120.00, 25, "D3", "High-protein energy bars", 25),
            "D4": Product("Premium Nuts", 200.00, 18, "D4", "Mixed premium nuts", 18),
            "D5": Product("Gourmet Chips", 150.00, 22, "D5", "Artisanal potato chips", 22),
            "E1": Product("Sandwich Wrap", 300.00, 12, "E1", "Fresh gourmet sandwich", 12),
            "E2": Product("Salad Bowl", 280.00, 10, "E2", "Fresh mixed salad", 10),
            "E3": Product("Fruit Cup", 220.00, 15, "E3", "Fresh seasonal fruits", 15),
            "E4": Product("Yogurt Parfait", 190.00, 18, "E4", "Greek yogurt with berries", 18),
            "F1": Product("Coffee Beans", 350.00, 8, "F1", "Premium roasted coffee", 8),
            "F2": Product("Tea Selection", 180.00, 20, "F2", "Premium tea assortment", 20),
        }
        return products
    
    def _load_sales_data(self) -> None:
        """Load sales data from JSON file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    self.sales_history = data.get('sales_history', [])
                    self.cash_register = data.get('cash_register', 0.0)
                    self.payment_transactions = data.get('payment_transactions', [])
                    # Convert payment transactions back to Payment objects
                    self.payment_transactions = [
                        Payment(**txn) if isinstance(txn, dict) else txn 
                        for txn in self.payment_transactions
                    ]
                print(f"📊 Loaded {len(self.sales_history)} sales records from {self.data_file}")
        except Exception as e:
            print(f"⚠️  Warning: Could not load sales data: {e}")
            self.sales_history = []
            self.cash_register = 0.0
            self.payment_transactions = []
    
    def _save_sales_data(self) -> None:
        """Save sales data to JSON file"""
        try:
            data = {
                'sales_history': self.sales_history,
                'cash_register': self.cash_register,
                'payment_transactions': [asdict(txn) for txn in self.payment_transactions],
                'last_updated': time.time()
            }
            with open(self.data_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save sales data: {e}")

    def _cleanup_old_data(self) -> None:
        """Remove sales data older than the retention period"""
        try:
            cutoff_time = time.time() - (self.data_retention_days * 24 * 60 * 60)
            original_count = len(self.sales_history)
            
            # Filter out old sales data
            self.sales_history = [
                sale for sale in self.sales_history 
                if sale.get('timestamp', 0) >= cutoff_time
            ]
            
            # Filter out old payment transactions
            self.payment_transactions = [
                txn for txn in self.payment_transactions 
                if txn.timestamp >= cutoff_time
            ]
            
            removed_count = original_count - len(self.sales_history)
            
            if removed_count > 0:
                print(f"🧹 Cleaned up {removed_count} old sales records (older than {self.data_retention_days} days)")
                print(f"📊 Retained {len(self.sales_history)} recent sales records")
                # Save the cleaned data
                self._save_sales_data()
            else:
                print(f"✅ No old data to clean up (all data is within {self.data_retention_days} days)")
                
        except Exception as e:
            print(f"⚠️  Warning: Could not clean up old data: {e}")

    def get_data_retention_info(self) -> Dict:
        """Get information about data retention policy"""
        try:
            cutoff_time = time.time() - (self.data_retention_days * 24 * 60 * 60)
            cutoff_date = datetime.fromtimestamp(cutoff_time).strftime('%Y-%m-%d %H:%M:%S')
            
            # Count records by age
            recent_count = len([sale for sale in self.sales_history if sale.get('timestamp', 0) >= cutoff_time])
            old_count = len([sale for sale in self.sales_history if sale.get('timestamp', 0) < cutoff_time])
            
            return {
                'retention_days': self.data_retention_days,
                'cutoff_date': cutoff_date,
                'total_records': len(self.sales_history),
                'recent_records': recent_count,
                'old_records': old_count,
                'next_cleanup': 'On next app startup'
            }
        except Exception as e:
            return {'error': f'Could not get retention info: {e}'}
    
    def get_daily_sales_summary(self, target_date: str = None) -> Dict:
        """Get sales summary for a specific date (YYYY-MM-DD format)"""
        if target_date is None:
            target_date = date.today().strftime("%Y-%m-%d")
        
        daily_sales = []
        daily_revenue = 0.0
        daily_products = 0
        
        for sale in self.sales_history:
            sale_date = time.strftime("%Y-%m-%d", time.localtime(sale['timestamp']))
            if sale_date == target_date:
                daily_sales.append(sale)
                daily_revenue += sale['price']
                daily_products += sale['quantity_sold']
        
        # Group by product
        product_breakdown = {}
        for sale in daily_sales:
            product_code = sale.get('code', 'UNKNOWN')
            if product_code not in product_breakdown:
                product_breakdown[product_code] = {
                    'name': sale['product'],
                    'quantity_sold': 0,
                    'revenue': 0.0
                }
            product_breakdown[product_code]['quantity_sold'] += sale['quantity_sold']
            product_breakdown[product_code]['revenue'] += sale['price']
        
        return {
            'date': target_date,
            'total_revenue': daily_revenue,
            'total_products_sold': daily_products,
            'total_transactions': len(daily_sales),
            'product_breakdown': product_breakdown,
            'sales_list': daily_sales
        }
    
    def get_weekly_sales_summary(self, start_date: str = None) -> Dict:
        """Get sales summary for the past 7 days"""
        if start_date is None:
            start_date = date.today().strftime("%Y-%m-%d")
        
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        weekly_data = {}
        
        for i in range(7):
            current_date = (start_dt - timedelta(days=i)).strftime("%Y-%m-%d")
            daily_summary = self.get_daily_sales_summary(current_date)
            weekly_data[current_date] = daily_summary
        
        total_weekly_revenue = sum(day['total_revenue'] for day in weekly_data.values())
        total_weekly_products = sum(day['total_products_sold'] for day in weekly_data.values())
        
        return {
            'start_date': start_date,
            'total_revenue': total_weekly_revenue,
            'total_products_sold': total_weekly_products,
            'daily_breakdown': weekly_data
        }
    
    def export_sales_to_csv(self, filename: str = None) -> str:
        """Export sales data to CSV file"""
        if filename is None:
            filename = f"sales_export_{date.today().strftime('%Y%m%d')}.csv"
        
        try:
            import csv
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['timestamp', 'date', 'time', 'product_code', 'product_name', 'price', 'quantity_sold', 'payment_method', 'cash_given', 'change_given']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for sale in self.sales_history:
                    sale_time = time.localtime(sale['timestamp'])
                    writer.writerow({
                        'timestamp': sale['timestamp'],
                        'date': time.strftime("%Y-%m-%d", sale_time),
                        'time': time.strftime("%H:%M:%S", sale_time),
                        'product_code': sale.get('code', 'UNKNOWN'),
                        'product_name': sale['product'],
                        'price': sale['price'],
                        'quantity_sold': sale['quantity_sold'],
                        'payment_method': sale.get('payment_method', 'unknown'),
                        'cash_given': sale.get('cash_given', 0.0),
                        'change_given': sale.get('change_given', 0.0)
                    })
            
            return f"✅ Sales data exported to {filename}"
        except Exception as e:
            return f"❌ Error exporting data: {e}"
    
    def generate_transaction_id(self) -> str:
        """Generate unique transaction ID"""
        return str(uuid.uuid4())
    
    def generate_verification_code(self) -> str:
        """Generate 6-digit verification code"""
        import random
        return f"{random.randint(100000, 999999)}"
    
    def verify_payment(self, transaction_id: str, verification_code: str) -> Tuple[bool, str]:
        """Verify payment using transaction ID and verification code"""
        # Find transaction
        transaction = None
        for txn in self.payment_transactions:
            if txn.transaction_id == transaction_id:
                transaction = txn
                break
        
        if not transaction:
            return False, "❌ Transaction not found"
        
        if transaction.status != "pending":
            return False, f"❌ Transaction already {transaction.status}"
        
        if transaction.verification_attempts >= 3:
            transaction.status = "failed"
            return False, "❌ Too many verification attempts. Transaction failed."
        
        transaction.verification_attempts += 1
        
        if transaction.verification_code == verification_code:
            transaction.status = "verified"
            # Add sale to history when payment is verified
            sale = {
                'product': transaction.product_name,
                'price': transaction.amount,
                'quantity_sold': 1,
                'timestamp': time.time(),
                'code': transaction.product_code,
                'payment_method': 'card',
                'cash_given': 0.0,
                'change_given': 0.0
            }
            self.sales_history.append(sale)
            self._save_sales_data()  # Auto-save after each sale
            return True, "✅ Payment verified successfully!"
        else:
            return False, f"❌ Invalid verification code. {3 - transaction.verification_attempts} attempts remaining."
    
    def process_refund(self, transaction_id: str) -> Tuple[bool, str]:
        """Process refund for a transaction"""
        transaction = None
        for txn in self.payment_transactions:
            if txn.transaction_id == transaction_id:
                transaction = txn
                break
        
        if not transaction:
            return False, "❌ Transaction not found"
        
        if transaction.status == "refunded":
            return False, "❌ Transaction already refunded"
        
        transaction.status = "refunded"
        return True, f"✅ Refund processed for ${transaction.amount:.2f}"
    
    def display_menu(self) -> None:
        """Display the vending machine menu"""
        print("\n" + "="*60)
        print("🥤 COCA-COLA VENDING MACHINE 🥤")
        print("="*60)
        print(f"{'Code':<4} {'Product':<20} {'Price':<8} {'Stock':<6} {'Description'}")
        print("-"*60)
        
        for code, product in self.products.items():
            stock_status = "✅" if product.quantity > 0 else "❌"
            print(f"{code:<4} {product.name:<20} ₹{product.price:<7.2f} {stock_status:<6} {product.description}")
        
        print("="*60)
        print("💳 Payment Methods: Cash or Card")
        print("💰 Insert coins/bills or use card reader")
        print("="*60)
    
    def select_product(self, code: str) -> Tuple[bool, str, Product]:
        """Select a product by code"""
        code = code.upper().strip()
        
        if code not in self.products:
            return False, f"❌ Invalid product code: {code}", None
        
        product = self.products[code]
        
        if product.quantity <= 0:
            return False, f"❌ {product.name} is out of stock", product
        
        return True, f"✅ Selected: {product.name} - ₹{product.price:.2f}", product
    
    def process_payment(self, product: Product, payment_method: PaymentMethod) -> Tuple[bool, str, float, float]:
        """Process payment for selected product and return (success, message, change, cash_given)"""
        if payment_method == PaymentMethod.CASH:
            return self._process_cash_payment(product)
        elif payment_method == PaymentMethod.CARD:
            success, message, change = self._process_card_payment(product)
            return success, message, change, 0.0  # No cash given for card payments
        else:
            return False, "❌ Invalid payment method", 0.0, 0.0
    
    def _process_cash_payment(self, product: Product) -> Tuple[bool, str, float, float]:
        """Process cash payment and return (success, message, change, total_cash_given)"""
        print(f"\n💰 Please insert ₹{product.price:.2f} for {product.name}")
        print("Accepted denominations: ₹1, ₹2, ₹5, ₹10, ₹20, ₹50, ₹100, ₹200, ₹500")
        
        total_inserted = 0.0
        valid_denominations = [1, 2, 5, 10, 20, 50, 100, 200, 500]
        
        while total_inserted < product.price:
            try:
                amount = float(input(f"Insert money (₹{product.price - total_inserted:.2f} remaining): ₹"))
                
                if amount not in valid_denominations:
                    print("❌ Invalid denomination. Please use: ₹1, ₹2, ₹5, ₹10, ₹20, ₹50, ₹100, ₹200, ₹500")
                    continue
                
                total_inserted += amount
                self.current_payment += amount
                
                if total_inserted < product.price:
                    print(f"✅ Inserted ₹{amount:.2f}. Remaining: ₹{product.price - total_inserted:.2f}")
                else:
                    change = total_inserted - product.price
                    self.cash_register += product.price
                    self.current_payment = 0.0
                    
                    if change > 0:
                        print(f"✅ Payment complete! Change: ₹{change:.2f}")
                        return True, f"Payment successful. Change: ₹{change:.2f}", change, total_inserted
                    else:
                        print("✅ Payment complete! No change needed.")
                        return True, "Payment successful. No change needed.", 0.0, total_inserted
                        
            except ValueError:
                print("❌ Invalid input. Please enter a valid amount.")
            except KeyboardInterrupt:
                print("\n❌ Payment cancelled.")
                return False, "Payment cancelled by user", 0.0, 0.0
        
        return False, "Payment failed", 0.0, 0.0
    
    def _process_card_payment(self, product: Product) -> Tuple[bool, str, float]:
        """Process card payment with verification"""
        print(f"\n💳 Card payment for {product.name} - ₹{product.price:.2f}")
        print("Please insert or tap your card...")
        
        # Simulate card processing
        time.sleep(2)
        
        # Generate transaction details
        transaction_id = self.generate_transaction_id()
        verification_code = self.generate_verification_code()
        
        # Create payment transaction
        payment = Payment(
            amount=product.price,
            method=PaymentMethod.CARD,
            timestamp=time.time(),
            transaction_id=transaction_id,
            verification_code=verification_code,
            status="pending",
            card_last_four="1234"  # Simulated
        )
        
        self.payment_transactions.append(payment)
        
        print("✅ Card payment initiated!")
        print(f"📱 Transaction ID: {transaction_id}")
        print(f"🔐 Verification Code: {verification_code}")
        print("⚠️  Please verify payment using the verification code")
        
        return True, f"Card payment initiated. Transaction ID: {transaction_id}", 0.0
    
    def dispense_product(self, product: Product, cash_given: float = 0.0, change_given: float = 0.0, payment_method: str = 'cash') -> bool:
        """Dispense the selected product"""
        if product.quantity <= 0:
            return False
        
        print(f"\n🥤 Dispensing {product.name}...")
        time.sleep(1)
        print("✅ Product dispensed successfully!")
        
        # Update inventory
        product.quantity -= 1
        
        # Record sale with cash details
        sale = {
            'code': product.code,
            'product': product.name,
            'price': product.price,
            'timestamp': time.time(),
            'quantity_sold': 1,
            'payment_method': payment_method,
            'cash_given': cash_given,
            'change_given': change_given
        }
        self.sales_history.append(sale)
        self._save_sales_data()  # Auto-save after each sale
        
        return True
    
    def reset_sales_data(self) -> None:
        """Reset all sales data to start fresh"""
        self.cash_register = 0.0
        self.sales_history = []
        self.current_payment = 0.0
        self.payment_transactions = []
        print("🔄 Sales data has been reset to zero")

    def show_sales_report(self) -> None:
        """Display sales report (admin function)"""
        if not self.sales_history:
            print("📊 No sales recorded yet.")
            return
        
        print("\n📊 SALES REPORT")
        print("="*50)
        total_sales = sum(sale['price'] for sale in self.sales_history)
        total_products = sum(sale['quantity_sold'] for sale in self.sales_history)
        
        print(f"Total Sales: ₹{total_sales:.2f}")
        print(f"Total Products Sold: {total_products}")
        print(f"Cash Register: ₹{self.cash_register:.2f}")
        print("\nRecent Sales:")
        
        for sale in self.sales_history[-10:]:  # Show last 10 sales
            timestamp = time.strftime("%H:%M:%S", time.localtime(sale['timestamp']))
            print(f"  {timestamp} - {sale['product']} - ₹{sale['price']:.2f}")
    
    def restock_product(self, code: str, quantity: int) -> bool:
        """Restock a product (admin function)"""
        code = code.upper().strip()
        
        if code not in self.products:
            print(f"❌ Product code {code} not found")
            return False
        
        self.products[code].quantity += quantity
        print(f"✅ Restocked {self.products[code].name} with {quantity} units")
        return True
    
    def admin_menu(self) -> None:
        """Admin menu for machine management"""
        while True:
            print("\n🔧 ADMIN MENU")
            print("1. View Sales Report")
            print("2. Restock Product")
            print("3. View Inventory")
            print("4. Exit Admin Menu")
            
            choice = input("\nSelect option (1-4): ").strip()
            
            if choice == "1":
                self.show_sales_report()
            elif choice == "2":
                code = input("Enter product code to restock: ").strip()
                try:
                    quantity = int(input("Enter quantity to add: "))
                    self.restock_product(code, quantity)
                except ValueError:
                    print("❌ Invalid quantity")
            elif choice == "3":
                self.display_menu()
            elif choice == "4":
                break
            else:
                print("❌ Invalid option")


def main():
    """Main program entry point"""
    vending_machine = VendingMachine()
    
    print("🥤 Welcome to Coca-Cola Vending Machine! 🥤")
    
    while True:
        try:
            vending_machine.display_menu()
            
            # Check for admin access
            if input("\nPress 'A' for admin menu or Enter to continue: ").upper() == 'A':
                vending_machine.admin_menu()
                continue
            
            # Product selection
            code = input("\nEnter product code (or 'quit' to exit): ").strip()
            
            if code.lower() == 'quit':
                print("👋 Thank you for using Coca-Cola Vending Machine!")
                break
            
            # Select product
            success, message, product = vending_machine.select_product(code)
            print(message)
            
            if not success or product is None:
                continue
            
            # Payment method selection
            print("\n💳 Select payment method:")
            print("1. Cash")
            print("2. Card")
            
            payment_choice = input("Enter choice (1-2): ").strip()
            
            if payment_choice == "1":
                payment_method = PaymentMethod.CASH
            elif payment_choice == "2":
                payment_method = PaymentMethod.CARD
            else:
                print("❌ Invalid payment method")
                continue
            
            # Process payment
            payment_success, payment_message, change, cash_given = vending_machine.process_payment(product, payment_method)
            print(payment_message)
            
            if payment_success:
                # For card payments, require verification
                if payment_method == PaymentMethod.CARD:
                    transaction_id = payment_message.split("Transaction ID: ")[1]
                    print("\n🔐 PAYMENT VERIFICATION REQUIRED")
                    verification_code = input("Enter verification code: ").strip()
                    
                    verify_success, verify_message = vending_machine.verify_payment(transaction_id, verification_code)
                    print(verify_message)
                    
                    if not verify_success:
                        print("❌ Payment verification failed. Transaction cancelled.")
                        continue
                    
                    # Dispense product for card payment
                    if vending_machine.dispense_product(product, 0.0, 0.0, 'card'):
                        print("🍹 Enjoy your drink!")
                    else:
                        print("❌ Error dispensing product")
                        refund_success, refund_message = vending_machine.process_refund(transaction_id)
                        print(refund_message)
                else:
                    # Dispense product for cash payment
                    if vending_machine.dispense_product(product, cash_given, change, 'cash'):
                        if change > 0:
                            print(f"💰 Please take your change: ₹{change:.2f}")
                        print("🍹 Enjoy your drink!")
                    else:
                        print("❌ Error dispensing product")
                        if change > 0:
                            print(f"💰 Refunding: ₹{change:.2f}")
            else:
                print("❌ Payment failed. Please try again.")
            
            # Ask if user wants to make another purchase
            another = input("\nWould you like to make another purchase? (y/n): ").strip().lower()
            if another != 'y':
                print("👋 Thank you for using Coca-Cola Vending Machine!")
                break
                
        except KeyboardInterrupt:
            print("\n\n👋 Thank you for using Coca-Cola Vending Machine!")
            break
        except Exception as e:
            print(f"❌ An error occurred: {e}")
            print("Please try again.")


if __name__ == "__main__":
    main()
