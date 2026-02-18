"""
Notification module for Inventory Reorder Prediction System
Handles Email, Dashboard alerts, and Report generation
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime
import os


@dataclass
class EmailConfig:
    """Email server configuration"""
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    sender_email: str = ""
    sender_password: str = ""  # App password for Gmail
    recipient_emails: List[str] = None
    
    def __post_init__(self):
        if self.recipient_emails is None:
            self.recipient_emails = []


@dataclass
class AlertNotification:
    """Structure for alert notifications"""
    alert_type: str  # REORDER, LOW_STOCK, DELAYED_PO, PRODUCTION_RISK
    item_name: str
    message: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


def create_reorder_alert_email(items: List[Dict]) -> str:
    """Create HTML email body for reorder alerts"""
    
    # Build rows first
    rows = ""
    for item in items:
        urgency_class = item.get('urgency', 'normal').lower()
        rows += f"""
        <tr class="{urgency_class}">
            <td>{item.get('item_name', 'Unknown')}</td>
            <td>{item.get('current_stock', 0)} {item.get('unit', 'units')}</td>
            <td>{item.get('reorder_level', 0)} {item.get('unit', 'units')}</td>
            <td>{item.get('reorder_quantity', 0)} {item.get('unit', 'units')}</td>
            <td><strong>{item.get('urgency', 'NORMAL')}</strong></td>
        </tr>
        """
    
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    count = len(items)
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .header {{ background-color: #dc3545; color: white; padding: 20px; }}
            .content {{ padding: 20px; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
            th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
            th {{ background-color: #343a40; color: white; }}
            .critical {{ background-color: #f8d7da; color: #721c24; }}
            .high {{ background-color: #fff3cd; color: #856404; }}
            .normal {{ background-color: #d4edda; color: #155724; }}
            .footer {{ padding: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>⚠️ Inventory Reorder Alert</h1>
            <p>The following items require immediate attention</p>
        </div>
        <div class="content">
            <p><strong>Date:</strong> {date_str}</p>
            <p><strong>Total Items Requiring Reorder:</strong> {count}</p>
            
            <table>
                <tr>
                    <th>Item Name</th>
                    <th>Current Stock</th>
                    <th>Reorder Level</th>
                    <th>Reorder Quantity</th>
                    <th>Urgency</th>
                </tr>
                {rows}
            </table>
            
            <h3>Recommended Actions:</h3>
            <ul>
                <li>Review and confirm reorder quantities</li>
                <li>Generate Purchase Orders for critical items first</li>
                <li>Contact suppliers for lead time confirmation</li>
                <li>Update inventory system once orders are placed</li>
            </ul>
        </div>
        <div class="footer">
            <p>This is an automated message from the Inventory Reorder Prediction System.</p>
            <p>Do not reply to this email.</p>
        </div>
    </body>
    </html>
    """
    
    return html


def create_po_status_email(pending_pos: List[Dict], overdue_pos: List[Dict]) -> str:
    """Create HTML email body for PO status report"""
    
    # Overdue section
    overdue_section = ""
    if overdue_pos:
        overdue_rows = ""
        for po in overdue_pos:
            overdue_rows += f"""
            <tr class="overdue">
                <td>{po.get('po_number', '')}</td>
                <td>{po.get('item_name', '')}</td>
                <td>{po.get('quantity', 0)}</td>
                <td>{po.get('order_date', '')}</td>
                <td>{po.get('expected_delivery', '')}</td>
                <td style="color: red;"><strong>{po.get('days_overdue', 0)} days overdue</strong></td>
            </tr>
            """
        overdue_section = f"""
        <div class="warning-header">
            <h3>⚠️ OVERDUE ORDERS ({len(overdue_pos)})</h3>
        </div>
        <table>
            <tr>
                <th>PO Number</th>
                <th>Item</th>
                <th>Quantity</th>
                <th>Order Date</th>
                <th>Expected Delivery</th>
                <th>Status</th>
            </tr>
            {overdue_rows}
        </table>
        """
    
    # Pending rows
    pending_rows = ""
    for po in pending_pos:
        expected = datetime.strptime(po.get('expected_delivery', ''), '%Y-%m-%d') if po.get('expected_delivery') else None
        days_remaining = (expected - datetime.now()).days if expected else 0
        pending_rows += f"""
        <tr class="pending">
            <td>{po.get('po_number', '')}</td>
            <td>{po.get('item_name', '')}</td>
            <td>{po.get('quantity', 0)}</td>
            <td>{po.get('order_date', '')}</td>
            <td>{po.get('expected_delivery', '')}</td>
            <td>{days_remaining} days</td>
        </tr>
        """
    
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    pending_count = len(pending_pos)
    pending_rows_html = pending_rows if pending_rows else "<tr><td colspan='6'>No pending orders</td></tr>"
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .header {{ background-color: #007bff; color: white; padding: 20px; }}
            .warning-header {{ background-color: #dc3545; color: white; padding: 10px; margin-top: 20px; }}
            .content {{ padding: 20px; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 10px; }}
            th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
            th {{ background-color: #343a40; color: white; }}
            .overdue {{ background-color: #f8d7da; }}
            .pending {{ background-color: #fff3cd; }}
            .footer {{ padding: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>📦 Purchase Order Status Report</h1>
            <p>Daily PO tracking summary</p>
        </div>
        <div class="content">
            <p><strong>Report Date:</strong> {date_str}</p>
            
            {overdue_section}
            
            <h3>Pending Orders ({pending_count})</h3>
            <table>
                <tr>
                    <th>PO Number</th>
                    <th>Item</th>
                    <th>Quantity</th>
                    <th>Order Date</th>
                    <th>Expected Delivery</th>
                    <th>Days Remaining</th>
                </tr>
                {pending_rows_html}
            </table>
        </div>
        <div class="footer">
            <p>This is an automated message from the Inventory Reorder Prediction System.</p>
        </div>
    </body>
    </html>
    """
    
    return html


def create_production_risk_email(risks: List[Dict]) -> str:
    """Create HTML email body for production risk alerts"""
    
    rows = ""
    total_downtime = 0
    total_loss = 0
    
    for risk in risks:
        if risk.get('risk_level', 'NONE') != 'NONE':
            risk_class = risk.get('risk_level', '').lower()
            days_of_stock = risk.get('current_stock', 0) / risk.get('daily_consumption', 1) if risk.get('daily_consumption', 0) > 0 else 999
            downtime = risk.get('estimated_downtime_days', 0)
            loss = risk.get('estimated_loss_amount', 0)
            total_downtime += downtime
            total_loss += loss
            
            rows += f"""
            <tr>
                <td>{risk.get('item_name', '')}</td>
                <td>{risk.get('current_stock', 0)}</td>
                <td>{risk.get('daily_consumption', 0)}</td>
                <td>{days_of_stock:.1f}</td>
                <td class="{risk_class}"><strong>{risk.get('risk_level', '')}</strong></td>
                <td>{downtime:.1f} days</td>
                <td>₹{loss:,.2f}</td>
            </tr>
            """
    
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_at_risk = len([r for r in risks if r.get('risk_level', 'NONE') != 'NONE'])
    total_downtime_str = f"{total_downtime:.1f}"
    rows_html = rows if rows else "<tr><td colspan='7'>No items at risk</td></tr>"
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .header {{ background-color: #dc3545; color: white; padding: 20px; }}
            .content {{ padding: 20px; }}
            .risk-summary {{ background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 10px; }}
            th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
            th {{ background-color: #343a40; color: white; }}
            .critical {{ background-color: #dc3545; color: white; }}
            .high {{ background-color: #fd7e14; color: white; }}
            .medium {{ background-color: #ffc107; color: black; }}
            .low {{ background-color: #28a745; color: white; }}
            .footer {{ padding: 20px; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🚨 Production Risk Alert</h1>
            <p>Items at risk of causing production stoppage</p>
        </div>
        <div class="content">
            <p><strong>Alert Time:</strong> {date_str}</p>
            
            <div class="risk-summary">
                <h3>Risk Summary</h3>
                <p><strong>Total Items at Risk:</strong> {total_at_risk}</p>
                <p><strong>Estimated Total Downtime:</strong> {total_downtime_str} days</p>
                <p><strong>Estimated Loss:</strong> ₹{total_loss:,.2f}</p>
            </div>
            
            <table>
                <tr>
                    <th>Item</th>
                    <th>Current Stock</th>
                    <th>Daily Usage</th>
                    <th>Days of Stock</th>
                    <th>Risk Level</th>
                    <th>Est. Downtime</th>
                    <th>Est. Loss</th>
                </tr>
                {rows_html}
            </table>
            
            <h3>Immediate Actions Required:</h3>
            <ol>
                <li>Contact suppliers for emergency delivery of CRITICAL items</li>
                <li>Consider alternative suppliers for faster delivery</li>
                <li>Evaluate production schedule adjustments</li>
                <li>Update safety stock levels to prevent future risks</li>
            </ol>
        </div>
        <div class="footer">
            <p>This is an automated alert from the Inventory Reorder Prediction System.</p>
        </div>
    </body>
    </html>
    """
    
    return html


def send_email(config: EmailConfig, subject: str, html_body: str, 
               attachment_path: Optional[str] = None) -> Dict:
    """
    Send email notification
    
    Returns:
        dict with 'success' boolean and 'message' string
    """
    if not config.sender_email or not config.sender_password:
        return {
            'success': False,
            'message': 'Email configuration incomplete. Please set sender email and password.'
        }
    
    if not config.recipient_emails:
        return {
            'success': False,
            'message': 'No recipient emails configured.'
        }
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = config.sender_email
        msg['To'] = ', '.join(config.recipient_emails)
        
        # Attach HTML body
        html_part = MIMEText(html_body, 'html')
        msg.attach(html_part)
        
        # Attach file if provided
        if attachment_path and os.path.exists(attachment_path):
            with open(attachment_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename={os.path.basename(attachment_path)}'
                )
                msg.attach(part)
        
        # Connect and send
        with smtplib.SMTP(config.smtp_server, config.smtp_port) as server:
            server.starttls()
            server.login(config.sender_email, config.sender_password)
            server.sendmail(
                config.sender_email,
                config.recipient_emails,
                msg.as_string()
            )
        
        return {
            'success': True,
            'message': f'Email sent successfully to {len(config.recipient_emails)} recipient(s)'
        }
        
    except smtplib.SMTPAuthenticationError:
        return {
            'success': False,
            'message': 'Authentication failed. Check email and app password.'
        }
    except smtplib.SMTPException as e:
        return {
            'success': False,
            'message': f'SMTP error: {str(e)}'
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'Error sending email: {str(e)}'
        }


def get_dashboard_alerts(inventory_data: List[Dict], pending_pos: List[Dict],
                         overdue_pos: List[Dict], production_risks: List[Dict]) -> List[AlertNotification]:
    """
    Generate dashboard alert notifications
    
    Returns list of alerts sorted by severity
    """
    alerts = []
    
    # Check inventory levels
    for item in inventory_data:
        current = item.get('current_stock', 0)
        reorder = item.get('reorder_level', 0)
        
        if current == 0:
            alerts.append(AlertNotification(
                alert_type='REORDER',
                item_name=item.get('item_name', 'Unknown'),
                message=f"OUT OF STOCK! Immediate reorder required.",
                severity='CRITICAL'
            ))
        elif current <= reorder:
            alerts.append(AlertNotification(
                alert_type='LOW_STOCK',
                item_name=item.get('item_name', 'Unknown'),
                message=f"Stock at {current} units, below reorder level of {reorder}",
                severity='HIGH'
            ))
    
    # Check overdue POs
    for po in overdue_pos:
        alerts.append(AlertNotification(
            alert_type='DELAYED_PO',
            item_name=po.get('item_name', 'Unknown'),
            message=f"PO {po.get('po_number', '')} is {po.get('days_overdue', 0)} days overdue",
            severity='HIGH'
        ))
    
    # Check production risks
    for risk in production_risks:
        if risk.get('risk_level') == 'CRITICAL':
            alerts.append(AlertNotification(
                alert_type='PRODUCTION_RISK',
                item_name=risk.get('item_name', 'Unknown'),
                message=f"Production halt risk! Est. loss: ₹{risk.get('estimated_loss_amount', 0):,.0f}",
                severity='CRITICAL'
            ))
        elif risk.get('risk_level') == 'HIGH':
            alerts.append(AlertNotification(
                alert_type='PRODUCTION_RISK',
                item_name=risk.get('item_name', 'Unknown'),
                message=f"High production risk. {risk.get('estimated_downtime_days', 0):.1f} days at risk.",
                severity='HIGH'
            ))
    
    # Sort by severity
    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
    alerts.sort(key=lambda x: severity_order.get(x.severity, 4))
    
    return alerts


def format_alert_for_display(alert: AlertNotification) -> Dict:
    """Format alert for UI display"""
    colors = {
        'CRITICAL': '#dc3545',
        'HIGH': '#fd7e14',
        'MEDIUM': '#ffc107',
        'LOW': '#28a745'
    }
    
    icons = {
        'REORDER': '🔴',
        'LOW_STOCK': '🟡',
        'DELAYED_PO': '📦',
        'PRODUCTION_RISK': '🚨'
    }
    
    return {
        'icon': icons.get(alert.alert_type, '⚠️'),
        'color': colors.get(alert.severity, '#6c757d'),
        'title': f"{alert.item_name}",
        'message': alert.message,
        'severity': alert.severity,
        'type': alert.alert_type,
        'time': alert.timestamp.strftime("%H:%M")
    }


def check_and_send_reorder_alerts(force: bool = False) -> Dict:
    """
    Automatically check inventory levels and send email alerts for items
    that are below reorder level. Only sends alerts for items that haven't
    been alerted in the last 24 hours (unless force=True).
    
    Args:
        force: If True, send alerts even for items already alerted in last 24 hours
    
    Returns:
        dict with 'success', 'message', 'items_alerted' count
    """
    # Import database functions here to avoid circular imports
    from database import (
        get_email_settings, is_email_enabled, get_unsent_reorder_alerts,
        get_items_below_reorder_level, log_notification, update_last_alert_sent
    )
    
    # Check if email is enabled
    if not is_email_enabled():
        return {
            'success': False,
            'message': 'Email notifications are disabled',
            'items_alerted': 0
        }
    
    # Get email settings
    settings = get_email_settings()
    if not settings:
        return {
            'success': False,
            'message': 'Email settings not configured',
            'items_alerted': 0
        }
    
    # Check if auto reorder alerts are enabled
    if not settings.get('auto_send_reorder_alerts', 1):
        return {
            'success': False,
            'message': 'Automatic reorder alerts are disabled',
            'items_alerted': 0
        }
    
    # Get items that need alerts
    if force:
        # Force mode: get ALL items below reorder level
        items_to_alert = get_items_below_reorder_level()
    else:
        # Normal mode: only items not alerted in last 24 hours
        items_to_alert = get_unsent_reorder_alerts()
    
    if not items_to_alert:
        # Check if there are items that were already alerted
        all_items = get_items_below_reorder_level()
        if all_items:
            return {
                'success': True,
                'message': f'{len(all_items)} item(s) need reorder but were already alerted in the last 24 hours. Use "Force Send" to re-alert.',
                'items_alerted': 0,
                'already_alerted': len(all_items)
            }
        return {
            'success': True,
            'message': 'All inventory items are above reorder level',
            'items_alerted': 0
        }
    
    # Create email config
    config = EmailConfig(
        smtp_server=settings.get('smtp_server', 'smtp.gmail.com'),
        smtp_port=settings.get('smtp_port', 587),
        sender_email=settings.get('sender_email', ''),
        sender_password=settings.get('sender_password', ''),
        recipient_emails=[email.strip() for email in settings.get('recipient_emails', '').split(',') if email.strip()]
    )
    
    # Prepare items for email
    email_items = []
    for item in items_to_alert:
        reorder_level = item.get('reorder_level', 0)
        current_stock = item.get('current_stock', 0)
        daily_consumption = item.get('daily_consumption', 0)
        lead_time = item.get('lead_time_days', 1)
        
        # Calculate reorder quantity
        reorder_qty = max(0, (reorder_level + (daily_consumption * lead_time)) - current_stock)
        
        # Determine urgency
        if current_stock == 0:
            urgency = 'CRITICAL'
        elif daily_consumption > 0 and (current_stock / daily_consumption) < 3:
            urgency = 'CRITICAL'
        elif current_stock < item.get('minimum_stock', 0):
            urgency = 'HIGH'
        else:
            urgency = 'NORMAL'
        
        email_items.append({
            'item_name': item.get('item_name', 'Unknown'),
            'current_stock': current_stock,
            'reorder_level': reorder_level,
            'reorder_quantity': reorder_qty,
            'unit': item.get('unit', 'units'),
            'urgency': urgency
        })
    
    # Sort by urgency
    urgency_order = {'CRITICAL': 0, 'HIGH': 1, 'NORMAL': 2}
    email_items.sort(key=lambda x: urgency_order.get(x['urgency'], 3))
    
    # Create and send email
    html_body = create_reorder_alert_email(email_items)
    subject = f"⚠️ Inventory Reorder Alert - {len(email_items)} Items Need Attention"
    
    result = send_email(config, subject, html_body)
    
    # Log the notification for each item
    for item in email_items:
        log_notification(
            notification_type='REORDER_ALERT',
            recipient_email=settings.get('recipient_emails', ''),
            subject=subject,
            item_name=item['item_name'],
            status='Sent' if result['success'] else 'Failed',
            error_message=None if result['success'] else result['message']
        )
    
    # Update last alert timestamp
    if result['success']:
        update_last_alert_sent()
    
    return {
        'success': result['success'],
        'message': result['message'],
        'items_alerted': len(email_items) if result['success'] else 0
    }


def send_manual_reorder_alert(items: List[Dict]) -> Dict:
    """
    Manually send reorder alert for specific items (called from UI)
    
    Args:
        items: List of item dictionaries with stock info
        
    Returns:
        dict with 'success', 'message'
    """
    from database import get_email_settings, is_email_enabled, log_notification
    
    if not is_email_enabled():
        return {
            'success': False,
            'message': 'Email notifications are disabled. Enable them in Settings.'
        }
    
    settings = get_email_settings()
    if not settings:
        return {
            'success': False,
            'message': 'Email settings not configured. Configure in Settings.'
        }
    
    config = EmailConfig(
        smtp_server=settings.get('smtp_server', 'smtp.gmail.com'),
        smtp_port=settings.get('smtp_port', 587),
        sender_email=settings.get('sender_email', ''),
        sender_password=settings.get('sender_password', ''),
        recipient_emails=[email.strip() for email in settings.get('recipient_emails', '').split(',') if email.strip()]
    )
    
    html_body = create_reorder_alert_email(items)
    subject = f"⚠️ Inventory Reorder Alert - {len(items)} Items Need Attention"
    
    result = send_email(config, subject, html_body)
    
    # Log notification
    for item in items:
        log_notification(
            notification_type='REORDER_ALERT',
            recipient_email=settings.get('recipient_emails', ''),
            subject=subject,
            item_name=item.get('item_name', 'Unknown'),
            status='Sent' if result['success'] else 'Failed',
            error_message=None if result['success'] else result['message']
        )
    
    return result


def test_email_connection() -> Dict:
    """
    Test email connection with current settings
    
    Returns:
        dict with 'success' and 'message'
    """
    from database import get_email_settings
    
    settings = get_email_settings()
    if not settings:
        return {
            'success': False,
            'message': 'Email settings not configured'
        }
    
    config = EmailConfig(
        smtp_server=settings.get('smtp_server', 'smtp.gmail.com'),
        smtp_port=settings.get('smtp_port', 587),
        sender_email=settings.get('sender_email', ''),
        sender_password=settings.get('sender_password', ''),
        recipient_emails=[email.strip() for email in settings.get('recipient_emails', '').split(',') if email.strip()]
    )
    
    # Send test email
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; padding: 20px;">
        <div style="background-color: #28a745; color: white; padding: 20px; border-radius: 5px;">
            <h2>✅ Test Email Successful!</h2>
        </div>
        <div style="padding: 20px;">
            <p>This is a test email from the Inventory Reorder Prediction System.</p>
            <p>If you received this email, your email settings are configured correctly.</p>
            <p><strong>Sent at:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        </div>
    </body>
    </html>
    """
    
    result = send_email(config, "✅ Test - Inventory System Email Configuration", html_body)
    return result
