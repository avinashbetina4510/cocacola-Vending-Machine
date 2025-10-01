from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import json
import time
import uuid
from datetime import datetime
import os
import re
from coca_cola_vending_machine import VendingMachine, PaymentMethod, Product, Payment
from sms_service_india import send_verification_sms, validate_phone_number, get_sms_status

app = Flask(__name__)
CORS(app)

# Initialize vending machine
vending_machine = VendingMachine()

def generate_image_url(product_name: str) -> str:
    """Generate a dynamic static image path from product name."""
    # slugify: lowercase, replace non-alphanumeric with underscore, collapse repeats
    slug = re.sub(r'[^a-z0-9]+', '_', product_name.lower())
    slug = re.sub(r'_+', '_', slug).strip('_')
    candidate = f"static/images/{slug}.svg"
    absolute = os.path.join(os.path.dirname(__file__), candidate)
    if os.path.exists(absolute):
        return f"/{candidate}"
    # fallback
    return "/static/images/coca_cola_classic.svg"

# SMS service is now imported from sms_service module

@app.route('/')
def index():
    """Serve the main frontend page"""
    return render_template('index.html')

@app.route('/static/<path:filename>')
def static_files(filename):
    """Serve static files"""
    return send_from_directory('static', filename)

@app.route('/api/products', methods=['GET'])
def get_products():
    """Get all products with their details"""
    products = []
    for code, product in vending_machine.products.items():
        products.append({
            'code': product.code,
            'name': product.name,
            'price': product.price,
            'quantity': product.quantity,
            'description': product.description,
            'in_stock': product.quantity > 0,
            'image_url': generate_image_url(product.name)
        })
    return jsonify(products)

@app.route('/api/products/<product_code>', methods=['GET'])
def get_product(product_code):
    """Get specific product details"""
    product = vending_machine.products.get(product_code.upper())
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    return jsonify({
        'code': product.code,
        'name': product.name,
        'price': product.price,
        'quantity': product.quantity,
        'description': product.description,
        'in_stock': product.quantity > 0,
        'image_url': generate_image_url(product.name)
    })

@app.route('/api/payment/initiate', methods=['POST'])
def initiate_payment():
    """Initiate payment for a product"""
    data = request.get_json()
    product_code = data.get('product_code')
    payment_method = data.get('payment_method')
    mobile_number = data.get('mobile_number')  # Add mobile number for SMS
    
    if not product_code or not payment_method:
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Select product
    success, message, product = vending_machine.select_product(product_code)
    if not success:
        return jsonify({'error': message}), 400
    
    # Process payment
    if payment_method == 'cash':
        # For cash payments, we'll handle the amount in the frontend
        amount = data.get('amount', product.price)
        if amount < product.price:
            return jsonify({'error': 'Insufficient payment amount'}), 400
        
        change = amount - product.price
        
        # Add sale to history with cash details (but don't update cash register yet)
        sale = {
            'product': product.name,
            'price': product.price,
            'quantity_sold': 1,
            'timestamp': time.time(),
            'code': product_code,
            'payment_method': 'cash',
            'cash_given': amount,
            'change_given': change
        }
        vending_machine.sales_history.append(sale)
        vending_machine._save_sales_data()  # Auto-save after each sale
        
        # Note: Product quantity and cash register will be updated in the dispense function
        
        return jsonify({
            'success': True,
            'message': 'Cash payment successful',
            'change': change,
            'transaction_id': None
        })
    
    elif payment_method == 'card':
        # Validate mobile number for SMS
        if not mobile_number:
            return jsonify({'error': 'Mobile number required for card payment verification'}), 400
        
        # Validate phone number format
        is_valid, validation_message = validate_phone_number(mobile_number)
        if not is_valid:
            return jsonify({'error': validation_message}), 400
        
        # Generate transaction details
        transaction_id = vending_machine.generate_transaction_id()
        verification_code = vending_machine.generate_verification_code()
        
        # Create payment transaction
        payment = Payment(
            amount=product.price,
            method=PaymentMethod.CARD,
            timestamp=time.time(),
            transaction_id=transaction_id,
            verification_code=verification_code,
            status="pending",
            card_last_four="1234",  # Simulated
            product_name=product.name,
            product_code=product_code
        )
        
        vending_machine.payment_transactions.append(payment)
        
        # Send SMS verification code
        sms_success, sms_message = send_verification_sms(mobile_number, verification_code, product.name)
        
        if not sms_success:
            return jsonify({
                'success': False,
                'error': f'Failed to send SMS: {sms_message}'
            }), 500
        
        return jsonify({
            'success': True,
            'message': f'Card payment initiated. {sms_message}',
            'transaction_id': transaction_id,
            'verification_code': verification_code,
            'mobile_number': mobile_number,
            'sms_sent': sms_success,
            'requires_verification': True
        })
    
    return jsonify({'error': 'Invalid payment method'}), 400

@app.route('/api/payment/verify', methods=['POST'])
def verify_payment():
    """Verify card payment with verification code"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    verification_code = data.get('verification_code')
    
    if not transaction_id or not verification_code:
        return jsonify({'error': 'Missing transaction ID or verification code'}), 400
    
    success, message = vending_machine.verify_payment(transaction_id, verification_code)
    
    if success:
        return jsonify({
            'success': True,
            'message': message,
            'status': 'verified'
        })
    else:
        return jsonify({
            'success': False,
            'message': message,
            'status': 'failed'
        }), 400

@app.route('/api/payment/refund', methods=['POST'])
def refund_payment():
    """Process refund for a transaction"""
    data = request.get_json()
    transaction_id = data.get('transaction_id')
    
    if not transaction_id:
        return jsonify({'error': 'Missing transaction ID'}), 400
    
    success, message = vending_machine.process_refund(transaction_id)
    
    if success:
        return jsonify({
            'success': True,
            'message': message
        })
    else:
        return jsonify({
            'success': False,
            'message': message
        }), 400

@app.route('/api/dispense', methods=['POST'])
def dispense_product():
    """Dispense a product after successful payment"""
    data = request.get_json()
    product_code = data.get('product_code')
    payment_method = data.get('payment_method', 'cash')
    
    if not product_code:
        return jsonify({'error': 'Missing product code'}), 400
    
    product = vending_machine.products.get(product_code.upper())
    if not product:
        return jsonify({'error': 'Product not found'}), 404
    
    # Update cash register for cash payments
    if payment_method == 'cash':
        vending_machine.cash_register += product.price
    
    success = vending_machine.dispense_product(product, payment_method=payment_method)
    
    if success:
        # Data is already saved in the dispense_product method
        return jsonify({
            'success': True,
            'message': 'Product dispensed successfully'
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Failed to dispense product'
        }), 500

@app.route('/api/sales', methods=['GET'])
def get_sales_report():
    """Get sales report (admin function)"""
    if not vending_machine.sales_history:
        return jsonify({
            'total_sales': 0,
            'total_products': 0,
            'cash_register': vending_machine.cash_register,
            'cash_revenue': 0,
            'card_revenue': 0,
            'total_revenue': 0,
            'recent_sales': [],
            'all_sales': []
        })
    
    total_sales = sum(sale['price'] for sale in vending_machine.sales_history)
    total_products = sum(sale['quantity_sold'] for sale in vending_machine.sales_history)
    
    # Revenue breakdown by payment method
    cash_revenue = sum(sale['price'] for sale in vending_machine.sales_history if sale.get('payment_method') == 'cash')
    card_revenue = sum(sale['price'] for sale in vending_machine.sales_history if sale.get('payment_method') == 'card')
    total_revenue = total_sales  # This should be the same as total_sales
    
    recent_sales = []
    all_sales = []
    
    for sale in vending_machine.sales_history:
        sale_data = {
            'product': sale['product'],
            'price': sale['price'],
            'timestamp': sale['timestamp'],
            'time_formatted': time.strftime("%H:%M:%S", time.localtime(sale['timestamp'])),
            'payment_method': sale.get('payment_method', 'unknown'),
            'quantity_sold': sale.get('quantity_sold', 1)
        }
        all_sales.append(sale_data)
        
        # Add to recent sales if it's one of the last 10
        if len(recent_sales) < 10:
            recent_sales.append(sale_data)
    
    return jsonify({
        'total_sales': total_sales,
        'total_products': total_products,
        'cash_register': vending_machine.cash_register,
        'cash_revenue': cash_revenue,
        'card_revenue': card_revenue,
        'total_revenue': total_revenue,
        'recent_sales': recent_sales,
        'all_sales': all_sales
    })

@app.route('/api/analytics/summary', methods=['GET'])
def analytics_summary():
    """Return date-wise sales summary and refill needs per product"""
    # Build date-wise summary
    date_summary = {}
    for sale in vending_machine.sales_history:
        date_key = time.strftime("%Y-%m-%d", time.localtime(sale['timestamp']))
        if date_key not in date_summary:
            date_summary[date_key] = {
                'total_revenue': 0.0,
                'total_products': 0,
            }
        date_summary[date_key]['total_revenue'] += sale['price']
        date_summary[date_key]['total_products'] += sale['quantity_sold']

    # Refill needs per product (how many to restock back to initial)
    refill = []
    for code, product in vending_machine.products.items():
        initial = getattr(product, 'initial_quantity', product.quantity)
        needed = max(0, initial - product.quantity)
        refill.append({
            'code': code,
            'name': product.name,
            'initial_quantity': initial,
            'current_quantity': product.quantity,
            'sold_since_start': initial - product.quantity,
            'refill_needed': needed
        })

    return jsonify({
        'dates': [
            {
                'date': k,
                'total_revenue': v['total_revenue'],
                'total_products': v['total_products']
            }
            for k, v in sorted(date_summary.items())
        ],
        'refill': refill
    })

@app.route('/api/analytics/date/<date_str>', methods=['GET'])
def analytics_by_date(date_str):
    """Return per-product breakdown for a given date (YYYY-MM-DD)"""
    breakdown = {}
    for sale in vending_machine.sales_history:
        sale_date = time.strftime("%Y-%m-%d", time.localtime(sale['timestamp']))
        if sale_date != date_str:
            continue
        code = sale.get('code') or 'UNKNOWN'
        if code not in breakdown:
            breakdown[code] = {
                'code': code,
                'name': sale['product'],
                'units': 0,
                'revenue': 0.0
            }
        breakdown[code]['units'] += sale['quantity_sold']
        breakdown[code]['revenue'] += sale['price']

    # Return sorted by revenue desc
    products = sorted(breakdown.values(), key=lambda x: x['revenue'], reverse=True)
    return jsonify({
        'date': date_str,
        'products': products
    })

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get all payment transactions"""
    transactions = []
    for txn in vending_machine.payment_transactions:
        transactions.append({
            'transaction_id': txn.transaction_id,
            'amount': txn.amount,
            'method': txn.method.value,
            'status': txn.status,
            'timestamp': txn.timestamp,
            'time_formatted': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(txn.timestamp)),
            'card_last_four': txn.card_last_four,
            'verification_attempts': txn.verification_attempts
        })
    
    return jsonify(transactions)

@app.route('/api/admin/restock', methods=['POST'])
def restock_product():
    """Restock a product (admin function)"""
    data = request.get_json()
    product_code = data.get('product_code')
    quantity = data.get('quantity')
    
    if not product_code or not quantity:
        return jsonify({'error': 'Missing product code or quantity'}), 400
    
    success = vending_machine.restock_product(product_code, quantity)
    
    if success:
        return jsonify({
            'success': True,
            'message': f'Restocked {product_code} with {quantity} units'
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Failed to restock product'
        }), 400

@app.route('/api/admin/reset', methods=['POST'])
def reset_sales_data():
    """Reset all sales data to zero (admin function)"""
    try:
        vending_machine.reset_sales_data()
        return jsonify({
            'success': True,
            'message': 'Sales data has been reset to zero'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to reset sales data: {str(e)}'
        }), 500

@app.route('/api/sms/status', methods=['GET'])
def get_sms_service_status():
    """Get SMS service status and configuration"""
    status = get_sms_status()
    return jsonify(status)

@app.route('/api/sms/test', methods=['POST'])
def test_sms():
    """Test SMS service with a sample message"""
    data = request.get_json()
    mobile_number = data.get('mobile_number')
    
    if not mobile_number:
        return jsonify({'error': 'Mobile number required'}), 400
    
    # Validate phone number
    is_valid, validation_message = validate_phone_number(mobile_number)
    if not is_valid:
        return jsonify({'error': validation_message}), 400
    
    # Send test SMS
    test_code = "123456"
    test_product = "Test Product"
    
    sms_success, sms_message = send_verification_sms(mobile_number, test_code, test_product)
    
    return jsonify({
        'success': sms_success,
        'message': sms_message,
        'test_code': test_code
    })

@app.route('/api/sales/daily/<date_str>', methods=['GET'])
def get_daily_sales(date_str):
    """Get detailed daily sales report for a specific date (YYYY-MM-DD)"""
    try:
        daily_summary = vending_machine.get_daily_sales_summary(date_str)
        return jsonify(daily_summary)
    except Exception as e:
        return jsonify({'error': f'Error retrieving daily sales: {str(e)}'}), 500

@app.route('/api/sales/weekly', methods=['GET'])
def get_weekly_sales():
    """Get weekly sales summary for the past 7 days"""
    try:
        start_date = request.args.get('start_date')
        weekly_summary = vending_machine.get_weekly_sales_summary(start_date)
        return jsonify(weekly_summary)
    except Exception as e:
        return jsonify({'error': f'Error retrieving weekly sales: {str(e)}'}), 500

@app.route('/api/sales/export', methods=['POST'])
def export_sales_data():
    """Export sales data to CSV file"""
    try:
        data = request.get_json()
        filename = data.get('filename') if data else None
        result = vending_machine.export_sales_to_csv(filename)
        
        if result.startswith('✅'):
            return jsonify({
                'success': True,
                'message': result,
                'filename': filename or f"sales_export_{time.strftime('%Y%m%d')}.csv"
            })
        else:
            return jsonify({
                'success': False,
                'message': result
            }), 500
    except Exception as e:
        return jsonify({'error': f'Error exporting data: {str(e)}'}), 500

@app.route('/api/sales/backup', methods=['POST'])
def backup_sales_data():
    """Create a backup of current sales data"""
    try:
        backup_filename = f"sales_backup_{time.strftime('%Y%m%d_%H%M%S')}.json"
        vending_machine._save_sales_data()
        
        # Copy to backup file
        import shutil
        shutil.copy2(vending_machine.data_file, backup_filename)
        
        return jsonify({
            'success': True,
            'message': f'✅ Sales data backed up to {backup_filename}',
            'backup_file': backup_filename
        })
    except Exception as e:
        return jsonify({'error': f'Error creating backup: {str(e)}'}), 500

@app.route('/api/cash/register', methods=['GET'])
def get_cash_register():
    """Get cash register details and cash transaction summary"""
    try:
        # Calculate cash transactions summary
        cash_transactions = [sale for sale in vending_machine.sales_history if sale.get('payment_method') == 'cash']
        total_cash_received = sum(sale.get('cash_given', 0) for sale in cash_transactions)
        total_change_given = sum(sale.get('change_given', 0) for sale in cash_transactions)
        total_cash_sales = sum(sale['price'] for sale in cash_transactions)
        
        return jsonify({
            'cash_register': vending_machine.cash_register,
            'total_cash_received': total_cash_received,
            'total_change_given': total_change_given,
            'total_cash_sales': total_cash_sales,
            'cash_transaction_count': len(cash_transactions),
            'cash_balance': total_cash_received - total_change_given - total_cash_sales
        })
    except Exception as e:
        return jsonify({'error': f'Error retrieving cash register: {str(e)}'}), 500

@app.route('/api/data/retention', methods=['GET'])
def get_data_retention_info():
    """Get data retention policy information"""
    try:
        retention_info = vending_machine.get_data_retention_info()
        return jsonify(retention_info)
    except Exception as e:
        return jsonify({'error': f'Error retrieving retention info: {str(e)}'}), 500

@app.route('/api/data/cleanup', methods=['POST'])
def manual_cleanup():
    """Manually trigger data cleanup"""
    try:
        vending_machine._cleanup_old_data()
        return jsonify({
            'success': True,
            'message': f'Data cleanup completed. Data older than {vending_machine.data_retention_days} days has been removed.'
        })
    except Exception as e:
        return jsonify({'error': f'Error during cleanup: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=3000)
