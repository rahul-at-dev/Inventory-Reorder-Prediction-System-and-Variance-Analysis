"""
Inventory Reorder Prediction System + Variance Analysis
Main Streamlit Application
"""

import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from datetime import datetime, date
import plotly.express as px
import plotly.graph_objects as go
import base64
import os
import hashlib

# Import custom modules
import database as db
import calculations as calc
import notifications as notif
import reports


def get_image_base64(image_path):
    """Convert image to base64 string"""
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()


def get_nav_icon(image_name):
    """Get base64 encoded image for navigation"""
    image_path = os.path.join("images", image_name)
    if os.path.exists(image_path):
        return get_image_base64(image_path)
    return None


def render_page_header(title: str, subtitle: str, image_name: str):
    """Render a page header with local image icon"""
    icon_base64 = get_nav_icon(image_name)
    if icon_base64:
        st.markdown(f'''
        <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 10px;">
            <img src="data:image/png;base64,{icon_base64}" 
                 style="width: 50px; height: 50px; background-color: white; padding: 6px; border-radius: 10px;">
            <h2 style="margin: 0; color: inherit;">{title}</h2>
        </div>
        <p style="color: #aaaaaa; margin-top: 0;">{subtitle}</p>
        ''', unsafe_allow_html=True)
    else:
        st.markdown(f"## {title}")
        st.markdown(subtitle)


def show_message_box(message: str, msg_type: str = "success", title: str = None):
    """
    Show a styled message box dialog
    msg_type: 'success', 'error', 'warning', 'info'
    """
    icons = {
        'success': '✅',
        'error': '❌',
        'warning': '⚠️',
        'info': 'ℹ️'
    }
    colors = {
        'success': {'bg': '#d4edda', 'border': '#28a745', 'text': '#155724'},
        'error': {'bg': '#f8d7da', 'border': '#dc3545', 'text': '#721c24'},
        'warning': {'bg': '#fff3cd', 'border': '#ffc107', 'text': '#856404'},
        'info': {'bg': '#d1ecf1', 'border': '#17a2b8', 'text': '#0c5460'}
    }
    
    icon = icons.get(msg_type, '✅')
    color = colors.get(msg_type, colors['success'])
    box_title = title or msg_type.capitalize()
    
    st.markdown(f'''
    <div style="
        background-color: {color['bg']} !important; 
        border: 2px solid {color['border']} !important; 
        border-radius: 10px; 
        padding: 20px; 
        margin: 15px 0;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    ">
        <h3 style="color: {color['text']} !important; margin: 0 0 10px 0; font-size: 1.3rem;">
            {icon} {box_title}
        </h3>
        <p style="color: {color['text']} !important; margin: 0; font-size: 16px;">
            {message}
        </p>
    </div>
    ''', unsafe_allow_html=True)
    
    # Also show toast notification
    st.toast(f"{icon} {message}", icon=icon)


# Page Configuration
st.set_page_config(
    page_title="Inventory Reorder & Variance Analysis",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #aaaaaa;
        margin-top: 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .alert-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        color: #333333 !important;
    }
    .alert-box *,
    .alert-box p,
    .alert-box span,
    .alert-box strong,
    .alert-box td,
    .alert-box th,
    .alert-box h3,
    .alert-box h4 {
        color: inherit !important;
    }
    .alert-danger {
        background-color: #ffebee !important;
        border-left: 4px solid #f44336 !important;
        color: #b71c1c !important;
    }
    .alert-danger *,
    .alert-danger p,
    .alert-danger span,
    .alert-danger strong,
    .alert-danger td,
    .alert-danger th,
    .alert-danger h3,
    .alert-danger h4 {
        color: #b71c1c !important;
    }
    .alert-warning {
        background-color: #fff3e0 !important;
        border-left: 4px solid #ff9800 !important;
        color: #e65100 !important;
    }
    .alert-warning *,
    .alert-warning p,
    .alert-warning span,
    .alert-warning strong,
    .alert-warning td {
        color: #e65100 !important;
    }
    .alert-success {
        background-color: #e8f5e9 !important;
        border-left: 4px solid #4caf50 !important;
        color: #1b5e20 !important;
    }
    .alert-success *,
    .alert-success p,
    .alert-success span,
    .alert-success strong {
        color: #1b5e20 !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 20px;
        background-color: #f0f2f6 !important;
        border-radius: 4px;
        color: #333333 !important;
    }
    .stTabs [data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] span,
    .stTabs [data-baseweb="tab"] div {
        color: #333333 !important;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        background-color: #ffffff !important;
        color: #1f77b4 !important;
        border-bottom: 2px solid #ff6b6b !important;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] p,
    .stTabs [data-baseweb="tab"][aria-selected="true"] span,
    .stTabs [data-baseweb="tab"][aria-selected="true"] div {
        color: #1f77b4 !important;
    }
    /* Fix text visibility for dark mode */
    .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {
        color: inherit !important;
    }
    .stMarkdown p {
        color: inherit !important;
    }
    /* Ensure workflow text is visible */
    .workflow-text {
        color: #cccccc !important;
    }
    
    /* Chart animation styles */
    .chart-container {
        opacity: 0;
        transform: translateY(30px);
        animation: slideUpFadeIn 0.8s ease-out forwards;
    }
    
    @keyframes slideUpFadeIn {
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    /* Plotly chart animation on scroll */
    .js-plotly-plot {
        animation: chartGrow 1s ease-out forwards;
    }
    
    @keyframes chartGrow {
        from {
            opacity: 0;
            transform: scale(0.9);
        }
        to {
            opacity: 1;
            transform: scale(1);
        }
    }
    
    /* Smooth bar animation */
    .js-plotly-plot .bars .point {
        animation: barGrow 0.8s ease-out forwards;
        transform-origin: bottom;
    }
    
    @keyframes barGrow {
        from {
            transform: scaleY(0);
        }
        to {
            transform: scaleY(1);
        }
    }
    
    /* Pie chart spin animation */
    .js-plotly-plot .pie {
        animation: pieRotate 1.2s ease-out forwards;
        transform-origin: center;
    }
    
    @keyframes pieRotate {
        from {
            transform: rotate(-90deg) scale(0.8);
            opacity: 0;
        }
        to {
            transform: rotate(0deg) scale(1);
            opacity: 1;
        }
    }
    
    /* Force dark text on light background message boxes */
    div[style*="background-color: #d4edda"] h3,
    div[style*="background-color: #d4edda"] p,
    div[style*="background-color: #f8d7da"] h3,
    div[style*="background-color: #f8d7da"] p,
    div[style*="background-color: #fff3cd"] h3,
    div[style*="background-color: #fff3cd"] p,
    div[style*="background-color: #d1ecf1"] h3,
    div[style*="background-color: #d1ecf1"] p {
        color: inherit !important;
    }
    
    /* Global dark mode text fix for custom HTML */
    [data-testid="stMarkdownContainer"] div[style*="background-color: #d4edda"] * {
        color: #155724 !important;
    }
    [data-testid="stMarkdownContainer"] div[style*="background-color: #f8d7da"] * {
        color: #721c24 !important;
    }
    [data-testid="stMarkdownContainer"] div[style*="background-color: #fff3cd"] * {
        color: #856404 !important;
    }
    [data-testid="stMarkdownContainer"] div[style*="background-color: #d1ecf1"] * {
        color: #0c5460 !important;
    }
    
    /* Force all light background elements to have visible text */
    [data-testid="stMarkdownContainer"] div[style*="background: #f9f9f9"] *,
    [data-testid="stMarkdownContainer"] div[style*="background-color: #f9f9f9"] *,
    [data-testid="stMarkdownContainer"] div[style*="background: #fff"] *,
    [data-testid="stMarkdownContainer"] div[style*="background-color: #fff"] * {
        color: #333333 !important;
    }
    
    /* Ensure custom HTML in dark mode has proper text visibility */
    .stMarkdown div h3,
    .stMarkdown div p {
        color: inherit !important;
    }
</style>

<script>
// Auto-animate Plotly charts on scroll/visibility
document.addEventListener('DOMContentLoaded', function() {
    setTimeout(function() {
        const plots = document.querySelectorAll('.js-plotly-plot');
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const plot = entry.target;
                    // Trigger Plotly relayout to animate
                    if (window.Plotly && plot.data) {
                        Plotly.animate(plot, {
                            data: plot.data,
                            layout: plot.layout
                        }, {
                            transition: {
                                duration: 800,
                                easing: 'cubic-in-out'
                            },
                            frame: {
                                duration: 800
                            }
                        });
                    }
                    observer.unobserve(plot);
                }
            });
        }, { threshold: 0.3 });
        
        plots.forEach(plot => observer.observe(plot));
    }, 500);
});
</script>
""", unsafe_allow_html=True)


def show_login_page():
    """Display the login page"""
    
    # Custom CSS for login page
    st.markdown("""
    <style>
        .login-container {
            max-width: 450px;
            margin: 0 auto;
            padding: 40px;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        .login-header {
            text-align: center;
            margin-bottom: 30px;
        }
        .login-header h1 {
            color: #ffffff;
            font-size: 2.2rem;
            margin-bottom: 10px;
        }
        .login-header p {
            color: #a0aec0;
            font-size: 1rem;
        }
        .company-logo {
            width: 80px;
            height: 80px;
            margin: 0 auto 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .welcome-text {
            text-align: center;
            color: #e2e8f0;
            font-size: 1.1rem;
            margin-bottom: 30px;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Center the login form
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("")
        st.markdown("")
        
        # Logo and header
        logo_base64 = get_nav_icon("dashboard.png")
        if logo_base64:
            st.markdown(f'''
            <div style="text-align: center; margin-bottom: 20px;">
                <img src="data:image/png;base64,{logo_base64}" 
                     style="width: 100px; height: 100px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 15px; border-radius: 25px; margin-bottom: 20px;">
            </div>
            ''', unsafe_allow_html=True)
        
        st.markdown("""
        <div style="text-align: center; margin-bottom: 30px;">
            <h1 style="color: #ffffff; font-size: 2rem; margin-bottom: 5px;">📦 Inventory System</h1>
            <p style="color: #a0aec0; font-size: 1rem;">Reorder Prediction & Variance Analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div style="background: linear-gradient(135deg, #1e3a5f 0%, #1a202c 100%); padding: 30px; border-radius: 15px; border: 1px solid #2d3748;">
            <h3 style="color: #e2e8f0; text-align: center; margin-bottom: 20px;">🔐 Admin Login</h3>
        </div>
        """, unsafe_allow_html=True)
        
        # Login form
        with st.form("login_form"):
            email = st.text_input("📧 Email Address", placeholder="admin@inventory.com")
            password = st.text_input("🔑 Password", type="password", placeholder="Enter your password")
            
            col_a, col_b = st.columns(2)
            with col_a:
                remember_me = st.checkbox("Remember me")
            
            st.markdown("")
            
            login_button = st.form_submit_button("🚀 Login", use_container_width=True, type="primary")
            
            if login_button:
                if email and password:
                    user = db.verify_admin(email, password)
                    if user:
                        st.session_state['authenticated'] = True
                        st.session_state['user'] = user
                        st.session_state['login_time'] = datetime.now()
                        st.success(f"Welcome back, {user.get('full_name', 'Admin')}!")
                        st.rerun()
                    else:
                        st.error("❌ Invalid email or password. Please try again.")
                else:
                    st.warning("⚠️ Please enter both email and password.")
        
        # Help text
        st.markdown("""
        <div style="text-align: center; margin-top: 30px; padding: 15px; background: #1a202c; border-radius: 10px;">
            <p style="color: #718096; font-size: 0.85rem; margin: 0;">
                🔒 Secure Admin Access Only
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("""
        <div style="text-align: center; margin-top: 20px;">
            <p style="color: #4a5568; font-size: 0.8rem;">
                © 2026 Inventory Management System | Version 2.0
            </p>
        </div>
        """, unsafe_allow_html=True)


def show_logout_button():
    """Show logout button in sidebar"""
    st.sidebar.markdown("---")
    user = st.session_state.get('user', {})
    
    st.sidebar.markdown(f"""
    <div style="background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%); padding: 15px; border-radius: 10px; margin-bottom: 10px;">
        <p style="color: #e2e8f0; margin: 0; font-size: 0.9rem;">👤 Logged in as:</p>
        <p style="color: #ffffff; margin: 5px 0 0 0; font-weight: bold;">{user.get('full_name', 'Admin')}</p>
        <p style="color: #a0aec0; margin: 2px 0 0 0; font-size: 0.8rem;">{user.get('email', '')}</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state['authenticated'] = False
        st.session_state['user'] = None
        st.session_state['current_page'] = "Dashboard"
        st.rerun()


def main():
    # Check authentication
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False
    
    # Show login page if not authenticated
    if not st.session_state['authenticated']:
        show_login_page()
        return
    
    # Initialize session state for navigation
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "Dashboard"
    
    # Navigation items with their image files
    nav_items = [
        ("Dashboard", "dashboard.png"),
        ("Production Planning", "production-planning.png"),
        ("Actual Consumption", "actual-consumptions.png"),
        ("Inventory Control", "invetory-control.png"),
        ("Variance Report", "variance-report.png"),
        ("Reorder Alerts", "reorder_alert.png"),
        ("Purchase Orders", "purchase-orders.png"),
        ("Vendors", "vendors.png"),
        ("Reports & Export", "report-and-export.png"),
        ("Order Summary", "order-summary.png"),
        ("Settings", "settings.png")
    ]
    
    # Sidebar Navigation with images
    st.sidebar.markdown("## Navigation")
    
    # Custom CSS for navigation buttons
    st.sidebar.markdown("""
    <style>
        .nav-button {
            display: flex;
            align-items: center;
            padding: 8px 12px;
            margin: 4px 0;
            border-radius: 8px;
            cursor: pointer;
            transition: background-color 0.3s;
            text-decoration: none;
            color: inherit;
        }
        .nav-button:hover {
            background-color: rgba(151, 166, 195, 0.15);
        }
        .nav-button.active {
            background-color: rgba(151, 166, 195, 0.25);
            border-left: 3px solid #1f77b4;
        }
        .nav-icon {
            width: 24px;
            height: 24px;
            margin-right: 10px;
            object-fit: contain;
        }
        .nav-text {
            font-size: 14px;
            font-weight: 500;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Create navigation buttons
    for name, image_file in nav_items:
        icon_base64 = get_nav_icon(image_file)
        is_active = st.session_state.current_page == name
        active_class = "active" if is_active else ""
        
        col1, col2 = st.sidebar.columns([1, 4])
        with col1:
            if icon_base64:
                st.markdown(f'<img src="data:image/png;base64,{icon_base64}" width="28" style="background-color: white; padding: 4px; border-radius: 6px;">', unsafe_allow_html=True)
        with col2:
            if st.button(name, key=f"nav_{name}", use_container_width=True, 
                        type="primary" if is_active else "secondary"):
                st.session_state.current_page = name
                st.rerun()
    
    page = st.session_state.current_page
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Quick Stats")
    
    # Quick stats in sidebar
    inventory_items = db.get_all_inventory_items()
    reorder_alerts = calc.get_reorder_alerts(inventory_items)
    variance_data = db.get_variance_report()
    
    st.sidebar.metric("Total Inventory Items", len(inventory_items))
    st.sidebar.metric("Items Need Reorder", len(reorder_alerts), 
                     delta=None if len(reorder_alerts) == 0 else "Action Required",
                     delta_color="inverse")
    
    # Show logout button
    show_logout_button()
    
    # Route to selected page
    if page == "Dashboard":
        show_dashboard()
    elif page == "Production Planning":
        show_production_planning()
    elif page == "Actual Consumption":
        show_actual_consumption()
    elif page == "Inventory Control":
        show_inventory_control()
    elif page == "Variance Report":
        show_variance_report()
    elif page == "Reorder Alerts":
        show_reorder_alerts()
    elif page == "Purchase Orders":
        show_purchase_orders()
    elif page == "Vendors":
        show_vendors()
    elif page == "Reports & Export":
        show_reports_export()
    elif page == "Order Summary":
        show_order_summary()
    elif page == "Settings":
        show_settings()
    
    # Inject JavaScript for chart animations on scroll/load
    components.html("""
    <script>
    (function() {
        function animateCharts() {
            const plots = parent.document.querySelectorAll('.js-plotly-plot');
            plots.forEach((plot, index) => {
                // Add animation delay based on index
                plot.style.opacity = '0';
                plot.style.transform = 'translateY(30px) scale(0.95)';
                plot.style.transition = 'opacity 0.8s ease-out, transform 0.8s ease-out';
                
                setTimeout(() => {
                    plot.style.opacity = '1';
                    plot.style.transform = 'translateY(0) scale(1)';
                }, 200 + (index * 150));
            });
        }
        
        // Run animation on page load
        setTimeout(animateCharts, 300);
        
        // Also animate on scroll into view
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const plot = entry.target;
                    plot.style.opacity = '1';
                    plot.style.transform = 'translateY(0) scale(1)';
                }
            });
        }, { threshold: 0.2 });
        
        setTimeout(() => {
            const plots = parent.document.querySelectorAll('.js-plotly-plot');
            plots.forEach(plot => observer.observe(plot));
        }, 500);
    })();
    </script>
    """, height=0)


def show_dashboard():
    """Dashboard with overview of system"""
    st.markdown('<p class="main-header">Inventory Reorder & Variance Analysis</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Production Cost Management & Inventory Optimization System</p>', unsafe_allow_html=True)
    
    # Auto-check for reorder alerts and send email notifications
    if 'last_alert_check' not in st.session_state:
        st.session_state.last_alert_check = None
    
    # Check once per session (not on every refresh)
    if st.session_state.last_alert_check is None:
        try:
            from notifications import check_and_send_reorder_alerts
            from datetime import datetime
            
            # Run auto-check in background
            result = check_and_send_reorder_alerts()
            st.session_state.last_alert_check = datetime.now()
            
            # Show notification if alerts were sent
            if result.get('success') and result.get('items_alerted', 0) > 0:
                st.toast(f"📧 Sent reorder alerts for {result['items_alerted']} items", icon="✅")
        except Exception as e:
            # Silently fail - don't disrupt dashboard if email fails
            st.session_state.last_alert_check = datetime.now()
    
    st.markdown("---")
    
    # Key Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    
    # Get data
    orders = db.get_all_orders()
    inventory_items = db.get_all_inventory_items()
    variance_data = db.get_variance_report()
    reorder_alerts = calc.get_reorder_alerts(inventory_items)
    
    # Calculate totals
    variance_stats = calc.get_variance_summary_stats(variance_data)
    
    with col1:
        st.metric(
            label="📋 Active Orders",
            value=len(orders)
        )
    
    with col2:
        st.metric(
            label="📦 Inventory Items",
            value=len(inventory_items)
        )
    
    with col3:
        variance_val = variance_stats['total_variance']
        st.metric(
            label="💰 Total Variance",
            value=calc.format_currency(abs(variance_val)),
            delta="Loss" if variance_val > 0 else "Savings" if variance_val < 0 else "On Target",
            delta_color="inverse" if variance_val > 0 else "normal"
        )
    
    with col4:
        st.metric(
            label="🔔 Reorder Alerts",
            value=len(reorder_alerts),
            delta="Critical" if len(reorder_alerts) > 0 else "All Good",
            delta_color="inverse" if len(reorder_alerts) > 0 else "off"
        )
    
    st.markdown("---")
    
    # Two column layout for charts
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📊 Cost Variance Overview")
        if variance_data and any(item.get('actual_amount') for item in variance_data):
            # Create variance chart
            df_variance = pd.DataFrame(variance_data)
            df_variance = df_variance[df_variance['actual_amount'].notna() & (df_variance['actual_amount'] > 0)]
            
            if not df_variance.empty:
                fig = go.Figure()
                fig.add_trace(go.Bar(
                    name='Planned',
                    x=df_variance['item_name'],
                    y=df_variance['planned_amount'],
                    marker_color='#1f77b4'
                ))
                fig.add_trace(go.Bar(
                    name='Actual',
                    x=df_variance['item_name'],
                    y=df_variance['actual_amount'],
                    marker_color='#ff7f0e'
                ))
                fig.update_layout(
                    barmode='group',
                    xaxis_title="Items",
                    yaxis_title="Amount (₹)",
                    height=350
                )
                st.plotly_chart(fig, use_container_width=True, key="variance_chart")
            else:
                st.info("No consumption data recorded yet.")
        else:
            st.info("Add production plans and actual consumption to see variance analysis.")
    
    with col2:
        st.markdown("### 📦 Inventory Status")
        if inventory_items:
            reorder_results = calc.analyze_all_inventory(inventory_items)
            status_counts = {
                'Reorder Now': len([r for r in reorder_results if r.status == calc.ReorderStatus.REORDER_NOW]),
                'Low Stock': len([r for r in reorder_results if r.status == calc.ReorderStatus.LOW_STOCK]),
                'Adequate': len([r for r in reorder_results if r.status == calc.ReorderStatus.ADEQUATE])
            }
            
            fig = px.pie(
                values=list(status_counts.values()),
                names=list(status_counts.keys()),
                color=list(status_counts.keys()),
                color_discrete_map={
                    'Reorder Now': '#f44336',
                    'Low Stock': '#ff9800',
                    'Adequate': '#4caf50'
                },
                hole=0.4
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True, key="inventory_pie")
        else:
            st.info("Add inventory items to see stock status.")
    
    # Recent Alerts Section
    st.markdown("---")
    st.markdown("### 🚨 Critical Alerts")
    
    if reorder_alerts:
        for alert in reorder_alerts[:5]:
            st.markdown(f"""
            <div class="alert-box alert-danger">
                <strong>⚠️ {alert.item_name}</strong><br>
                Current Stock: {alert.current_stock} {alert.unit} | 
                Reorder Level: {alert.reorder_level} {alert.unit} | 
                <strong>Order Qty: {alert.reorder_quantity} {alert.unit}</strong>
            </div>
            """, unsafe_allow_html=True)
        
        # Quick action button
        if st.button("🛒 Create Purchase Orders for All", key="quick_po_all"):
            st.session_state.current_page = "Purchase Orders"
            st.rerun()
    else:
        st.success("✅ No critical reorder alerts. All inventory levels are adequate.")
    
    # Production Risk Assessment Section
    st.markdown("---")
    st.markdown("### ⚠️ Production Risk Assessment")
    
    risk_items = []
    for item in inventory_items:
        daily_usage = item.get('daily_usage', 0)
        if daily_usage > 0:
            risk = calc.calculate_production_risk(
                item_name=item['item_name'],
                current_stock=item.get('current_stock', 0),
                daily_consumption=daily_usage,
                lead_time_days=item.get('lead_time_days', 7),
                cost_per_downtime_day=10000.0
            )
            if risk.risk_level != calc.RiskLevel.NONE:
                risk_items.append(risk)
    
    if risk_items:
        # Sort by risk level
        risk_priority = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3}
        risk_items.sort(key=lambda x: risk_priority.get(x.risk_level.value, 4))
        
        col1, col2, col3 = st.columns(3)
        
        critical_count = len([r for r in risk_items if r.risk_level == calc.RiskLevel.CRITICAL])
        high_count = len([r for r in risk_items if r.risk_level == calc.RiskLevel.HIGH])
        total_risk_loss = sum(r.estimated_loss_amount for r in risk_items)
        
        with col1:
            st.metric("Critical Risk Items", critical_count, 
                     delta="URGENT" if critical_count > 0 else None,
                     delta_color="inverse")
        with col2:
            st.metric("High Risk Items", high_count)
        with col3:
            st.metric("Est. Loss if No Action", f"₹{total_risk_loss:,.0f}")
        
        # Show risk details
        for risk in risk_items[:3]:
            if risk.risk_level == calc.RiskLevel.CRITICAL:
                alert_class = "alert-danger"
                icon = "🔴"
            elif risk.risk_level == calc.RiskLevel.HIGH:
                alert_class = "alert-warning"
                icon = "🟠"
            else:
                alert_class = "alert-box"
                icon = "🟡"
            
            st.markdown(f"""
            <div class="alert-box {alert_class}">
                <strong>{icon} {risk.item_name}</strong> - {risk.risk_level.value} RISK<br>
                <span style="font-size: 14px;">
                    Stock: {risk.current_stock:.0f} units | 
                    Daily Usage: {risk.daily_consumption:.1f} | 
                    Days of Stock: {risk.current_stock / risk.daily_consumption:.1f} days<br>
                    <em>{risk.recommendation}</em>
                </span>
            </div>
            """, unsafe_allow_html=True)
    else:
        if inventory_items:
            st.success("✅ No production risks detected. Stock levels are adequate for lead times.")
        else:
            st.info("Add inventory items with daily usage to see production risk assessment.")
    
    # Purchase Order Status Section
    st.markdown("---")
    st.markdown("### 📦 Purchase Order Status")
    
    pending_pos = [po for po in db.get_all_purchase_orders() if po['status'] == 'Pending']
    overdue_pos = db.check_overdue_pos()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Pending Orders", len(pending_pos))
    with col2:
        st.metric("Overdue Orders", len(overdue_pos),
                 delta="Check Now" if overdue_pos else None,
                 delta_color="inverse")
    with col3:
        total_po_value = sum(po.get('total_amount', 0) or 0 for po in pending_pos)
        st.metric("Total PO Value", f"₹{total_po_value:,.0f}")
    
    if overdue_pos:
        st.markdown("""
        <div class="alert-box alert-danger">
            <strong>⚠️ Overdue Purchase Orders</strong><br>
            The following orders have passed their expected delivery date:
        </div>
        """, unsafe_allow_html=True)
        
        for po in overdue_pos[:3]:
            st.markdown(f"""
            <div style="background: #fff3e0; padding: 8px 12px; margin: 5px 0; border-radius: 6px; border-left: 3px solid #ff9800;">
                <strong style="color: #e65100 !important;">{po['po_number']}</strong> - 
                <span style="color: #e65100 !important;">{po['item_name']}</span> | 
                <span style="color: #bf360c !important;">{po.get('days_overdue', 0)} days overdue</span>
            </div>
            """, unsafe_allow_html=True)
        
        if st.button("📋 Manage Purchase Orders", key="goto_po"):
            st.session_state.current_page = "Purchase Orders"
            st.rerun()
    elif pending_pos:
        st.info(f"📋 {len(pending_pos)} orders in progress. Next delivery expected soon.")
    
    # System Flow Info
    st.markdown("---")
    st.markdown("### 🔄 System Workflow")
    
    flow_cols = st.columns(6)
    flow_items = [
        ("1️⃣", "Enter Production Plan", "production-planning.gif"),
        ("2️⃣", "Record Actual Usage", "record-actual-usage.gif"),
        ("3️⃣", "Calculate Variance", "calculate-variance.gif"),
        ("4️⃣", "Check Stock Levels", "check-stock-level.gif"),
        ("5️⃣", "Predict Shortage", "predict-shortage.gif"),
        ("6️⃣", "Generate Reorder", "generate-reorder.gif")
    ]
    
    for col, (num, text, gif_file) in zip(flow_cols, flow_items):
        with col:
            # Load and display GIF
            gif_path = os.path.join("gif-images", gif_file)
            if os.path.exists(gif_path):
                gif_base64 = get_image_base64(gif_path)
                st.markdown(f'''
                <div style="text-align: center; padding: 10px;">
                    <img src="data:image/gif;base64,{gif_base64}" 
                         style="width: 80px; height: 80px; border-radius: 10px; background-color: white; padding: 5px; margin-bottom: 8px;">
                    <p style="font-weight: bold; margin: 5px 0; color: inherit;">{num}</p>
                    <p style="font-size: 12px; color: #aaaaaa; margin: 0;">{text}</p>
                </div>
                ''', unsafe_allow_html=True)
            else:
                st.markdown(f"**{num}**")
                st.caption(text)


def show_production_planning():
    """Production Planning (BOM) Module"""
    render_page_header(
        "Production Planning (BOM)",
        "Manage production orders and planned material requirements.",
        "production-planning.png"
    )
    
    tab1, tab2, tab3 = st.tabs(["➕ New Order", "📝 Add Items", "📊 View Plans"])
    
    with tab1:
        st.markdown("### Create New Production Order")
        
        col1, col2 = st.columns(2)
        with col1:
            order_id = st.text_input("Order ID *", placeholder="e.g., ORD-2026-001")
        with col2:
            order_date = st.date_input("Order Date *", value=date.today())
        
        description = st.text_area("Description", placeholder="Order description...")
        
        if st.button("Create Order", type="primary"):
            if order_id:
                if db.create_order(order_id, str(order_date), description):
                    st.session_state['show_message'] = {
                        'type': 'success',
                        'title': 'Order Created',
                        'message': f"Order '{order_id}' has been created successfully!"
                    }
                    st.rerun()
                else:
                    show_message_box(
                        "Order ID already exists. Please use a unique ID.",
                        "error",
                        "Duplicate Order"
                    )
            else:
                show_message_box(
                    "Please enter an Order ID to continue.",
                    "warning",
                    "Missing Information"
                )
        
        # Show message from session state
        if 'show_message' in st.session_state:
            msg = st.session_state.pop('show_message')
            show_message_box(msg['message'], msg['type'], msg['title'])
    
    with tab2:
        st.markdown("### Add Planning Items to Order")
        
        orders = db.get_all_orders()
        if orders:
            order_options = {o['order_id']: f"{o['order_id']} - {o['description'][:30] if o['description'] else 'No description'}" 
                           for o in orders}
            
            selected_order = st.selectbox("Select Order", options=list(order_options.keys()),
                                         format_func=lambda x: order_options[x])
            
            st.markdown("#### Add BOM Item")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                item_name = st.text_input("Item Name *", placeholder="e.g., Fabric, Thread")
            with col2:
                planned_qty = st.number_input("Planned Quantity *", min_value=0.0, step=1.0)
            with col3:
                planned_rate = st.number_input("Planned Rate (₹) *", min_value=0.0, step=0.01)
            
            # Show calculated amount
            if planned_qty > 0 and planned_rate > 0:
                planned_amount = calc.calculate_planned_amount(planned_qty, planned_rate)
                st.info(f"💰 Planned Amount: {calc.format_currency(planned_amount)}")
            
            if st.button("Add Item", type="primary"):
                if item_name and planned_qty > 0 and planned_rate > 0:
                    item_id = db.add_planning_item(selected_order, item_name, planned_qty, planned_rate)
                    st.session_state['show_message_tab2'] = {
                        'type': 'success',
                        'title': 'Item Added',
                        'message': f"'{item_name}' has been added to order '{selected_order}' successfully!"
                    }
                    st.rerun()
                else:
                    show_message_box(
                        "Please fill all required fields (Item Name, Quantity, Rate).",
                        "warning",
                        "Missing Information"
                    )
            
            # Show message from session state
            if 'show_message_tab2' in st.session_state:
                msg = st.session_state.pop('show_message_tab2')
                show_message_box(msg['message'], msg['type'], msg['title'])
        else:
            st.info("📝 Create an order first in the 'New Order' tab.")
    
    with tab3:
        st.markdown("### View Production Plans")
        
        orders = db.get_all_orders()
        if orders:
            # Filter by order
            order_filter = st.selectbox(
                "Filter by Order",
                options=["All Orders"] + [o['order_id'] for o in orders]
            )
            
            if order_filter == "All Orders":
                planning_items = db.get_all_planning_items()
            else:
                planning_items = db.get_planning_items_by_order(order_filter)
            
            if planning_items:
                df = pd.DataFrame(planning_items)
                df = df[['order_id', 'item_name', 'planned_quantity', 'planned_rate', 'planned_amount']]
                df.columns = ['Order ID', 'Item Name', 'Planned Qty', 'Planned Rate (₹)', 'Planned Amount (₹)']
                
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Total
                total = df['Planned Amount (₹)'].sum()
                st.markdown(f"**Total Planned Cost: {calc.format_currency(total)}**")
            else:
                st.info("No planning items found.")
        else:
            st.info("No orders created yet.")


def show_actual_consumption():
    """Actual Consumption Recording Module"""
    render_page_header(
        "Actual Consumption",
        "Record actual material usage against production plans.",
        "actual-consumptions.png"
    )
    
    tab1, tab2 = st.tabs(["➕ Record Consumption", "📋 View Records"])
    
    with tab1:
        st.markdown("### Record Actual Usage")
        
        # Get all planning items that don't have consumption recorded
        all_planning = db.get_all_planning_items()
        
        if all_planning:
            # Group by order for better UX
            orders = db.get_all_orders()
            order_filter = st.selectbox(
                "Select Order",
                options=[o['order_id'] for o in orders]
            )
            
            planning_items = db.get_planning_items_by_order(order_filter)
            
            if planning_items:
                st.markdown("#### Planning Items")
                
                for item in planning_items:
                    with st.expander(f"📦 {item['item_name']} (Planned: {item['planned_quantity']} @ ₹{item['planned_rate']})"):
                        # Check if already has consumption
                        existing = db.get_consumption_by_planning_id(item['id'])
                        
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            actual_qty = st.number_input(
                                "Actual Quantity",
                                min_value=0.0,
                                value=float(existing['actual_quantity']) if existing else 0.0,
                                step=1.0,
                                key=f"qty_{item['id']}"
                            )
                        with col2:
                            actual_rate = st.number_input(
                                "Actual Rate (₹)",
                                min_value=0.0,
                                value=float(existing['actual_rate']) if existing else item['planned_rate'],
                                step=0.01,
                                key=f"rate_{item['id']}"
                            )
                        with col3:
                            consumption_date = st.date_input(
                                "Date",
                                value=date.today(),
                                key=f"date_{item['id']}"
                            )
                        
                        # Show variance preview
                        if actual_qty > 0:
                            variance = calc.calculate_variance(
                                item['planned_quantity'], item['planned_rate'],
                                actual_qty, actual_rate
                            )
                            
                            var_text, var_color = calc.format_variance_display(variance.difference)
                            
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Planned Amount", calc.format_currency(variance.planned_amount))
                            col2.metric("Actual Amount", calc.format_currency(variance.actual_amount))
                            col3.metric("Variance", var_text)
                        
                        if st.button("Save Consumption", key=f"save_{item['id']}", type="primary"):
                            if actual_qty > 0 and actual_rate > 0:
                                db.update_actual_consumption(
                                    item['id'], actual_qty, actual_rate, str(consumption_date)
                                )
                                st.session_state['show_consumption_msg'] = {
                                    'type': 'success',
                                    'title': 'Consumption Saved',
                                    'message': f"Consumption data for '{item['item_name']}' has been recorded successfully!"
                                }
                                st.rerun()
                            else:
                                show_message_box(
                                    "Please enter valid quantity and rate.",
                                    "warning",
                                    "Invalid Input"
                                )
                        
                        # Show message from session state
                        if 'show_consumption_msg' in st.session_state:
                            msg = st.session_state.pop('show_consumption_msg')
                            show_message_box(msg['message'], msg['type'], msg['title'])
            else:
                st.info("No planning items in this order.")
        else:
            st.info("📝 Create production plans first.")
    
    with tab2:
        st.markdown("### Consumption Records")
        
        records = db.get_all_consumption_with_planning()
        
        if records:
            df = pd.DataFrame(records)
            
            # Calculate variance
            df['variance'] = df.apply(
                lambda row: (row['actual_amount'] or 0) - (row['planned_amount'] or 0) 
                if row['actual_quantity'] else None, 
                axis=1
            )
            
            display_df = df[['order_id', 'item_name', 'planned_quantity', 'planned_rate', 
                           'planned_amount', 'actual_quantity', 'actual_rate', 'actual_amount', 'variance']]
            display_df.columns = ['Order', 'Item', 'Plan Qty', 'Plan Rate', 'Plan Amt', 
                                 'Act Qty', 'Act Rate', 'Act Amt', 'Variance']
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            st.info("No consumption records yet.")


def show_inventory_control():
    """Inventory Control Module"""
    render_page_header(
        "Inventory Control",
        "Manage inventory items and their reorder parameters.",
        "invetory-control.png"
    )
    
    tab1, tab2 = st.tabs(["➕ Add/Edit Item", "📋 View Inventory"])
    
    with tab1:
        st.markdown("### Add New Inventory Item")
        
        col1, col2 = st.columns(2)
        
        with col1:
            item_name = st.text_input("Item Name *", placeholder="e.g., Thread, Fabric")
            current_stock = st.number_input("Current Stock *", min_value=0.0, step=1.0)
            minimum_stock = st.number_input("Minimum Stock Level", min_value=0.0, step=1.0)
            unit = st.text_input("Unit", value="units", placeholder="e.g., kg, cones, meters")
        
        with col2:
            daily_consumption = st.number_input("Daily Consumption (avg) *", min_value=0.0, step=1.0)
            lead_time = st.number_input("Supplier Lead Time (days) *", min_value=1, step=1, value=3)
            safety_stock = st.number_input("Safety Stock *", min_value=0.0, step=1.0)
        
        # Preview reorder calculation
        if daily_consumption > 0 and lead_time > 0:
            st.markdown("---")
            st.markdown("#### 📊 Reorder Preview")
            
            reorder_result = calc.predict_reorder(
                item_name=item_name or "Item",
                current_stock=current_stock,
                daily_consumption=daily_consumption,
                lead_time_days=lead_time,
                safety_stock=safety_stock,
                minimum_stock=minimum_stock,
                unit=unit
            )
            
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Reorder Level", f"{reorder_result.reorder_level} {unit}")
            col2.metric("Reorder Qty", f"{reorder_result.reorder_quantity} {unit}")
            col3.metric("Days to Stockout", f"{reorder_result.days_until_stockout}")
            col4.metric("Status", reorder_result.status.value)
            
            # Formula explanation
            st.caption(f"Reorder Level = ({daily_consumption} × {lead_time}) + {safety_stock} = {reorder_result.reorder_level}")
            st.caption(f"Reorder Quantity = {reorder_result.reorder_level} - {current_stock} = {reorder_result.reorder_quantity}")
        
        if st.button("Add Inventory Item", type="primary"):
            if item_name and daily_consumption >= 0:
                result = db.add_inventory_item(
                    item_name, current_stock, minimum_stock,
                    daily_consumption, lead_time, safety_stock, unit
                )
                if result > 0:
                    st.session_state['show_inventory_msg'] = {
                        'type': 'success',
                        'title': 'Inventory Item Added',
                        'message': f"'{item_name}' has been added to inventory successfully!"
                    }
                    st.rerun()
                else:
                    show_message_box(
                        "Item already exists. Use a different name.",
                        "error",
                        "Duplicate Item"
                    )
            else:
                show_message_box(
                    "Please fill required fields (Item Name).",
                    "warning",
                    "Missing Information"
                )
        
        # Show message from session state
        if 'show_inventory_msg' in st.session_state:
            msg = st.session_state.pop('show_inventory_msg')
            show_message_box(msg['message'], msg['type'], msg['title'])
    
    with tab2:
        st.markdown("### Inventory Items")
        
        items = db.get_all_inventory_items()
        
        if items:
            # Calculate reorder status for each
            for item in items:
                reorder = calc.predict_reorder(
                    item['item_name'], item['current_stock'],
                    item['daily_consumption'], item['lead_time_days'],
                    item['safety_stock'], item['minimum_stock'], item['unit']
                )
                item['reorder_level'] = reorder.reorder_level
                item['reorder_qty'] = reorder.reorder_quantity
                item['status'] = reorder.status.value
                item['days_to_stockout'] = reorder.days_until_stockout
            
            df = pd.DataFrame(items)
            display_cols = ['item_name', 'current_stock', 'minimum_stock', 'daily_consumption',
                          'lead_time_days', 'safety_stock', 'reorder_level', 'reorder_qty', 'status', 'unit']
            display_df = df[display_cols]
            display_df.columns = ['Item', 'Current', 'Min Stock', 'Daily Use', 'Lead Time', 
                                 'Safety', 'Reorder Lvl', 'Reorder Qty', 'Status', 'Unit']
            
            # Color code by status
            def highlight_status(row):
                if row['Status'] == 'Reorder Now':
                    return ['background-color: #ffcdd2; color: #b71c1c'] * len(row)
                elif row['Status'] == 'Low Stock':
                    return ['background-color: #ffe0b2; color: #e65100'] * len(row)
                return [''] * len(row)
            
            styled_df = display_df.style.apply(highlight_status, axis=1)
            st.dataframe(styled_df, use_container_width=True, hide_index=True)
            
            # Delete functionality
            st.markdown("---")
            st.markdown("#### Manage Items")
            
            item_to_delete = st.selectbox(
                "Select item to delete",
                options=[i['item_name'] for i in items]
            )
            
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("🗑️ Delete Item", type="secondary"):
                    item_record = next((i for i in items if i['item_name'] == item_to_delete), None)
                    if item_record and db.delete_inventory_item(item_record['id']):
                        st.session_state['show_delete_msg'] = {
                            'type': 'success',
                            'title': 'Item Deleted',
                            'message': f"'{item_to_delete}' has been removed from inventory."
                        }
                        st.rerun()
            
            # Show delete message
            if 'show_delete_msg' in st.session_state:
                msg = st.session_state.pop('show_delete_msg')
                show_message_box(msg['message'], msg['type'], msg['title'])
                st.rerun()
        else:
            st.info("No inventory items. Add items in the 'Add/Edit Item' tab.")


def show_variance_report():
    """Variance Report Module"""
    render_page_header(
        "Variance Report",
        "Analyze cost variances between planned and actual consumption.",
        "variance-report.png"
    )
    
    variance_data = db.get_variance_report()
    
    if variance_data and any(item.get('actual_amount') for item in variance_data):
        # Summary Stats
        stats = calc.get_variance_summary_stats(variance_data)
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Planned", calc.format_currency(stats['total_planned']))
        with col2:
            st.metric("Total Actual", calc.format_currency(stats['total_actual']))
        with col3:
            var_val = stats['total_variance']
            st.metric(
                "Total Variance",
                calc.format_currency(abs(var_val)),
                delta=f"{stats['variance_percentage']}% {'Loss' if var_val > 0 else 'Savings'}",
                delta_color="inverse" if var_val > 0 else "normal"
            )
        with col4:
            st.metric("Items with Loss", stats['items_with_loss'])
        
        st.markdown("---")
        
        # Detailed Report
        st.markdown("### 📊 Detailed Variance Analysis")
        
        # Filter
        col1, col2 = st.columns([1, 3])
        with col1:
            show_only_variance = st.checkbox("Show only items with variance")
        
        df = pd.DataFrame(variance_data)
        df = df[df['actual_amount'].notna() & (df['actual_amount'] > 0)]
        
        if show_only_variance:
            df = df[df['variance'] != 0]
        
        if not df.empty:
            # Add status column
            df['Status'] = df['variance'].apply(
                lambda x: '🔴 Loss' if x > 0 else ('🟢 Savings' if x < 0 else '⚪ On Target')
            )
            
            display_df = df[['order_id', 'item_name', 'planned_quantity', 'planned_rate', 
                           'planned_amount', 'actual_quantity', 'actual_rate', 'actual_amount', 
                           'variance', 'Status']]
            display_df.columns = ['Order', 'Item', 'Plan Qty', 'Plan Rate', 'Plan Amt',
                                 'Act Qty', 'Act Rate', 'Act Amt', 'Variance', 'Status']
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            # Visualization
            st.markdown("### 📉 Variance Visualization")
            
            fig = go.Figure()
            
            # Sort by variance for better visualization
            df_sorted = df.sort_values('variance', ascending=True)
            
            colors = ['#4caf50' if v < 0 else '#f44336' if v > 0 else '#9e9e9e' 
                     for v in df_sorted['variance']]
            
            fig.add_trace(go.Bar(
                x=df_sorted['variance'],
                y=df_sorted['item_name'],
                orientation='h',
                marker_color=colors,
                text=[f"₹{abs(v):,.2f}" for v in df_sorted['variance']],
                textposition='auto'
            ))
            
            fig.update_layout(
                title="Variance by Item (Red = Loss, Green = Savings)",
                xaxis_title="Variance Amount (₹)",
                yaxis_title="Item",
                height=max(400, len(df) * 40)
            )
            
            st.plotly_chart(fig, use_container_width=True, key="variance_horizontal")
            
            # Export option
            st.markdown("---")
            csv = display_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Report (CSV)",
                data=csv,
                file_name=f"variance_report_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        else:
            st.info("No variance data to display with current filters.")
    else:
        st.info("📝 Record actual consumption data to see variance analysis.")
        
        # Example explanation
        st.markdown("---")
        st.markdown("### 📖 Understanding Variance")
        
        with st.expander("Example: Cost Variance Calculation"):
            st.markdown("""
            **Planned:**
            - Fabric: 100 kg @ ₹250 = ₹25,000
            
            **Actual:**
            - Fabric: 110 kg @ ₹260 = ₹28,600
            
            **Variance:** ₹28,600 - ₹25,000 = **₹3,600 (Loss)**
            
            This indicates we spent ₹3,600 more than planned, representing a **14.4% cost overrun**.
            """)


def show_reorder_alerts():
    """Reorder Alerts Module"""
    render_page_header(
        "Reorder Alerts",
        "Items requiring immediate reorder based on consumption patterns and lead times.",
        "reorder_alert.png"
    )
    
    inventory_items = db.get_all_inventory_items()
    
    if inventory_items:
        reorder_results = calc.analyze_all_inventory(inventory_items)
        stats = calc.get_reorder_summary_stats(reorder_results)
        
        # Summary
        col1, col2, col3, col4, col5 = st.columns([1, 1, 1, 1, 1.2])
        
        with col1:
            st.metric("Total Items", stats['total_items'])
        with col2:
            st.metric("🔴 Reorder Now", stats['reorder_now_count'])
        with col3:
            st.metric("🟡 Low Stock", stats['low_stock_count'])
        with col4:
            st.metric("🟢 Adequate", stats['adequate_count'])
        with col5:
            # Email Alert Button
            if stats['reorder_now_count'] > 0 or stats['low_stock_count'] > 0:
                # Initialize session state for force send
                if 'force_send_alert' not in st.session_state:
                    st.session_state.force_send_alert = False
                
                force_send = st.checkbox("Force re-send", key="force_alert_checkbox", 
                                        help="Send alerts even if already notified in last 24 hours")
                
                if st.button("📧 Send Email Alert", use_container_width=True, type="primary"):
                    from notifications import check_and_send_reorder_alerts
                    
                    with st.spinner("Sending email alerts..."):
                        result = check_and_send_reorder_alerts(force=force_send)
                    
                    if result.get('success'):
                        if result.get('items_alerted', 0) > 0:
                            show_message_box(
                                f"Email sent for {result['items_alerted']} items!",
                                "success",
                                "Alert Sent"
                            )
                        elif result.get('already_alerted', 0) > 0:
                            show_message_box(
                                f"{result['already_alerted']} item(s) were already alerted in the last 24 hours. "
                                "Check 'Force re-send' to send again.",
                                "warning"
                            )
                        else:
                            show_message_box(result['message'], "info")
                    else:
                        show_message_box(
                            f"Failed: {result.get('message')}. Configure email in Settings.",
                            "error"
                        )
        
        # Check if email is configured
        email_settings = db.get_email_settings()
        if not email_settings or not email_settings.get('is_enabled', 0):
            st.warning("📧 Email notifications are not configured. Go to **Settings** to enable automatic alerts.")
        
        st.markdown("---")
        
        # Critical Items
        reorder_now = [r for r in reorder_results if r.status == calc.ReorderStatus.REORDER_NOW]
        
        if reorder_now:
            st.markdown("### 🚨 Items Requiring Immediate Reorder")
            
            for item in reorder_now:
                with st.container():
                    st.markdown(f"""
                    <div class="alert-box alert-danger">
                        <h4 style="color: #b71c1c !important; margin: 0 0 0.5rem 0;">⚠️ {item.item_name}</h4>
                        <table style="width:100%;">
                            <tr>
                                <td style="color: #b71c1c !important;"><strong style="color: #b71c1c !important;">Current Stock:</strong> {item.current_stock} {item.unit}</td>
                                <td style="color: #b71c1c !important;"><strong style="color: #b71c1c !important;">Reorder Level:</strong> {item.reorder_level} {item.unit}</td>
                                <td style="color: #b71c1c !important;"><strong style="color: #b71c1c !important;">Days Until Stockout:</strong> {item.days_until_stockout}</td>
                            </tr>
                        </table>
                        <h3 style="color:#c62828 !important; margin: 0.5rem 0 0 0;">📦 Suggested Reorder Quantity: {item.reorder_quantity} {item.unit}</h3>
                    </div>
                    """, unsafe_allow_html=True)
                    st.markdown("")
            
            # Summary table
            st.markdown("### 📋 Reorder Summary Table")
            
            reorder_df = pd.DataFrame([{
                'Item': r.item_name,
                'Current Stock': f"{r.current_stock} {r.unit}",
                'Reorder Level': f"{r.reorder_level} {r.unit}",
                'Reorder Quantity': f"{r.reorder_quantity} {r.unit}",
                'Days to Stockout': r.days_until_stockout
            } for r in reorder_now])
            
            st.dataframe(reorder_df, use_container_width=True, hide_index=True)
            
            # Export
            csv = reorder_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Reorder List (CSV)",
                data=csv,
                file_name=f"reorder_list_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        else:
            st.success("✅ No items require immediate reorder!")
        
        # Low Stock Warning
        st.markdown("---")
        st.markdown("### ⚠️ Low Stock Warning")
        
        low_stock = [r for r in reorder_results if r.status == calc.ReorderStatus.LOW_STOCK]
        
        if low_stock:
            for item in low_stock:
                st.markdown(f"""
                <div class="alert-box alert-warning">
                    <strong style="color: #e65100 !important;">{item.item_name}</strong>: 
                    <span style="color: #e65100 !important;">{item.current_stock} {item.unit} remaining 
                    ({item.days_until_stockout} days until stockout)</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No low stock warnings.")
        
        # All Items Status
        st.markdown("---")
        st.markdown("### 📊 All Items Status")
        
        all_df = pd.DataFrame([{
            'Item': r.item_name,
            'Current': f"{r.current_stock} {r.unit}",
            'Reorder Level': r.reorder_level,
            'Reorder Qty': r.reorder_quantity,
            'Days Left': r.days_until_stockout if r.days_until_stockout != float('inf') else '∞',
            'Status': r.status.value
        } for r in reorder_results])
        
        # Create custom HTML table with animated status badges
        table_rows = ""
        for _, row in all_df.iterrows():
            status = row['Status']
            if status == 'Reorder Now':
                badge_class = 'status-reorder'
            elif status == 'Low Stock':
                badge_class = 'status-low'
            else:
                badge_class = 'status-adequate'
            
            table_rows += f'<tr><td>{row["Item"]}</td><td>{row["Current"]}</td><td>{row["Reorder Level"]}</td><td>{row["Reorder Qty"]}</td><td>{row["Days Left"]}</td><td><span class="status-badge {badge_class}">{status}</span></td></tr>'
        
        table_html = f"""<style>
.status-table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; font-size: 14px; }}
.status-table th {{ background-color: #2d3748 !important; color: #e2e8f0 !important; padding: 12px 15px; text-align: left; font-weight: 600; }}
.status-table td {{ padding: 12px 15px; border-bottom: 1px solid #4a5568; color: #e2e8f0 !important; }}
.status-table tr:hover {{ background-color: rgba(255,255,255,0.05); }}
.status-badge {{ display: inline-flex; align-items: center; padding: 4px 12px; border-radius: 20px; font-weight: 600; font-size: 12px; }}
.status-reorder {{ background-color: rgba(244, 67, 54, 0.3) !important; color: #ff6b6b !important; animation: pulse-red 1.5s ease-in-out infinite; }}
.status-reorder::before {{ content: ''; width: 8px; height: 8px; background-color: #f44336; border-radius: 50%; margin-right: 8px; animation: blink 1s ease-in-out infinite; display: inline-block; }}
.status-low {{ background-color: rgba(255, 152, 0, 0.3) !important; color: #ffb74d !important; }}
.status-low::before {{ content: ''; width: 8px; height: 8px; background-color: #ff9800; border-radius: 50%; margin-right: 8px; display: inline-block; }}
.status-adequate {{ background-color: rgba(76, 175, 80, 0.3) !important; color: #81c784 !important; }}
.status-adequate::before {{ content: ''; width: 8px; height: 8px; background-color: #4caf50; border-radius: 50%; margin-right: 8px; display: inline-block; }}
@keyframes blink {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.3; transform: scale(0.8); }} }}
@keyframes pulse-red {{ 0%, 100% {{ box-shadow: 0 0 0 0 rgba(244, 67, 54, 0.4); }} 50% {{ box-shadow: 0 0 0 8px rgba(244, 67, 54, 0); }} }}
</style>
<table class="status-table">
<thead><tr><th>Item</th><th>Current</th><th>Reorder Level</th><th>Reorder Qty</th><th>Days Left</th><th>Status</th></tr></thead>
<tbody>{table_rows}</tbody>
</table>"""
        
        st.markdown(table_html, unsafe_allow_html=True)
    else:
        st.info("📦 Add inventory items to see reorder predictions.")
        
        # Example
        st.markdown("---")
        st.markdown("### 📖 Understanding Reorder Calculation")
        
        with st.expander("Example: Reorder Prediction"):
            st.markdown("""
            **Thread Inventory Example:**
            - Daily consumption: 50 cones/day
            - Current stock: 80 cones
            - Lead time: 3 days
            - Safety stock: 40 cones
            
            **Calculation:**
            - Reorder Level = (50 × 3) + 40 = **190 cones**
            - Reorder Quantity = 190 - 80 = **110 cones**
            
            **Result:** You need to reorder **110 cones NOW** to avoid stockout!
            """)


def show_order_summary():
    """Order-wise Summary Module"""
    render_page_header(
        "Order Summary",
        "View order-wise cost summary with profit/loss analysis.",
        "order-summary.png"
    )
    
    order_summary = db.get_order_summary()
    
    if order_summary:
        # Overall totals
        total_planned = sum(o['total_planned_cost'] or 0 for o in order_summary)
        total_actual = sum(o['total_actual_cost'] or 0 for o in order_summary)
        total_variance = total_actual - total_planned
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Planned Cost", calc.format_currency(total_planned))
        with col2:
            st.metric("Total Actual Cost", calc.format_currency(total_actual))
        with col3:
            st.metric(
                "Total Variance",
                calc.format_currency(abs(total_variance)),
                delta="Loss" if total_variance > 0 else "Profit" if total_variance < 0 else "Break-even",
                delta_color="inverse" if total_variance > 0 else "normal"
            )
        
        st.markdown("---")
        st.markdown("### 📋 Order Details")
        
        for order in order_summary:
            variance = order['total_variance'] or 0
            planned = order['total_planned_cost'] or 0
            actual = order['total_actual_cost'] or 0
            
            # Determine color
            if variance > 0:
                border_color = "#f44336"  # Red for loss
                status_text = "📉 Loss"
            elif variance < 0:
                border_color = "#4caf50"  # Green for profit
                status_text = "📈 Profit"
            else:
                border_color = "#9e9e9e"  # Gray for neutral
                status_text = "➖ Break-even"
            
            with st.container():
                st.markdown(f"""
                <div style="border-left: 4px solid {border_color}; padding: 1rem; margin: 0.5rem 0; background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%); border-radius: 0 8px 8px 0;">
                    <h3 style="margin:0; color: #e2e8f0 !important;">🏷️ Order: {order['order_id']}</h3>
                    <p style="color:#a0aec0 !important; margin:0.5rem 0;">{order['description'] or 'No description'} | Date: {order['order_date']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Planned", calc.format_currency(planned))
                col2.metric("Actual", calc.format_currency(actual))
                col3.metric("Variance", calc.format_currency(abs(variance)))
                col4.metric("Status", status_text)
                
                # Show order items
                with st.expander("View Order Items"):
                    items = db.get_planning_items_by_order(order['order_id'])
                    if items:
                        item_data = []
                        for item in items:
                            consumption = db.get_consumption_by_planning_id(item['id'])
                            item_data.append({
                                'Item': item['item_name'],
                                'Planned Qty': item['planned_quantity'],
                                'Planned Rate': item['planned_rate'],
                                'Planned Amt': item['planned_amount'],
                                'Actual Qty': consumption['actual_quantity'] if consumption else '-',
                                'Actual Rate': consumption['actual_rate'] if consumption else '-',
                                'Actual Amt': consumption['actual_amount'] if consumption else '-',
                            })
                        st.dataframe(pd.DataFrame(item_data), use_container_width=True, hide_index=True)
                
                st.markdown("---")
        
        # Chart
        st.markdown("### 📊 Order Comparison Chart")
        
        df = pd.DataFrame(order_summary)
        df = df[df['total_planned_cost'].notna()]
        
        if not df.empty:
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                name='Planned Cost',
                x=df['order_id'],
                y=df['total_planned_cost'],
                marker_color='#1f77b4'
            ))
            
            fig.add_trace(go.Bar(
                name='Actual Cost',
                x=df['order_id'],
                y=df['total_actual_cost'],
                marker_color='#ff7f0e'
            ))
            
            fig.update_layout(
                barmode='group',
                xaxis_title="Order ID",
                yaxis_title="Amount (₹)",
                height=400
            )
            
            st.plotly_chart(fig, use_container_width=True, key="order_comparison")
        
        # Export
        st.markdown("---")
        export_df = pd.DataFrame([{
            'Order ID': o['order_id'],
            'Date': o['order_date'],
            'Description': o['description'],
            'Total Planned': o['total_planned_cost'],
            'Total Actual': o['total_actual_cost'],
            'Variance': o['total_variance'],
            'Status': 'Loss' if (o['total_variance'] or 0) > 0 else 'Profit' if (o['total_variance'] or 0) < 0 else 'Break-even'
        } for o in order_summary])
        
        csv = export_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Order Summary (CSV)",
            data=csv,
            file_name=f"order_summary_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    else:
        st.info("📝 Create orders and add planning items to see order summary.")


def show_purchase_orders():
    """Purchase Orders Management Module"""
    render_page_header(
        "Purchase Orders",
        "Create, track, and manage purchase orders with delivery status.",
        "purchase-orders.png"
    )
    
    # Tabs for different PO functions
    tab1, tab2, tab3 = st.tabs(["📋 Active Orders", "➕ Create PO", "📦 Delivery Management"])
    
    with tab1:
        st.markdown("### Active Purchase Orders")
        
        # Get all POs
        all_pos = db.get_all_purchase_orders()
        pending_pos = [po for po in all_pos if po['status'] == 'Pending']
        overdue_pos = db.check_overdue_pos()
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Active POs", len(pending_pos))
        with col2:
            st.metric("Overdue POs", len(overdue_pos), 
                     delta="Action Required" if overdue_pos else None,
                     delta_color="inverse")
        with col3:
            total_value = sum(po.get('total_amount', 0) or 0 for po in pending_pos)
            st.metric("Total PO Value", f"₹{total_value:,.2f}")
        with col4:
            delivered_count = len([po for po in all_pos if po['status'] == 'Delivered'])
            st.metric("Delivered This Month", delivered_count)
        
        st.markdown("---")
        
        # Overdue orders alert
        if overdue_pos:
            st.markdown("""
            <div class="alert-box alert-danger">
                <h4 style="margin:0;">⚠️ Overdue Purchase Orders</h4>
                <p>The following orders have passed their expected delivery date.</p>
            </div>
            """, unsafe_allow_html=True)
            
            for po in overdue_pos:
                st.markdown(f"""
                <div style="background: #ffebee; padding: 10px; border-radius: 8px; margin: 5px 0; border-left: 4px solid #f44336;">
                    <strong style="color: #b71c1c !important;">PO: {po['po_number']}</strong> - 
                    <span style="color: #b71c1c !important;">{po['item_name']}</span> | 
                    <span style="color: #b71c1c !important;">Expected: {po['expected_delivery']}</span> | 
                    <span style="color: #c62828 !important;"><strong>{po.get('days_overdue', 0)} days overdue</strong></span>
                </div>
                """, unsafe_allow_html=True)
            st.markdown("")
        
        # Active orders table
        if pending_pos:
            st.markdown("### 📋 Pending Orders")
            
            po_data = []
            for po in pending_pos:
                po_data.append({
                    'PO Number': po['po_number'],
                    'Item': po['item_name'],
                    'Quantity': po['quantity'],
                    'Unit Price': f"₹{po.get('unit_price', 0):,.2f}",
                    'Total': f"₹{po.get('total_amount', 0) or 0:,.2f}",
                    'Order Date': po['order_date'],
                    'Expected Delivery': po['expected_delivery'],
                    'Supplier': po.get('supplier', 'N/A'),
                    'Status': po['status']
                })
            
            df = pd.DataFrame(po_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No pending purchase orders. Create a new PO from the 'Create PO' tab.")
        
        # All orders history
        with st.expander("📜 View Order History"):
            if all_pos:
                history_data = []
                for po in all_pos:
                    history_data.append({
                        'PO Number': po['po_number'],
                        'Item': po['item_name'],
                        'Quantity': po['quantity'],
                        'Total Amount': f"₹{po.get('total_amount', 0) or 0:,.2f}",
                        'Order Date': po['order_date'],
                        'Expected': po['expected_delivery'],
                        'Actual Delivery': po.get('actual_delivery', '-'),
                        'Status': po['status']
                    })
                st.dataframe(pd.DataFrame(history_data), use_container_width=True, hide_index=True)
            else:
                st.info("No purchase order history available.")
    
    with tab2:
        st.markdown("### Create New Purchase Order")
        
        # Get items that need reorder
        inventory_items = db.get_all_inventory_items()
        reorder_items = [item for item in inventory_items 
                        if item.get('current_stock', 0) <= item.get('reorder_level', 0)]
        
        # Quick reorder section
        if reorder_items:
            st.markdown("""
            <div class="alert-box alert-warning">
                <h4 style="margin:0;">🔔 Items Needing Reorder</h4>
                <p>These items are at or below reorder level. Click to auto-fill PO.</p>
            </div>
            """, unsafe_allow_html=True)
            
            cols = st.columns(min(3, len(reorder_items)))
            for i, item in enumerate(reorder_items[:3]):
                with cols[i % 3]:
                    if st.button(f"📦 {item['item_name']}", key=f"quick_po_{item['id']}"):
                        st.session_state['auto_fill_item'] = item
                        st.rerun()
        
        st.markdown("---")
        
        # PO Form
        with st.form("create_po_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                # Item selection
                item_names = [item['item_name'] for item in inventory_items]
                default_item = st.session_state.get('auto_fill_item', {}).get('item_name', item_names[0] if item_names else "")
                selected_item = st.selectbox("Select Item", item_names, 
                                            index=item_names.index(default_item) if default_item in item_names else 0)
                
                # Get selected item details
                selected_item_data = next((item for item in inventory_items if item['item_name'] == selected_item), {})
                
                quantity = st.number_input("Quantity", 
                                          min_value=1, 
                                          value=int(selected_item_data.get('reorder_quantity', 100)),
                                          step=10)
                
                unit_price = st.number_input("Unit Price (₹)", 
                                            min_value=0.01, 
                                            value=float(selected_item_data.get('unit_cost', 10.0)),
                                            step=0.5)
            
            with col2:
                supplier = st.text_input("Supplier Name", value="")
                
                lead_time = st.number_input("Lead Time (Days)", min_value=1, value=7, step=1)
                
                from datetime import timedelta
                expected_delivery = st.date_input("Expected Delivery Date", 
                                                 value=date.today() + timedelta(days=lead_time))
                
                notes = st.text_area("Notes (Optional)", height=68)
            
            # Show calculated total
            total_amount = quantity * unit_price
            st.markdown(f"**Total Order Value: ₹{total_amount:,.2f}**")
            
            submitted = st.form_submit_button("🛒 Create Purchase Order", use_container_width=True)
            
            if submitted:
                if selected_item:
                    po_id = db.create_purchase_order(
                        item_name=selected_item,
                        quantity=quantity,
                        unit_price=unit_price,
                        supplier=supplier,
                        expected_delivery=expected_delivery.strftime('%Y-%m-%d'),
                        notes=notes
                    )
                    
                    if po_id:
                        # Clear auto-fill
                        if 'auto_fill_item' in st.session_state:
                            del st.session_state['auto_fill_item']
                        
                        show_message_box(
                            f"Purchase Order created successfully! PO Number: {po_id.get('po_number', '')}",
                            "success",
                            "PO Created"
                        )
                        st.rerun()
                    else:
                        show_message_box("Failed to create purchase order.", "error")
                else:
                    show_message_box("Please select an item.", "warning")
    
    with tab3:
        st.markdown("### Delivery Management")
        st.markdown("Mark orders as delivered and update inventory automatically.")
        
        pending_pos = [po for po in db.get_all_purchase_orders() if po['status'] == 'Pending']
        
        if pending_pos:
            for po in pending_pos:
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
                    
                    with col1:
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%); padding: 15px; border-radius: 8px;">
                            <h4 style="margin:0; color: #e2e8f0 !important;">📦 {po['po_number']}</h4>
                            <p style="color: #a0aec0 !important; margin: 5px 0;">{po['item_name']} - {po['quantity']} units</p>
                            <small style="color: #718096 !important;">Expected: {po['expected_delivery']}</small>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col2:
                        st.metric("Quantity", po['quantity'])
                    
                    with col3:
                        st.metric("Total Value", f"₹{po.get('total_amount', 0) or 0:,.2f}")
                    
                    with col4:
                        if st.button("✅ Mark Delivered", key=f"deliver_{po['id']}", use_container_width=True):
                            success = db.mark_po_delivered(po['id'])
                            if success:
                                # Resolve any alerts for this item
                                db.resolve_alerts_for_item(po['item_name'])
                                
                                show_message_box(
                                    f"Order {po['po_number']} marked as delivered! Stock updated for {po['item_name']}.",
                                    "success",
                                    "Delivery Confirmed"
                                )
                                st.rerun()
                    
                    st.markdown("---")
        else:
            st.info("No pending orders to mark as delivered.")
        
        # Stock movement history
        st.markdown("### 📜 Recent Stock Movements")
        movements = db.get_stock_movements(limit=20)
        
        if movements:
            movement_data = []
            for m in movements:
                movement_data.append({
                    'Date': m.get('created_at', '-'),
                    'Item': m['item_name'],
                    'Type': '📥 IN' if m['movement_type'] == 'IN' else '📤 OUT',
                    'Quantity': m['quantity'],
                    'Reference': m.get('reference_id', '-') or '-',
                    'Notes': m.get('notes', '-') or '-'
                })
            st.dataframe(pd.DataFrame(movement_data), use_container_width=True, hide_index=True)
        else:
            st.info("No stock movements recorded yet.")


def show_reports_export():
    """Reports & Export Module"""
    render_page_header(
        "Reports & Export",
        "Generate and download comprehensive reports in various formats.",
        "report-and-export.png"
    )
    
    # Tabs for different report types
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard Report", "📋 Inventory Report", "📈 Variance Report", "⚠️ Risk Report"])
    
    with tab1:
        st.markdown("### Comprehensive Dashboard Report")
        st.markdown("Generate a full report including inventory status, variances, POs, and risk assessment.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📄 Generate HTML Report", use_container_width=True):
                # Gather all data
                inventory_data = db.get_all_inventory_items()
                
                # Build variance data from consumption
                variance_data = []
                for item in db.get_variance_report():
                    if item.get('planned_quantity'):
                        variance_data.append({
                            'item_name': item.get('item_name', ''),
                            'planned_amount': item.get('planned_amount', 0),
                            'actual_amount': item.get('actual_amount', 0),
                            'variance': item.get('variance', 0),
                            'status': item.get('status', '')
                        })
                
                po_data = db.get_all_purchase_orders()
                
                # Calculate risk data
                risk_data = []
                for item in inventory_data:
                    if item.get('daily_usage', 0) > 0:
                        risk = calc.calculate_production_risk(
                            item_name=item['item_name'],
                            current_stock=item.get('current_stock', 0),
                            daily_consumption=item.get('daily_usage', 0),
                            lead_time_days=item.get('lead_time_days', 7)
                        )
                        risk_data.append(risk.to_dict())
                
                # Generate report
                html_content = reports.generate_comprehensive_report(
                    inventory_data, variance_data, po_data, risk_data
                )
                
                # Provide download
                st.download_button(
                    label="📥 Download HTML Report",
                    data=html_content,
                    file_name=f"inventory_report_{datetime.now().strftime('%Y%m%d_%H%M')}.html",
                    mime="text/html"
                )
                
                show_message_box("Report generated successfully!", "success")
        
        with col2:
            st.markdown("""
            **Report includes:**
            - Inventory status overview
            - Cost variance analysis
            - Purchase order tracking
            - Production risk assessment
            """)
    
    with tab2:
        st.markdown("### Inventory Status Report")
        
        inventory_items = db.get_all_inventory_items()
        
        if inventory_items:
            # Preview
            st.markdown("**Preview:**")
            preview_data = []
            for item in inventory_items[:5]:
                status = 'Reorder Now' if item.get('current_stock', 0) <= item.get('reorder_level', 0) else 'Adequate'
                preview_data.append({
                    'Item Name': item.get('item_name', ''),
                    'Current Stock': f"{item.get('current_stock', 0)} {item.get('unit', 'units')}",
                    'Reorder Level': item.get('reorder_level', 0),
                    'Status': status
                })
            
            st.dataframe(pd.DataFrame(preview_data), use_container_width=True, hide_index=True)
            
            if len(inventory_items) > 5:
                st.caption(f"Showing 5 of {len(inventory_items)} items")
            
            # Download options
            col1, col2 = st.columns(2)
            
            with col1:
                csv_content = reports.generate_inventory_csv(inventory_items)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv_content,
                    file_name=f"inventory_status_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            
            with col2:
                # Generate HTML version
                html_sections = [{
                    'heading': 'Inventory Status',
                    'data': preview_data,
                    'columns': ['Item Name', 'Current Stock', 'Reorder Level', 'Status']
                }]
                html_content = reports.generate_html_report('Inventory Status Report', html_sections)
                st.download_button(
                    label="📥 Download HTML",
                    data=html_content,
                    file_name=f"inventory_status_{datetime.now().strftime('%Y%m%d')}.html",
                    mime="text/html",
                    use_container_width=True
                )
        else:
            st.info("No inventory data available.")
    
    with tab3:
        st.markdown("### Variance Analysis Report")
        
        variance_items = db.get_variance_report()
        
        if variance_items:
            # Preview
            st.markdown("**Preview:**")
            preview_data = []
            for item in variance_items[:5]:
                if item.get('planned_quantity'):
                    preview_data.append({
                        'Item Name': item.get('item_name', ''),
                        'Planned': f"₹{item.get('planned_amount', 0):,.2f}",
                        'Actual': f"₹{item.get('actual_amount', 0):,.2f}",
                        'Variance': f"₹{item.get('variance', 0):,.2f}",
                        'Status': item.get('status', '')
                    })
            
            if preview_data:
                st.dataframe(pd.DataFrame(preview_data), use_container_width=True, hide_index=True)
                
                # Download
                csv_data = []
                for item in variance_items:
                    if item.get('planned_quantity'):
                        csv_data.append({
                            'item_name': item.get('item_name', ''),
                            'planned_qty': item.get('planned_quantity', 0),
                            'planned_rate': item.get('planned_rate', 0),
                            'planned_amount': item.get('planned_amount', 0),
                            'actual_qty': item.get('actual_quantity', 0),
                            'actual_rate': item.get('actual_rate', 0),
                            'actual_amount': item.get('actual_amount', 0),
                            'variance': item.get('variance', 0),
                            'variance_percentage': item.get('variance_percentage', 0),
                            'status': item.get('status', ''),
                            'date': datetime.now().strftime('%Y-%m-%d')
                        })
                
                csv_content = reports.generate_variance_csv(csv_data)
                st.download_button(
                    label="📥 Download Variance Report (CSV)",
                    data=csv_content,
                    file_name=f"variance_report_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.info("No variance data with consumption records.")
        else:
            st.info("No variance data available.")
    
    with tab4:
        st.markdown("### Production Risk Assessment Report")
        
        inventory_items = db.get_all_inventory_items()
        
        risk_data = []
        for item in inventory_items:
            daily_usage = item.get('daily_usage', 0)
            if daily_usage > 0:
                risk = calc.calculate_production_risk(
                    item_name=item['item_name'],
                    current_stock=item.get('current_stock', 0),
                    daily_consumption=daily_usage,
                    lead_time_days=item.get('lead_time_days', 7)
                )
                risk_data.append(risk.to_dict())
        
        if risk_data:
            # Summary
            critical_count = len([r for r in risk_data if r['risk_level'] == 'CRITICAL'])
            high_count = len([r for r in risk_data if r['risk_level'] == 'HIGH'])
            total_loss = sum(r['estimated_loss_amount'] for r in risk_data)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Critical Items", critical_count, delta="Urgent" if critical_count > 0 else None, delta_color="inverse")
            with col2:
                st.metric("High Risk Items", high_count)
            with col3:
                st.metric("Est. Total Loss", f"₹{total_loss:,.0f}")
            
            # Preview
            st.markdown("**Items at Risk:**")
            preview_data = []
            for r in risk_data:
                if r['risk_level'] != 'NONE':
                    preview_data.append({
                        'Item Name': r['item_name'],
                        'Current Stock': r['current_stock'],
                        'Daily Usage': r['daily_consumption'],
                        'Risk Level': r['risk_level'],
                        'Est. Downtime': f"{r['estimated_downtime_days']:.1f} days",
                        'Est. Loss': f"₹{r['estimated_loss_amount']:,.0f}"
                    })
            
            if preview_data:
                st.dataframe(pd.DataFrame(preview_data), use_container_width=True, hide_index=True)
                
                csv_content = reports.generate_production_risk_csv(risk_data)
                st.download_button(
                    label="📥 Download Risk Report (CSV)",
                    data=csv_content,
                    file_name=f"production_risk_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            else:
                st.success("No items currently at risk!")
        else:
            st.info("No risk assessment data available. Ensure items have daily usage values configured.")


def show_vendors():
    """Vendors Management Module"""
    render_page_header(
        "Vendors",
        "Manage your company's vendor/supplier list.",
        "vendors.png"
    )
    
    # Tabs for different vendor functions
    tab1, tab2, tab3 = st.tabs(["📋 Vendor List", "➕ Add Vendor", "🔍 Search"])
    
    with tab1:
        st.markdown("### All Vendors")
        
        # Filter options
        col1, col2 = st.columns([2, 4])
        with col1:
            status_filter = st.selectbox("Filter by Status", ["All", "Active", "Inactive"], index=0)
        
        # Get vendors
        if status_filter == "All":
            vendors = db.get_all_vendors()
        else:
            vendors = db.get_all_vendors(status=status_filter)
        
        # Summary metrics
        all_vendors = db.get_all_vendors()
        active_count = len([v for v in all_vendors if v.get('status') == 'Active'])
        inactive_count = len([v for v in all_vendors if v.get('status') == 'Inactive'])
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Vendors", len(all_vendors))
        with col2:
            st.metric("Active", active_count)
        with col3:
            st.metric("Inactive", inactive_count)
        
        st.markdown("---")
        
        if vendors:
            # Display vendors in a table
            vendor_data = []
            for v in vendors:
                vendor_data.append({
                    'Code': v.get('vendor_code', ''),
                    'Vendor Name': v.get('vendor_name', ''),
                    'Contact Person': v.get('contact_person', '') or '-',
                    'Phone': v.get('phone', '') or '-',
                    'Email': v.get('email', '') or '-',
                    'City': v.get('city', '') or '-',
                    'GST': v.get('gst_number', '') or '-',
                    'Payment Terms': v.get('payment_terms', '') or '-',
                    'Status': v.get('status', 'Active')
                })
            
            st.dataframe(pd.DataFrame(vendor_data), use_container_width=True, hide_index=True)
            
            # Vendor details expander
            st.markdown("### 📝 Vendor Details & Edit")
            
            vendor_options = {v['id']: f"{v['vendor_code']} - {v['vendor_name']}" for v in vendors}
            selected_vendor_id = st.selectbox("Select Vendor to View/Edit", 
                                              options=list(vendor_options.keys()),
                                              format_func=lambda x: vendor_options[x])
            
            if selected_vendor_id:
                vendor = db.get_vendor(selected_vendor_id)
                
                if vendor:
                    with st.expander("View/Edit Vendor Details", expanded=True):
                        with st.form(f"edit_vendor_{selected_vendor_id}"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                edit_name = st.text_input("Vendor Name *", value=vendor.get('vendor_name', ''))
                                edit_contact = st.text_input("Contact Person", value=vendor.get('contact_person', '') or '')
                                edit_email = st.text_input("Email", value=vendor.get('email', '') or '')
                                edit_phone = st.text_input("Phone", value=vendor.get('phone', '') or '')
                                edit_gst = st.text_input("GST Number", value=vendor.get('gst_number', '') or '')
                                edit_pan = st.text_input("PAN Number", value=vendor.get('pan_number', '') or '')
                            
                            with col2:
                                edit_address = st.text_area("Address", value=vendor.get('address', '') or '', height=68)
                                edit_city = st.text_input("City", value=vendor.get('city', '') or '')
                                edit_state = st.text_input("State", value=vendor.get('state', '') or '')
                                edit_pincode = st.text_input("Pincode", value=vendor.get('pincode', '') or '')
                                edit_payment = st.selectbox("Payment Terms", 
                                                           ["Immediate", "7 days", "15 days", "30 days", "45 days", "60 days"],
                                                           index=["Immediate", "7 days", "15 days", "30 days", "45 days", "60 days"].index(vendor.get('payment_terms', '30 days')) if vendor.get('payment_terms', '30 days') in ["Immediate", "7 days", "15 days", "30 days", "45 days", "60 days"] else 3)
                                edit_status = st.selectbox("Status", ["Active", "Inactive"],
                                                          index=0 if vendor.get('status') == 'Active' else 1)
                            
                            edit_notes = st.text_area("Notes", value=vendor.get('notes', '') or '', height=68)
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                if st.form_submit_button("💾 Save Changes", use_container_width=True):
                                    success = db.update_vendor(
                                        selected_vendor_id,
                                        vendor_name=edit_name,
                                        contact_person=edit_contact,
                                        email=edit_email,
                                        phone=edit_phone,
                                        gst_number=edit_gst,
                                        pan_number=edit_pan,
                                        address=edit_address,
                                        city=edit_city,
                                        state=edit_state,
                                        pincode=edit_pincode,
                                        payment_terms=edit_payment,
                                        status=edit_status,
                                        notes=edit_notes
                                    )
                                    if success:
                                        show_message_box("Vendor updated successfully!", "success")
                                        st.rerun()
                                    else:
                                        show_message_box("Failed to update vendor.", "error")
                            
                            with col2:
                                if st.form_submit_button("🗑️ Delete Vendor", use_container_width=True):
                                    if db.delete_vendor(selected_vendor_id):
                                        show_message_box("Vendor deactivated.", "warning")
                                        st.rerun()
        else:
            st.info("No vendors found. Add your first vendor from the 'Add Vendor' tab.")
    
    with tab2:
        st.markdown("### Add New Vendor")
        
        with st.form("add_vendor_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                vendor_name = st.text_input("Vendor Name *", placeholder="e.g., ABC Suppliers Pvt Ltd")
                contact_person = st.text_input("Contact Person", placeholder="e.g., John Doe")
                email = st.text_input("Email", placeholder="e.g., contact@abc.com")
                phone = st.text_input("Phone", placeholder="e.g., +91 9876543210")
                gst_number = st.text_input("GST Number", placeholder="e.g., 22AAAAA0000A1Z5")
                pan_number = st.text_input("PAN Number", placeholder="e.g., AAAAA0000A")
            
            with col2:
                address = st.text_area("Address", placeholder="Street address...", height=68)
                city = st.text_input("City", placeholder="e.g., Mumbai")
                state = st.text_input("State", placeholder="e.g., Maharashtra")
                pincode = st.text_input("Pincode", placeholder="e.g., 400001")
                payment_terms = st.selectbox("Payment Terms", 
                                            ["Immediate", "7 days", "15 days", "30 days", "45 days", "60 days"],
                                            index=3)
            
            notes = st.text_area("Notes (Optional)", placeholder="Additional notes about this vendor...")
            
            submitted = st.form_submit_button("➕ Add Vendor", use_container_width=True, type="primary")
            
            if submitted:
                if vendor_name:
                    result = db.add_vendor(
                        vendor_name=vendor_name,
                        contact_person=contact_person,
                        email=email,
                        phone=phone,
                        address=address,
                        city=city,
                        state=state,
                        pincode=pincode,
                        gst_number=gst_number,
                        pan_number=pan_number,
                        payment_terms=payment_terms,
                        notes=notes
                    )
                    
                    if result.get('success'):
                        show_message_box(
                            f"Vendor '{vendor_name}' added successfully! Code: {result.get('vendor_code')}",
                            "success",
                            "Vendor Added"
                        )
                        st.rerun()
                    else:
                        show_message_box(f"Error: {result.get('error', 'Unknown error')}", "error")
                else:
                    show_message_box("Please enter the vendor name.", "warning")
    
    with tab3:
        st.markdown("### Search Vendors")
        
        search_term = st.text_input("🔍 Search by Name, Code, or Contact Person", placeholder="Type to search...")
        
        if search_term:
            results = db.search_vendors(search_term)
            
            if results:
                st.success(f"Found {len(results)} vendor(s)")
                
                for vendor in results:
                    st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #2d3748 0%, #1a202c 100%); padding: 15px; border-radius: 10px; margin: 10px 0; border-left: 4px solid #4CAF50;">
                        <h4 style="margin:0; color: #e2e8f0 !important;">{vendor.get('vendor_code')} - {vendor.get('vendor_name')}</h4>
                        <p style="color: #a0aec0 !important; margin: 5px 0;">
                            📞 {vendor.get('phone') or 'N/A'} | 
                            ✉️ {vendor.get('email') or 'N/A'} | 
                            📍 {vendor.get('city') or 'N/A'}
                        </p>
                        <small style="color: #718096 !important;">
                            Contact: {vendor.get('contact_person') or 'N/A'} | 
                            Payment: {vendor.get('payment_terms') or 'N/A'} | 
                            Status: <span style="color: {'#4CAF50' if vendor.get('status') == 'Active' else '#f44336'} !important;">{vendor.get('status')}</span>
                        </small>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("No vendors found matching your search.")
        else:
            st.info("Enter a search term to find vendors.")


def show_settings():
    """Settings page for email notifications and system configuration"""
    st.title("⚙️ Settings")
    
    tab1, tab2, tab3 = st.tabs(["📧 Email Settings", "📊 Notification History", "👤 Admin Management"])
    
    with tab1:
        st.markdown("### Email Notification Configuration")
        st.markdown("""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 15px; border-radius: 10px; color: white; margin-bottom: 20px;">
            <p style="margin: 0 0 10px 0; color: white !important;"><strong>Configure email settings to receive automatic alerts when inventory items fall below reorder levels.</strong></p>
            <p style="margin: 0; color: #e0e0e0 !important; font-size: 13px;">
                <strong style="color: #ffcc00 !important;">⚠️ Important for Gmail:</strong> You must use a 16-character <a href="https://support.google.com/accounts/answer/185833" target="_blank" style="color: #fff; text-decoration: underline;">App Password</a>, NOT your regular password.
            </p>
            <details style="margin-top: 10px; color: #e0e0e0;">
                <summary style="cursor: pointer; color: #fff;">📌 How to get Gmail App Password</summary>
                <ol style="margin: 10px 0 0 20px; font-size: 12px; color: #e0e0e0 !important;">
                    <li>Go to <a href="https://myaccount.google.com/security" target="_blank" style="color: #fff;">Google Account Security</a></li>
                    <li>Enable <strong>2-Step Verification</strong> if not already enabled</li>
                    <li>Go to <a href="https://myaccount.google.com/apppasswords" target="_blank" style="color: #fff;">App Passwords</a></li>
                    <li>Select "Mail" and generate a password</li>
                    <li>Copy the 16-character code (e.g., <code style="background: rgba(255,255,255,0.2); padding: 2px 5px; border-radius: 3px;">abcd efgh ijkl mnop</code>)</li>
                    <li>Paste it in the App Password field below (without spaces)</li>
                </ol>
            </details>
        </div>
        """, unsafe_allow_html=True)
        
        # Get existing settings
        existing_settings = db.get_email_settings()
        
        with st.form("email_settings_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                smtp_server = st.text_input(
                    "SMTP Server",
                    value=existing_settings.get('smtp_server', 'smtp.gmail.com') if existing_settings else 'smtp.gmail.com',
                    help="Gmail: smtp.gmail.com, Outlook: smtp-mail.outlook.com"
                )
                
                smtp_port = st.number_input(
                    "SMTP Port",
                    value=existing_settings.get('smtp_port', 587) if existing_settings else 587,
                    min_value=1,
                    max_value=65535,
                    help="Usually 587 for TLS"
                )
            
            with col2:
                sender_email = st.text_input(
                    "Sender Email",
                    value=existing_settings.get('sender_email', '') if existing_settings else '',
                    placeholder="your-email@gmail.com"
                )
                
                sender_password = st.text_input(
                    "App Password (16-char)",
                    type="password",
                    value=existing_settings.get('sender_password', '') if existing_settings else '',
                    placeholder="xxxx xxxx xxxx xxxx",
                    help="⚠️ NOT your Gmail password! Generate from Google Account → Security → App Passwords"
                )
            
            recipient_emails = st.text_input(
                "Recipient Emails (comma-separated)",
                value=existing_settings.get('recipient_emails', '') if existing_settings else '',
                placeholder="admin@example.com, manager@example.com",
                help="Emails that will receive notifications"
            )
            
            st.markdown("---")
            st.markdown("### Notification Preferences")
            
            col1, col2 = st.columns(2)
            
            with col1:
                is_enabled = st.checkbox(
                    "Enable Email Notifications",
                    value=bool(existing_settings.get('is_enabled', 0)) if existing_settings else False,
                    help="Master switch for all email notifications"
                )
                
                auto_reorder_alerts = st.checkbox(
                    "Auto-Send Reorder Alerts",
                    value=bool(existing_settings.get('auto_send_reorder_alerts', 1)) if existing_settings else True,
                    help="Automatically email when items fall below reorder level"
                )
            
            with col2:
                auto_po_updates = st.checkbox(
                    "Auto-Send PO Updates",
                    value=bool(existing_settings.get('auto_send_po_updates', 1)) if existing_settings else True,
                    help="Automatically email PO status changes"
                )
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                save_btn = st.form_submit_button("💾 Save Settings", type="primary", use_container_width=True)
            
            with col2:
                test_btn = st.form_submit_button("📤 Test Email", use_container_width=True)
            
            if save_btn:
                if not sender_email or not sender_password:
                    show_message_box("Please enter sender email and password.", "warning")
                elif not recipient_emails:
                    show_message_box("Please enter at least one recipient email.", "warning")
                elif 'gmail' in smtp_server.lower() and len(sender_password.replace(' ', '')) != 16:
                    show_message_box(
                        "⚠️ Gmail App Password should be 16 characters. "
                        "Go to Google Account → Security → App Passwords to generate one.",
                        "warning"
                    )
                else:
                    # Remove spaces from app password
                    clean_password = sender_password.replace(' ', '')
                    
                    success = db.save_email_settings(
                        smtp_server=smtp_server,
                        smtp_port=smtp_port,
                        sender_email=sender_email,
                        sender_password=clean_password,
                        recipient_emails=recipient_emails,
                        is_enabled=is_enabled,
                        auto_send_reorder_alerts=auto_reorder_alerts,
                        auto_send_po_updates=auto_po_updates
                    )
                    
                    if success:
                        show_message_box("Email settings saved successfully!", "success", "Settings Saved")
                    else:
                        show_message_box("Failed to save settings.", "error")
            
            if test_btn:
                if not sender_email or not sender_password:
                    show_message_box("Please save email settings first before testing.", "warning")
                elif 'gmail' in smtp_server.lower() and len(sender_password.replace(' ', '')) != 16:
                    show_message_box(
                        "⚠️ Gmail requires a 16-character App Password, not your regular password. "
                        "Go to myaccount.google.com → Security → App Passwords to generate one.",
                        "error"
                    )
                else:
                    from notifications import test_email_connection
                    
                    with st.spinner("Sending test email..."):
                        result = test_email_connection()
                    
                    if result.get('success'):
                        show_message_box("Test email sent successfully! Check your inbox.", "success", "Test Passed")
                    else:
                        error_msg = result.get('message', 'Unknown error')
                        if 'Authentication' in error_msg:
                            show_message_box(
                                f"{error_msg}\n\n"
                                "💡 For Gmail: Use a 16-char App Password from Google Account → Security → App Passwords. "
                                "Regular passwords won't work!",
                                "error"
                            )
                        else:
                            show_message_box(f"Test failed: {error_msg}", "error")
        
        # Manual trigger section
        st.markdown("---")
        st.markdown("### Manual Alert Trigger")
        
        col1, col2, col3 = st.columns([2, 0.8, 1.2])
        
        with col1:
            st.info("Manually check inventory and send reorder alerts for items below reorder level.")
        
        with col2:
            force_resend = st.checkbox("Force re-send", key="settings_force_resend",
                                       help="Send alerts even if already sent in last 24 hours")
        
        with col3:
            if st.button("🚀 Send Reorder Alerts Now", use_container_width=True):
                from notifications import check_and_send_reorder_alerts
                
                with st.spinner("Checking inventory and sending alerts..."):
                    result = check_and_send_reorder_alerts(force=force_resend)
                
                if result.get('success'):
                    if result.get('items_alerted', 0) > 0:
                        show_message_box(
                            f"Sent alerts for {result['items_alerted']} items!",
                            "success",
                            "Alerts Sent"
                        )
                    elif result.get('already_alerted', 0) > 0:
                        show_message_box(
                            f"{result['already_alerted']} item(s) were already alerted in last 24 hours. "
                            "Check 'Force re-send' to send again.",
                            "warning"
                        )
                    else:
                        show_message_box(result['message'], "info")
                else:
                    show_message_box(f"Alert failed: {result.get('message')}", "error")
    
    with tab2:
        st.markdown("### Notification Logs")
        st.markdown("View history of sent notifications")
        
        logs = db.get_notification_logs(limit=100)
        
        if logs:
            # Summary metrics
            col1, col2, col3, col4 = st.columns(4)
            
            sent_count = len([l for l in logs if l.get('status') == 'Sent'])
            failed_count = len([l for l in logs if l.get('status') == 'Failed'])
            
            with col1:
                st.metric("Total Notifications", len(logs))
            with col2:
                st.metric("Sent Successfully", sent_count)
            with col3:
                st.metric("Failed", failed_count)
            with col4:
                success_rate = (sent_count / len(logs) * 100) if logs else 0
                st.metric("Success Rate", f"{success_rate:.1f}%")
            
            # Logs table
            import pandas as pd
            
            df = pd.DataFrame(logs)
            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')
            
            # Select and rename columns
            display_cols = ['created_at', 'notification_type', 'item_name', 'status', 'recipient_email']
            available_cols = [c for c in display_cols if c in df.columns]
            df_display = df[available_cols].copy()
            
            df_display.columns = ['Date/Time', 'Type', 'Item', 'Status', 'Recipient'][:len(available_cols)]
            
            # Color code status
            def highlight_status(row):
                if row.get('Status') == 'Sent':
                    return ['background-color: rgba(40, 167, 69, 0.2)'] * len(row)
                elif row.get('Status') == 'Failed':
                    return ['background-color: rgba(220, 53, 69, 0.2)'] * len(row)
                return [''] * len(row)
            
            st.dataframe(
                df_display.style.apply(highlight_status, axis=1),
                use_container_width=True,
                hide_index=True,
                height=400
            )
        else:
            st.info("No notification logs yet. Notifications will be logged here once emails are sent.")
    
    with tab3:
        st.markdown("### Admin User Management")
        
        # Current admin info
        if 'user' in st.session_state:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #1a202c 0%, #2d3748 100%); padding: 15px; border-radius: 10px; margin-bottom: 20px; border-left: 4px solid #4CAF50;">
                <h4 style="margin: 0 0 10px 0; color: #e2e8f0 !important;">Current User</h4>
                <p style="margin: 5px 0; color: #a0aec0 !important;">👤 {st.session_state.user.get('full_name', 'Admin')}</p>
                <p style="margin: 5px 0; color: #a0aec0 !important;">✉️ {st.session_state.user.get('email', '')}</p>
                <p style="margin: 5px 0; color: #a0aec0 !important;">🔑 Role: {st.session_state.user.get('role', 'Admin')}</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Change password section
        st.markdown("### Change Password")
        
        with st.form("change_password_form"):
            current_password = st.text_input("Current Password", type="password")
            new_password = st.text_input("New Password", type="password")
            confirm_password = st.text_input("Confirm New Password", type="password")
            
            if st.form_submit_button("🔐 Update Password", type="primary"):
                if not current_password or not new_password:
                    show_message_box("Please fill in all password fields.", "warning")
                elif new_password != confirm_password:
                    show_message_box("New passwords do not match.", "error")
                elif len(new_password) < 6:
                    show_message_box("New password must be at least 6 characters.", "warning")
                else:
                    # Verify current password
                    email = st.session_state.user.get('email', '')
                    verify = db.verify_admin(email, current_password)
                    
                    if verify:
                        success = db.update_admin_password(email, new_password)
                        if success:
                            show_message_box("Password updated successfully!", "success", "Password Changed")
                        else:
                            show_message_box("Failed to update password.", "error")
                    else:
                        show_message_box("Current password is incorrect.", "error")


if __name__ == "__main__":
    main()
