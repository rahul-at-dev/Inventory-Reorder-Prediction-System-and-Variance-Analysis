"""
Database module for Inventory Reorder Prediction System
Uses SQLite for data persistence
"""

import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple

DATABASE_PATH = "inventory_system.db"


def get_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Initialize database with required tables"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Orders table - for tracking production orders
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE NOT NULL,
            order_date DATE NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Production Planning (BOM items) table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS production_planning (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            item_name TEXT NOT NULL,
            planned_quantity REAL NOT NULL,
            planned_rate REAL NOT NULL,
            planned_amount REAL GENERATED ALWAYS AS (planned_quantity * planned_rate) STORED,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders(order_id)
        )
    ''')
    
    # Actual Consumption table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS actual_consumption (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            planning_id INTEGER NOT NULL,
            actual_quantity REAL NOT NULL,
            actual_rate REAL NOT NULL,
            actual_amount REAL GENERATED ALWAYS AS (actual_quantity * actual_rate) STORED,
            consumption_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (planning_id) REFERENCES production_planning(id)
        )
    ''')
    
    # Inventory Control table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory_control (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT UNIQUE NOT NULL,
            current_stock REAL NOT NULL DEFAULT 0,
            minimum_stock REAL NOT NULL DEFAULT 0,
            daily_consumption REAL NOT NULL DEFAULT 0,
            lead_time_days INTEGER NOT NULL DEFAULT 1,
            safety_stock REAL NOT NULL DEFAULT 0,
            unit TEXT DEFAULT 'units',
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Purchase Orders table - auto-generated POs
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_number TEXT UNIQUE NOT NULL,
            item_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT DEFAULT 'units',
            expected_rate REAL DEFAULT 0,
            estimated_cost REAL DEFAULT 0,
            order_date DATE NOT NULL,
            expected_delivery DATE NOT NULL,
            actual_delivery DATE,
            status TEXT DEFAULT 'Pending',
            supplier_name TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Variance History table - for trend analysis
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS variance_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            order_id TEXT,
            planned_amount REAL NOT NULL,
            actual_amount REAL NOT NULL,
            variance REAL NOT NULL,
            variance_percentage REAL,
            record_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Reorder Alerts History - for tracking alerts
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reorder_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            current_stock REAL,
            reorder_level REAL,
            reorder_quantity REAL,
            days_until_stockout REAL,
            risk_level TEXT,
            status TEXT DEFAULT 'Active',
            resolved_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Stock Movement Log - track all stock changes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            movement_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            previous_stock REAL,
            new_stock REAL,
            reference_id TEXT,
            reference_type TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Vendors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_code TEXT UNIQUE NOT NULL,
            vendor_name TEXT NOT NULL,
            contact_person TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            pincode TEXT,
            gst_number TEXT,
            pan_number TEXT,
            payment_terms TEXT DEFAULT '30 days',
            rating INTEGER DEFAULT 3,
            status TEXT DEFAULT 'Active',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Admin users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'Admin',
            is_active INTEGER DEFAULT 1,
            last_login TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Email settings table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS email_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            smtp_server TEXT NOT NULL DEFAULT 'smtp.gmail.com',
            smtp_port INTEGER NOT NULL DEFAULT 587,
            sender_email TEXT NOT NULL,
            sender_password TEXT NOT NULL,
            recipient_emails TEXT NOT NULL,
            is_enabled INTEGER DEFAULT 0,
            auto_send_reorder_alerts INTEGER DEFAULT 1,
            auto_send_po_updates INTEGER DEFAULT 1,
            last_alert_sent TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Notification log table - track sent notifications
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notification_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notification_type TEXT NOT NULL,
            recipient_email TEXT NOT NULL,
            subject TEXT,
            item_name TEXT,
            status TEXT DEFAULT 'Sent',
            error_message TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Insert default admin if not exists
    cursor.execute('SELECT COUNT(*) FROM admin_users')
    if cursor.fetchone()[0] == 0:
        import hashlib
        default_password = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute('''
            INSERT INTO admin_users (email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        ''', ('rahul.persnl04@gmail.com', default_password, 'System Administrator', 'Super Admin'))
    
    conn.commit()
    conn.close()


# ============ AUTHENTICATION FUNCTIONS ============

def verify_admin(email: str, password: str) -> Optional[Dict]:
    """Verify admin credentials and return user info if valid"""
    import hashlib
    conn = get_connection()
    cursor = conn.cursor()
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    cursor.execute('''
        SELECT id, email, full_name, role, is_active FROM admin_users 
        WHERE email = ? AND password_hash = ? AND is_active = 1
    ''', (email, password_hash))
    
    user = cursor.fetchone()
    
    if user:
        # Update last login
        cursor.execute('''
            UPDATE admin_users SET last_login = CURRENT_TIMESTAMP WHERE id = ?
        ''', (user['id'],))
        conn.commit()
        conn.close()
        return dict(user)
    
    conn.close()
    return None


def get_admin_by_email(email: str) -> Optional[Dict]:
    """Get admin user by email"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM admin_users WHERE email = ?', (email,))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None


def create_admin_user(email: str, password: str, full_name: str, role: str = "Admin") -> Dict:
    """Create a new admin user"""
    import hashlib
    conn = get_connection()
    cursor = conn.cursor()
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    try:
        cursor.execute('''
            INSERT INTO admin_users (email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        ''', (email, password_hash, full_name, role))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return {'success': True, 'user_id': user_id}
    except Exception as e:
        conn.close()
        return {'success': False, 'error': str(e)}


def update_admin_password(email: str, new_password: str) -> bool:
    """Update admin password"""
    import hashlib
    conn = get_connection()
    cursor = conn.cursor()
    
    password_hash = hashlib.sha256(new_password.encode()).hexdigest()
    
    cursor.execute('''
        UPDATE admin_users SET password_hash = ? WHERE email = ?
    ''', (password_hash, email))
    
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def get_all_admin_users() -> List[Dict]:
    """Get all admin users"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, email, full_name, role, is_active, last_login, created_at FROM admin_users')
    users = cursor.fetchall()
    conn.close()
    return [dict(u) for u in users]


# ============ ORDER FUNCTIONS ============

def create_order(order_id: str, order_date: str, description: str = "") -> bool:
    """Create a new production order"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO orders (order_id, order_date, description)
            VALUES (?, ?, ?)
        ''', (order_id, order_date, description))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_orders() -> List[Dict]:
    """Get all orders"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM orders ORDER BY order_date DESC')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_order_by_id(order_id: str) -> Optional[Dict]:
    """Get order by order_id"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM orders WHERE order_id = ?', (order_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def delete_order(order_id: str) -> bool:
    """Delete an order and all related data"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Delete actual consumption records linked to planning items
        cursor.execute('''
            DELETE FROM actual_consumption 
            WHERE planning_id IN (
                SELECT id FROM production_planning WHERE order_id = ?
            )
        ''', (order_id,))
        # Delete planning items
        cursor.execute('DELETE FROM production_planning WHERE order_id = ?', (order_id,))
        # Delete order
        cursor.execute('DELETE FROM orders WHERE order_id = ?', (order_id,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error deleting order: {e}")
        return False
    finally:
        conn.close()


# ============ PRODUCTION PLANNING FUNCTIONS ============

def add_planning_item(order_id: str, item_name: str, planned_qty: float, planned_rate: float) -> int:
    """Add a production planning item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO production_planning (order_id, item_name, planned_quantity, planned_rate)
        VALUES (?, ?, ?, ?)
    ''', (order_id, item_name, planned_qty, planned_rate))
    conn.commit()
    item_id = cursor.lastrowid
    conn.close()
    return item_id


def get_planning_items_by_order(order_id: str) -> List[Dict]:
    """Get all planning items for an order"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM production_planning WHERE order_id = ? ORDER BY id
    ''', (order_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_planning_items() -> List[Dict]:
    """Get all planning items"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM production_planning ORDER BY order_id, id')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_planning_item(item_id: int, item_name: str, planned_qty: float, planned_rate: float) -> bool:
    """Update a planning item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE production_planning 
        SET item_name = ?, planned_quantity = ?, planned_rate = ?
        WHERE id = ?
    ''', (item_name, planned_qty, planned_rate, item_id))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def delete_planning_item(item_id: int) -> bool:
    """Delete a planning item and its consumption records"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM actual_consumption WHERE planning_id = ?', (item_id,))
        cursor.execute('DELETE FROM production_planning WHERE id = ?', (item_id,))
        conn.commit()
        return True
    except:
        return False
    finally:
        conn.close()


# ============ ACTUAL CONSUMPTION FUNCTIONS ============

def add_actual_consumption(planning_id: int, actual_qty: float, actual_rate: float, consumption_date: str) -> int:
    """Add actual consumption record"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO actual_consumption (planning_id, actual_quantity, actual_rate, consumption_date)
        VALUES (?, ?, ?, ?)
    ''', (planning_id, actual_qty, actual_rate, consumption_date))
    conn.commit()
    record_id = cursor.lastrowid
    conn.close()
    return record_id


def get_consumption_by_planning_id(planning_id: int) -> Optional[Dict]:
    """Get consumption record for a planning item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM actual_consumption WHERE planning_id = ? ORDER BY id DESC LIMIT 1
    ''', (planning_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_consumption_with_planning() -> List[Dict]:
    """Get all consumption records with planning details"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            pp.id as planning_id,
            pp.order_id,
            pp.item_name,
            pp.planned_quantity,
            pp.planned_rate,
            pp.planned_amount,
            ac.actual_quantity,
            ac.actual_rate,
            ac.actual_amount,
            ac.consumption_date
        FROM production_planning pp
        LEFT JOIN actual_consumption ac ON pp.id = ac.planning_id
        ORDER BY pp.order_id, pp.id
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def update_actual_consumption(planning_id: int, actual_qty: float, actual_rate: float, consumption_date: str) -> bool:
    """Update or insert actual consumption"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if record exists
    cursor.execute('SELECT id FROM actual_consumption WHERE planning_id = ?', (planning_id,))
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute('''
            UPDATE actual_consumption 
            SET actual_quantity = ?, actual_rate = ?, consumption_date = ?
            WHERE planning_id = ?
        ''', (actual_qty, actual_rate, consumption_date, planning_id))
    else:
        cursor.execute('''
            INSERT INTO actual_consumption (planning_id, actual_quantity, actual_rate, consumption_date)
            VALUES (?, ?, ?, ?)
        ''', (planning_id, actual_qty, actual_rate, consumption_date))
    
    conn.commit()
    conn.close()
    return True


# ============ INVENTORY CONTROL FUNCTIONS ============

def add_inventory_item(item_name: str, current_stock: float, minimum_stock: float,
                       daily_consumption: float, lead_time_days: int, safety_stock: float,
                       unit: str = "units") -> int:
    """Add an inventory control item"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO inventory_control 
            (item_name, current_stock, minimum_stock, daily_consumption, lead_time_days, safety_stock, unit)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (item_name, current_stock, minimum_stock, daily_consumption, lead_time_days, safety_stock, unit))
        conn.commit()
        item_id = cursor.lastrowid
        return item_id
    except sqlite3.IntegrityError:
        return -1  # Item already exists
    finally:
        conn.close()


def get_all_inventory_items() -> List[Dict]:
    """Get all inventory items"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM inventory_control ORDER BY item_name')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_inventory_item(item_name: str) -> Optional[Dict]:
    """Get inventory item by name"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM inventory_control WHERE item_name = ?', (item_name,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_inventory_item(item_id: int, current_stock: float, minimum_stock: float,
                          daily_consumption: float, lead_time_days: int, safety_stock: float,
                          unit: str = "units") -> bool:
    """Update an inventory item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE inventory_control 
        SET current_stock = ?, minimum_stock = ?, daily_consumption = ?, 
            lead_time_days = ?, safety_stock = ?, unit = ?, last_updated = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (current_stock, minimum_stock, daily_consumption, lead_time_days, safety_stock, unit, item_id))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def update_stock_level(item_name: str, new_stock: float) -> bool:
    """Update only the stock level for an item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE inventory_control 
        SET current_stock = ?, last_updated = CURRENT_TIMESTAMP
        WHERE item_name = ?
    ''', (new_stock, item_name))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def delete_inventory_item(item_id: int) -> bool:
    """Delete an inventory item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM inventory_control WHERE id = ?', (item_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


# ============ VARIANCE REPORT FUNCTIONS ============

def get_variance_report() -> List[Dict]:
    """Get variance report data"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            pp.order_id,
            pp.item_name,
            pp.planned_quantity,
            pp.planned_rate,
            pp.planned_amount,
            COALESCE(ac.actual_quantity, 0) as actual_quantity,
            COALESCE(ac.actual_rate, 0) as actual_rate,
            COALESCE(ac.actual_amount, 0) as actual_amount,
            COALESCE(ac.actual_amount, 0) - pp.planned_amount as variance
        FROM production_planning pp
        LEFT JOIN actual_consumption ac ON pp.id = ac.planning_id
        ORDER BY pp.order_id, pp.item_name
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_order_summary() -> List[Dict]:
    """Get order-wise summary"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT 
            o.order_id,
            o.order_date,
            o.description,
            SUM(pp.planned_amount) as total_planned_cost,
            SUM(COALESCE(ac.actual_amount, 0)) as total_actual_cost,
            SUM(COALESCE(ac.actual_amount, 0)) - SUM(pp.planned_amount) as total_variance
        FROM orders o
        LEFT JOIN production_planning pp ON o.order_id = pp.order_id
        LEFT JOIN actual_consumption ac ON pp.id = ac.planning_id
        GROUP BY o.order_id, o.order_date, o.description
        ORDER BY o.order_date DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Initialize database on module import
init_database()


# ============ PURCHASE ORDER FUNCTIONS ============

def generate_po_number() -> str:
    """Generate a unique PO number"""
    conn = get_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y%m%d')
    cursor.execute('''
        SELECT COUNT(*) FROM purchase_orders 
        WHERE po_number LIKE ?
    ''', (f'PO-{today}-%',))
    count = cursor.fetchone()[0]
    conn.close()
    return f"PO-{today}-{count + 1:03d}"


def create_purchase_order(item_name: str, quantity: float, unit_price: float = 0,
                          supplier: str = "", expected_delivery: str = "",
                          notes: str = "") -> Dict:
    """Create a new purchase order"""
    conn = get_connection()
    cursor = conn.cursor()
    
    po_number = generate_po_number()
    order_date = datetime.now().strftime('%Y-%m-%d')
    
    # If expected_delivery not provided, default to 7 days from now
    if not expected_delivery:
        expected_delivery = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
    
    total_amount = quantity * unit_price
    
    cursor.execute('''
        INSERT INTO purchase_orders 
        (po_number, item_name, quantity, unit, expected_rate, estimated_cost,
         order_date, expected_delivery, supplier_name, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (po_number, item_name, quantity, 'units', unit_price, total_amount,
          order_date, expected_delivery, supplier, notes))
    
    conn.commit()
    po_id = cursor.lastrowid
    conn.close()
    
    return {
        'id': po_id,
        'po_number': po_number,
        'item_name': item_name,
        'quantity': quantity,
        'unit_price': unit_price,
        'total_amount': total_amount,
        'order_date': order_date,
        'expected_delivery': expected_delivery,
        'status': 'Pending'
    }


def get_all_purchase_orders(status: str = None) -> List[Dict]:
    """Get all purchase orders, optionally filtered by status"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if status:
        cursor.execute('''
            SELECT * FROM purchase_orders 
            WHERE status = ? 
            ORDER BY order_date DESC
        ''', (status,))
    else:
        cursor.execute('SELECT * FROM purchase_orders ORDER BY order_date DESC')
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_pending_purchase_orders() -> List[Dict]:
    """Get pending purchase orders"""
    return get_all_purchase_orders(status='Pending')


def get_purchase_order(po_number: str) -> Optional[Dict]:
    """Get a specific purchase order"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM purchase_orders WHERE po_number = ?', (po_number,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_po_status(po_number: str, status: str, actual_delivery: str = None) -> bool:
    """Update purchase order status"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if actual_delivery:
        cursor.execute('''
            UPDATE purchase_orders 
            SET status = ?, actual_delivery = ?, updated_at = CURRENT_TIMESTAMP
            WHERE po_number = ?
        ''', (status, actual_delivery, po_number))
    else:
        cursor.execute('''
            UPDATE purchase_orders 
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE po_number = ?
        ''', (status, po_number))
    
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def mark_po_delivered(po_id: int, received_quantity: float = None) -> bool:
    """Mark PO as delivered and update stock"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get PO details by ID
    cursor.execute('SELECT * FROM purchase_orders WHERE id = ?', (po_id,))
    po = cursor.fetchone()
    
    if not po:
        conn.close()
        return False
    
    po = dict(po)
    po_number = po['po_number']
    actual_qty = received_quantity if received_quantity else po['quantity']
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Update PO status
    cursor.execute('''
        UPDATE purchase_orders 
        SET status = 'Delivered', actual_delivery = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (today, po_id))
    
    # Update inventory stock
    cursor.execute('''
        SELECT current_stock FROM inventory_control WHERE item_name = ?
    ''', (po['item_name'],))
    
    inventory = cursor.fetchone()
    if inventory:
        previous_stock = inventory['current_stock']
        new_stock = previous_stock + actual_qty
        
        cursor.execute('''
            UPDATE inventory_control 
            SET current_stock = ?, last_updated = CURRENT_TIMESTAMP
            WHERE item_name = ?
        ''', (new_stock, po['item_name']))
        
        # Log stock movement
        cursor.execute('''
            INSERT INTO stock_movements 
            (item_name, movement_type, quantity, previous_stock, new_stock, 
             reference_id, reference_type, notes)
            VALUES (?, 'IN', ?, ?, ?, ?, 'PO_DELIVERY', ?)
        ''', (po['item_name'], actual_qty, previous_stock, new_stock, 
              po_number, f"Delivery of PO {po_number}"))
    
    conn.commit()
    conn.close()
    return True


def check_overdue_pos() -> List[Dict]:
    """Check for overdue purchase orders"""
    conn = get_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    
    cursor.execute('''
        SELECT * FROM purchase_orders 
        WHERE status = 'Pending' AND expected_delivery < ?
        ORDER BY expected_delivery
    ''', (today,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def auto_check_deliveries() -> List[Dict]:
    """Check for POs that should be marked as delivered or delayed"""
    conn = get_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Find overdue POs and mark as Delayed
    cursor.execute('''
        UPDATE purchase_orders 
        SET status = 'Delayed', updated_at = CURRENT_TIMESTAMP
        WHERE status = 'Pending' AND expected_delivery < ?
    ''', (today,))
    
    delayed_count = cursor.rowcount
    conn.commit()
    
    # Get all delayed POs
    cursor.execute('''
        SELECT * FROM purchase_orders WHERE status = 'Delayed'
    ''')
    delayed_pos = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return delayed_pos


# ============ VARIANCE HISTORY FUNCTIONS ============

def save_variance_history(item_name: str, order_id: str, planned_amount: float,
                          actual_amount: float) -> int:
    """Save variance record for trend analysis"""
    conn = get_connection()
    cursor = conn.cursor()
    
    variance = actual_amount - planned_amount
    variance_pct = (variance / planned_amount * 100) if planned_amount > 0 else 0
    today = datetime.now().strftime('%Y-%m-%d')
    
    cursor.execute('''
        INSERT INTO variance_history 
        (item_name, order_id, planned_amount, actual_amount, variance, 
         variance_percentage, record_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (item_name, order_id, planned_amount, actual_amount, variance,
          variance_pct, today))
    
    conn.commit()
    record_id = cursor.lastrowid
    conn.close()
    return record_id


def get_variance_history(item_name: str = None, months: int = 6) -> List[Dict]:
    """Get variance history for trend analysis"""
    conn = get_connection()
    cursor = conn.cursor()
    
    start_date = (datetime.now() - timedelta(days=months*30)).strftime('%Y-%m-%d')
    
    if item_name:
        cursor.execute('''
            SELECT * FROM variance_history 
            WHERE item_name = ? AND record_date >= ?
            ORDER BY record_date DESC
        ''', (item_name, start_date))
    else:
        cursor.execute('''
            SELECT * FROM variance_history 
            WHERE record_date >= ?
            ORDER BY record_date DESC
        ''', (start_date,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_variance_trends() -> List[Dict]:
    """Get variance trends by item"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            item_name,
            COUNT(*) as record_count,
            AVG(variance) as avg_variance,
            AVG(variance_percentage) as avg_variance_pct,
            SUM(CASE WHEN variance > 0 THEN 1 ELSE 0 END) as loss_count,
            SUM(CASE WHEN variance < 0 THEN 1 ELSE 0 END) as profit_count,
            MIN(record_date) as first_record,
            MAX(record_date) as last_record
        FROM variance_history
        GROUP BY item_name
        ORDER BY avg_variance DESC
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ============ REORDER ALERT FUNCTIONS ============

def create_reorder_alert(item_name: str, alert_type: str, current_stock: float,
                         reorder_level: float, reorder_quantity: float,
                         days_until_stockout: float, risk_level: str) -> int:
    """Create a reorder alert record"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if active alert already exists for this item
    cursor.execute('''
        SELECT id FROM reorder_alerts 
        WHERE item_name = ? AND status = 'Active'
    ''', (item_name,))
    
    existing = cursor.fetchone()
    if existing:
        # Update existing alert
        cursor.execute('''
            UPDATE reorder_alerts
            SET current_stock = ?, reorder_level = ?, reorder_quantity = ?,
                days_until_stockout = ?, risk_level = ?, created_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (current_stock, reorder_level, reorder_quantity, 
              days_until_stockout, risk_level, existing['id']))
        conn.commit()
        conn.close()
        return existing['id']
    
    cursor.execute('''
        INSERT INTO reorder_alerts 
        (item_name, alert_type, current_stock, reorder_level, reorder_quantity,
         days_until_stockout, risk_level)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (item_name, alert_type, current_stock, reorder_level, reorder_quantity,
          days_until_stockout, risk_level))
    
    conn.commit()
    alert_id = cursor.lastrowid
    conn.close()
    return alert_id


def get_active_alerts() -> List[Dict]:
    """Get all active reorder alerts"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM reorder_alerts 
        WHERE status = 'Active'
        ORDER BY risk_level DESC, days_until_stockout ASC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def resolve_alert(alert_id: int) -> bool:
    """Mark an alert as resolved"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE reorder_alerts 
        SET status = 'Resolved', resolved_at = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (alert_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def resolve_alerts_for_item(item_name: str) -> bool:
    """Resolve all active alerts for an item (when stock replenished)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE reorder_alerts 
        SET status = 'Resolved', resolved_at = CURRENT_TIMESTAMP
        WHERE item_name = ? AND status = 'Active'
    ''', (item_name,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


# ============ STOCK MOVEMENT FUNCTIONS ============

def log_stock_movement(item_name: str, movement_type: str, quantity: float,
                       previous_stock: float, new_stock: float,
                       reference_id: str = None, reference_type: str = None,
                       notes: str = "") -> int:
    """Log a stock movement (IN/OUT/ADJUSTMENT)"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO stock_movements 
        (item_name, movement_type, quantity, previous_stock, new_stock,
         reference_id, reference_type, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (item_name, movement_type, quantity, previous_stock, new_stock,
          reference_id, reference_type, notes))
    
    conn.commit()
    movement_id = cursor.lastrowid
    conn.close()
    return movement_id


def get_stock_movements(item_name: str = None, days: int = 30, limit: int = None) -> List[Dict]:
    """Get stock movements history"""
    conn = get_connection()
    cursor = conn.cursor()
    
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
    
    if item_name:
        if limit:
            cursor.execute('''
                SELECT * FROM stock_movements 
                WHERE item_name = ? AND created_at >= ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (item_name, start_date, limit))
        else:
            cursor.execute('''
                SELECT * FROM stock_movements 
                WHERE item_name = ? AND created_at >= ?
                ORDER BY created_at DESC
            ''', (item_name, start_date))
    else:
        if limit:
            cursor.execute('''
                SELECT * FROM stock_movements 
                WHERE created_at >= ?
                ORDER BY created_at DESC
                LIMIT ?
            ''', (start_date, limit))
        else:
            cursor.execute('''
                SELECT * FROM stock_movements 
                WHERE created_at >= ?
                ORDER BY created_at DESC
            ''', (start_date,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def consume_stock(item_name: str, quantity: float, reference_id: str = None,
                  notes: str = "") -> Tuple[bool, float]:
    """Consume stock (decrease) and log movement"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT current_stock FROM inventory_control WHERE item_name = ?
    ''', (item_name,))
    
    inventory = cursor.fetchone()
    if not inventory:
        conn.close()
        return False, 0
    
    previous_stock = inventory['current_stock']
    new_stock = max(0, previous_stock - quantity)
    
    # Update stock
    cursor.execute('''
        UPDATE inventory_control 
        SET current_stock = ?, last_updated = CURRENT_TIMESTAMP
        WHERE item_name = ?
    ''', (new_stock, item_name))
    
    # Log movement
    cursor.execute('''
        INSERT INTO stock_movements 
        (item_name, movement_type, quantity, previous_stock, new_stock,
         reference_id, reference_type, notes)
        VALUES (?, 'OUT', ?, ?, ?, ?, 'CONSUMPTION', ?)
    ''', (item_name, quantity, previous_stock, new_stock, reference_id, notes))
    
    conn.commit()
    conn.close()
    return True, new_stock


# ============ VENDOR FUNCTIONS ============

def generate_vendor_code() -> str:
    """Generate a unique vendor code"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM vendors')
    count = cursor.fetchone()[0]
    conn.close()
    return f"VND-{count + 1:04d}"


def add_vendor(vendor_name: str, contact_person: str = "", email: str = "",
               phone: str = "", address: str = "", city: str = "",
               state: str = "", pincode: str = "", gst_number: str = "",
               pan_number: str = "", payment_terms: str = "30 days",
               notes: str = "") -> Dict:
    """Add a new vendor"""
    conn = get_connection()
    cursor = conn.cursor()
    
    vendor_code = generate_vendor_code()
    
    try:
        cursor.execute('''
            INSERT INTO vendors 
            (vendor_code, vendor_name, contact_person, email, phone, address,
             city, state, pincode, gst_number, pan_number, payment_terms, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (vendor_code, vendor_name, contact_person, email, phone, address,
              city, state, pincode, gst_number, pan_number, payment_terms, notes))
        
        conn.commit()
        vendor_id = cursor.lastrowid
        conn.close()
        
        return {
            'id': vendor_id,
            'vendor_code': vendor_code,
            'vendor_name': vendor_name,
            'success': True
        }
    except Exception as e:
        conn.close()
        return {'success': False, 'error': str(e)}


def get_all_vendors(status: str = None) -> List[Dict]:
    """Get all vendors, optionally filtered by status"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if status:
        cursor.execute('''
            SELECT * FROM vendors WHERE status = ? ORDER BY vendor_name
        ''', (status,))
    else:
        cursor.execute('SELECT * FROM vendors ORDER BY vendor_name')
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_vendor(vendor_id: int) -> Optional[Dict]:
    """Get a specific vendor by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM vendors WHERE id = ?', (vendor_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_vendor_by_code(vendor_code: str) -> Optional[Dict]:
    """Get a specific vendor by code"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM vendors WHERE vendor_code = ?', (vendor_code,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_vendor(vendor_id: int, **kwargs) -> bool:
    """Update vendor details"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Build dynamic update query
    allowed_fields = ['vendor_name', 'contact_person', 'email', 'phone', 'address',
                      'city', 'state', 'pincode', 'gst_number', 'pan_number',
                      'payment_terms', 'rating', 'status', 'notes']
    
    updates = []
    values = []
    for field in allowed_fields:
        if field in kwargs:
            updates.append(f"{field} = ?")
            values.append(kwargs[field])
    
    if not updates:
        conn.close()
        return False
    
    values.append(vendor_id)
    query = f"UPDATE vendors SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
    
    cursor.execute(query, values)
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def delete_vendor(vendor_id: int) -> bool:
    """Delete a vendor (set status to Inactive)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE vendors SET status = 'Inactive', updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    ''', (vendor_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def get_active_vendors() -> List[Dict]:
    """Get active vendors for dropdowns"""
    return get_all_vendors(status='Active')


def search_vendors(search_term: str) -> List[Dict]:
    """Search vendors by name, code, or contact"""
    conn = get_connection()
    cursor = conn.cursor()
    
    search_pattern = f"%{search_term}%"
    cursor.execute('''
        SELECT * FROM vendors 
        WHERE vendor_name LIKE ? OR vendor_code LIKE ? OR contact_person LIKE ?
        ORDER BY vendor_name
    ''', (search_pattern, search_pattern, search_pattern))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ============ EMAIL SETTINGS FUNCTIONS ============

def save_email_settings(
    smtp_server: str,
    smtp_port: int,
    sender_email: str,
    sender_password: str,
    recipient_emails: str,
    is_enabled: bool = True,
    auto_send_reorder_alerts: bool = True,
    auto_send_po_updates: bool = True
) -> bool:
    """Save or update email settings"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if settings exist
    cursor.execute('SELECT id FROM email_settings LIMIT 1')
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute('''
            UPDATE email_settings SET 
                smtp_server = ?, smtp_port = ?, sender_email = ?, 
                sender_password = ?, recipient_emails = ?, is_enabled = ?,
                auto_send_reorder_alerts = ?, auto_send_po_updates = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (smtp_server, smtp_port, sender_email, sender_password, 
              recipient_emails, int(is_enabled), int(auto_send_reorder_alerts),
              int(auto_send_po_updates), existing[0]))
    else:
        cursor.execute('''
            INSERT INTO email_settings 
            (smtp_server, smtp_port, sender_email, sender_password, recipient_emails, 
             is_enabled, auto_send_reorder_alerts, auto_send_po_updates)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (smtp_server, smtp_port, sender_email, sender_password, 
              recipient_emails, int(is_enabled), int(auto_send_reorder_alerts),
              int(auto_send_po_updates)))
    
    conn.commit()
    conn.close()
    return True


def get_email_settings() -> Optional[Dict]:
    """Get email settings"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM email_settings LIMIT 1')
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def is_email_enabled() -> bool:
    """Check if email notifications are enabled"""
    settings = get_email_settings()
    return settings is not None and settings.get('is_enabled', 0) == 1


def update_last_alert_sent():
    """Update the last alert sent timestamp"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE email_settings SET last_alert_sent = CURRENT_TIMESTAMP')
    conn.commit()
    conn.close()


def log_notification(
    notification_type: str,
    recipient_email: str,
    subject: str = None,
    item_name: str = None,
    status: str = 'Sent',
    error_message: str = None
) -> int:
    """Log a sent notification"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO notification_log 
        (notification_type, recipient_email, subject, item_name, status, error_message)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (notification_type, recipient_email, subject, item_name, status, error_message))
    
    conn.commit()
    log_id = cursor.lastrowid
    conn.close()
    return log_id


def get_notification_logs(limit: int = 50) -> List[Dict]:
    """Get recent notification logs"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM notification_log 
        ORDER BY created_at DESC 
        LIMIT ?
    ''', (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_items_below_reorder_level() -> List[Dict]:
    """Get all inventory items that are at or below reorder level
    
    Reorder Level = (Daily Consumption × Lead Time) + Safety Stock
    (matches the calculations module formula)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT 
            item_name,
            current_stock,
            minimum_stock,
            safety_stock,
            daily_consumption,
            lead_time_days,
            unit,
            ((daily_consumption * lead_time_days) + safety_stock) as reorder_level,
            CASE 
                WHEN daily_consumption > 0 
                THEN ROUND(current_stock / daily_consumption, 1)
                ELSE 999 
            END as days_until_stockout,
            ((daily_consumption * lead_time_days) + safety_stock) - current_stock as reorder_quantity
        FROM inventory_control
        WHERE current_stock <= ((daily_consumption * lead_time_days) + safety_stock)
        ORDER BY 
            CASE WHEN daily_consumption > 0 THEN current_stock / daily_consumption ELSE 999 END ASC
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_unsent_reorder_alerts() -> List[Dict]:
    """Get items needing reorder that haven't been alerted recently (within 24 hours)
    
    Reorder Level = (Daily Consumption × Lead Time) + Safety Stock
    (matches the calculations module formula)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Get items below reorder level that weren't alerted in last 24 hours
    cursor.execute('''
        SELECT ic.item_name, ic.current_stock, ic.minimum_stock, ic.safety_stock,
               ic.daily_consumption, ic.lead_time_days, ic.unit,
               ((ic.daily_consumption * ic.lead_time_days) + ic.safety_stock) as reorder_level
        FROM inventory_control ic
        WHERE ic.current_stock <= ((ic.daily_consumption * ic.lead_time_days) + ic.safety_stock)
        AND ic.item_name NOT IN (
            SELECT DISTINCT item_name FROM notification_log 
            WHERE notification_type = 'REORDER_ALERT' 
            AND status = 'Sent'
            AND created_at > datetime('now', '-24 hours')
            AND item_name IS NOT NULL
        )
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
