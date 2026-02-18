"""
Reports module for Inventory Reorder Prediction System
Handles PDF and CSV report generation
"""

import csv
import io
from datetime import datetime
from typing import List, Dict, Optional
import base64


def generate_csv_report(data: List[Dict], report_type: str = "inventory") -> str:
    """
    Generate CSV report from data
    
    Args:
        data: List of dictionaries containing report data
        report_type: Type of report (inventory, variance, purchase_orders, alerts)
    
    Returns:
        CSV string content
    """
    if not data:
        return ""
    
    output = io.StringIO()
    
    # Get headers from first row
    headers = list(data[0].keys())
    
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    writer.writerows(data)
    
    return output.getvalue()


def generate_inventory_csv(inventory_data: List[Dict]) -> str:
    """Generate inventory status CSV report"""
    
    report_data = []
    for item in inventory_data:
        report_data.append({
            'Item Name': item.get('item_name', ''),
            'Current Stock': item.get('current_stock', 0),
            'Unit': item.get('unit', 'units'),
            'Reorder Level': item.get('reorder_level', 0),
            'Reorder Quantity': item.get('reorder_quantity', 0),
            'Status': 'Reorder Now' if item.get('current_stock', 0) <= item.get('reorder_level', 0) else 'Adequate',
            'Last Updated': item.get('last_updated', datetime.now().strftime('%Y-%m-%d'))
        })
    
    return generate_csv_report(report_data)


def generate_variance_csv(variance_data: List[Dict]) -> str:
    """Generate variance analysis CSV report"""
    
    report_data = []
    for item in variance_data:
        report_data.append({
            'Item Name': item.get('item_name', ''),
            'Planned Quantity': item.get('planned_qty', 0),
            'Planned Rate': item.get('planned_rate', 0),
            'Planned Amount': item.get('planned_amount', 0),
            'Actual Quantity': item.get('actual_qty', 0),
            'Actual Rate': item.get('actual_rate', 0),
            'Actual Amount': item.get('actual_amount', 0),
            'Variance': item.get('variance', 0),
            'Variance %': item.get('variance_percentage', 0),
            'Status': item.get('status', ''),
            'Date': item.get('date', datetime.now().strftime('%Y-%m-%d'))
        })
    
    return generate_csv_report(report_data)


def generate_po_csv(po_data: List[Dict]) -> str:
    """Generate purchase orders CSV report"""
    
    report_data = []
    for po in po_data:
        report_data.append({
            'PO Number': po.get('po_number', ''),
            'Item Name': po.get('item_name', ''),
            'Quantity': po.get('quantity', 0),
            'Unit Price': po.get('unit_price', 0),
            'Total Amount': po.get('total_amount', 0),
            'Supplier': po.get('supplier', ''),
            'Order Date': po.get('order_date', ''),
            'Expected Delivery': po.get('expected_delivery', ''),
            'Actual Delivery': po.get('actual_delivery', ''),
            'Status': po.get('status', '')
        })
    
    return generate_csv_report(report_data)


def generate_alerts_csv(alerts_data: List[Dict]) -> str:
    """Generate alerts history CSV report"""
    
    report_data = []
    for alert in alerts_data:
        report_data.append({
            'Alert Type': alert.get('alert_type', ''),
            'Item Name': alert.get('item_name', ''),
            'Message': alert.get('message', ''),
            'Risk Level': alert.get('risk_level', ''),
            'Created Date': alert.get('created_date', ''),
            'Resolved Date': alert.get('resolved_date', ''),
            'Status': 'Resolved' if alert.get('resolved_date') else 'Active'
        })
    
    return generate_csv_report(report_data)


def generate_production_risk_csv(risk_data: List[Dict]) -> str:
    """Generate production risk assessment CSV report"""
    
    report_data = []
    for risk in risk_data:
        report_data.append({
            'Item Name': risk.get('item_name', ''),
            'Current Stock': risk.get('current_stock', 0),
            'Daily Consumption': risk.get('daily_consumption', 0),
            'Lead Time (Days)': risk.get('lead_time_days', 0),
            'Stock Needed': risk.get('stock_needed_for_lead_time', 0),
            'Stock Deficit': risk.get('stock_deficit', 0),
            'Risk Level': risk.get('risk_level', ''),
            'Est. Downtime (Days)': risk.get('estimated_downtime_days', 0),
            'Est. Loss (₹)': risk.get('estimated_loss_amount', 0),
            'Recommendation': risk.get('recommendation', '')
        })
    
    return generate_csv_report(report_data)


def generate_html_report(title: str, sections: List[Dict]) -> str:
    """
    Generate formatted HTML report
    
    Args:
        title: Report title
        sections: List of section dictionaries with 'heading', 'data', and optional 'columns'
    
    Returns:
        HTML string
    """
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
        <style>
            body {{
                font-family: 'Segoe UI', Arial, sans-serif;
                margin: 40px;
                color: #333;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px;
                margin-bottom: 30px;
            }}
            .header h1 {{
                margin: 0;
                font-size: 28px;
            }}
            .header p {{
                margin: 10px 0 0 0;
                opacity: 0.9;
            }}
            .section {{
                margin-bottom: 30px;
                background: #fff;
                border-radius: 8px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                overflow: hidden;
            }}
            .section-header {{
                background: #f8f9fa;
                padding: 15px 20px;
                border-bottom: 1px solid #e9ecef;
            }}
            .section-header h2 {{
                margin: 0;
                font-size: 18px;
                color: #495057;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            th {{
                background: #343a40;
                color: white;
                padding: 12px 15px;
                text-align: left;
                font-weight: 600;
            }}
            td {{
                padding: 12px 15px;
                border-bottom: 1px solid #e9ecef;
            }}
            tr:hover {{
                background: #f8f9fa;
            }}
            .status-critical {{
                background: #dc3545;
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            .status-high {{
                background: #fd7e14;
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            .status-medium {{
                background: #ffc107;
                color: black;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            .status-low {{
                background: #28a745;
                color: white;
                padding: 4px 8px;
                border-radius: 4px;
                font-size: 12px;
            }}
            .summary-box {{
                display: inline-block;
                background: #f8f9fa;
                padding: 15px 25px;
                border-radius: 8px;
                margin: 10px;
                text-align: center;
            }}
            .summary-box .value {{
                font-size: 32px;
                font-weight: bold;
                color: #495057;
            }}
            .summary-box .label {{
                font-size: 14px;
                color: #6c757d;
            }}
            .footer {{
                text-align: center;
                padding: 20px;
                color: #6c757d;
                font-size: 12px;
            }}
            @media print {{
                body {{ margin: 20px; }}
                .section {{ box-shadow: none; border: 1px solid #ddd; }}
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>{title}</h1>
            <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    """
    
    for section in sections:
        heading = section.get('heading', '')
        data = section.get('data', [])
        columns = section.get('columns', list(data[0].keys()) if data else [])
        
        html += f"""
        <div class="section">
            <div class="section-header">
                <h2>{heading}</h2>
            </div>
            <table>
                <thead>
                    <tr>
        """
        
        for col in columns:
            html += f"<th>{col}</th>"
        
        html += """
                    </tr>
                </thead>
                <tbody>
        """
        
        for row in data:
            html += "<tr>"
            for col in columns:
                value = row.get(col, '')
                # Apply status styling
                if col.lower() in ['status', 'risk level', 'urgency']:
                    status_class = str(value).lower().replace(' ', '-')
                    if 'critical' in status_class or 'reorder' in status_class:
                        html += f'<td><span class="status-critical">{value}</span></td>'
                    elif 'high' in status_class:
                        html += f'<td><span class="status-high">{value}</span></td>'
                    elif 'medium' in status_class or 'low stock' in status_class:
                        html += f'<td><span class="status-medium">{value}</span></td>'
                    elif 'low' in status_class or 'adequate' in status_class:
                        html += f'<td><span class="status-low">{value}</span></td>'
                    else:
                        html += f"<td>{value}</td>"
                else:
                    html += f"<td>{value}</td>"
            html += "</tr>"
        
        html += """
                </tbody>
            </table>
        </div>
        """
    
    html += """
        <div class="footer">
            <p>Inventory Reorder Prediction System | Confidential Report</p>
        </div>
    </body>
    </html>
    """
    
    return html


def generate_comprehensive_report(inventory_data: List[Dict], 
                                   variance_data: List[Dict],
                                   po_data: List[Dict],
                                   risk_data: List[Dict]) -> str:
    """Generate comprehensive HTML report with all sections"""
    
    sections = []
    
    # Inventory Status Section
    if inventory_data:
        inv_formatted = []
        for item in inventory_data:
            status = 'Reorder Now' if item.get('current_stock', 0) <= item.get('reorder_level', 0) else 'Adequate'
            inv_formatted.append({
                'Item Name': item.get('item_name', ''),
                'Current Stock': f"{item.get('current_stock', 0)} {item.get('unit', 'units')}",
                'Reorder Level': item.get('reorder_level', 0),
                'Status': status
            })
        sections.append({
            'heading': '📦 Inventory Status',
            'data': inv_formatted,
            'columns': ['Item Name', 'Current Stock', 'Reorder Level', 'Status']
        })
    
    # Variance Analysis Section
    if variance_data:
        var_formatted = []
        for item in variance_data:
            var_formatted.append({
                'Item Name': item.get('item_name', ''),
                'Planned': f"₹{item.get('planned_amount', 0):,.2f}",
                'Actual': f"₹{item.get('actual_amount', 0):,.2f}",
                'Variance': f"₹{item.get('variance', 0):,.2f}",
                'Status': item.get('status', '')
            })
        sections.append({
            'heading': '📊 Variance Analysis',
            'data': var_formatted,
            'columns': ['Item Name', 'Planned', 'Actual', 'Variance', 'Status']
        })
    
    # Purchase Orders Section
    if po_data:
        po_formatted = []
        for po in po_data:
            po_formatted.append({
                'PO Number': po.get('po_number', ''),
                'Item': po.get('item_name', ''),
                'Quantity': po.get('quantity', 0),
                'Expected Delivery': po.get('expected_delivery', ''),
                'Status': po.get('status', '')
            })
        sections.append({
            'heading': '📋 Purchase Orders',
            'data': po_formatted,
            'columns': ['PO Number', 'Item', 'Quantity', 'Expected Delivery', 'Status']
        })
    
    # Production Risk Section
    if risk_data:
        risk_formatted = []
        for risk in risk_data:
            if risk.get('risk_level', 'NONE') != 'NONE':
                risk_formatted.append({
                    'Item Name': risk.get('item_name', ''),
                    'Current Stock': risk.get('current_stock', 0),
                    'Days of Stock': f"{risk.get('current_stock', 0) / max(risk.get('daily_consumption', 1), 0.01):.1f}",
                    'Risk Level': risk.get('risk_level', ''),
                    'Est. Loss': f"₹{risk.get('estimated_loss_amount', 0):,.0f}"
                })
        if risk_formatted:
            sections.append({
                'heading': '⚠️ Production Risk Assessment',
                'data': risk_formatted,
                'columns': ['Item Name', 'Current Stock', 'Days of Stock', 'Risk Level', 'Est. Loss']
            })
    
    return generate_html_report('Inventory Management Report', sections)


def get_download_link(content: str, filename: str, file_type: str = 'csv') -> str:
    """
    Generate download link for file content
    
    Args:
        content: File content string
        filename: Name of the file
        file_type: Type of file (csv, html)
    
    Returns:
        HTML download link string
    """
    mime_types = {
        'csv': 'text/csv',
        'html': 'text/html'
    }
    
    b64 = base64.b64encode(content.encode()).decode()
    mime = mime_types.get(file_type, 'text/plain')
    
    return f'<a href="data:{mime};base64,{b64}" download="{filename}" style="text-decoration: none; background: #28a745; color: white; padding: 10px 20px; border-radius: 5px; display: inline-block;">📥 Download {filename}</a>'
