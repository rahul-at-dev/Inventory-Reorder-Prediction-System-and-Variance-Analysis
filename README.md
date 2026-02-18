# Inventory Reorder Prediction System + Variance Analysis

A comprehensive inventory management system built with Python and Streamlit that helps you:
- Track production costs and analyze variances
- Predict reorder quantities to prevent stockouts
- Monitor inventory levels in real-time

## Features

### 1. Production Planning (BOM)
- Create production orders
- Add Bill of Materials (BOM) items with planned quantities and rates
- Track multiple orders simultaneously

### 2. Actual Consumption Recording
- Record actual material usage against plans
- Real-time variance calculation preview
- Link consumption to specific planning items

### 3. Variance Analysis
**Cost Variance Calculation:**
```
Planned Amount = Planned Quantity × Planned Rate
Actual Amount = Actual Quantity × Actual Rate
Variance = Actual Amount - Planned Amount
```

- Positive variance = Loss (spent more than planned)
- Negative variance = Profit/Savings (spent less than planned)

### 4. Inventory Control & Reorder Prediction
**Reorder Calculation:**
```
Reorder Level = (Daily Consumption × Lead Time) + Safety Stock
Reorder Quantity = Reorder Level - Current Stock
```

If Reorder Quantity > 0 → System generates a reorder alert

### 5. Reports & Dashboards
- **Dashboard**: Overview with key metrics and visualizations
- **Variance Report**: Detailed cost variance analysis with charts
- **Reorder Alerts**: Items requiring immediate reorder
- **Order Summary**: Order-wise profit/loss analysis

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. **Navigate to project directory:**
   ```bash
   cd Inventory_System
   ```

2. **Create a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Load sample data (optional):**
   ```bash
   python load_sample_data.py
   ```

5. **Run the application:**
   ```bash
   streamlit run app.py
   ```

6. **Open your browser** and go to `http://localhost:8501`

## Project Structure

```
Inventory_System/
├── app.py                  # Main Streamlit application
├── database.py             # Database operations (SQLite)
├── calculations.py         # Business logic & calculations
├── load_sample_data.py     # Sample data loader
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── inventory_system.db    # SQLite database (created on first run)
```

## Usage Examples

### Example 1: Cost Variance Analysis

**Planned:**
- Fabric: 100 kg @ ₹250 = ₹25,000

**Actual:**
- Fabric: 110 kg @ ₹260 = ₹28,600

**Result:**
- Variance = ₹3,600 (Loss)
- You spent ₹3,600 more than planned

### Example 2: Reorder Prediction

**Thread Inventory:**
- Daily consumption: 50 cones/day
- Current stock: 80 cones
- Lead time: 3 days
- Safety stock: 40 cones

**Calculation:**
- Reorder Level = (50 × 3) + 40 = 190 cones
- Reorder Quantity = 190 - 80 = 110 cones

**Result:** Reorder 110 cones NOW!

## System Workflow

1. **Enter Production Plan** → Define orders and BOM items
2. **Record Actual Usage** → Log actual consumption
3. **Calculate Variance** → System computes cost differences
4. **Check Stock Levels** → Monitor inventory status
5. **Predict Shortage** → System identifies items needing reorder
6. **Generate Reorder** → Get suggested order quantities

## Input Fields Reference

### Production Planning (BOM)
| Field | Description |
|-------|-------------|
| Item Name | Name of the material |
| Planned Quantity | Expected quantity needed |
| Planned Rate | Expected unit cost |

### Actual Consumption
| Field | Description |
|-------|-------------|
| Actual Quantity | Quantity actually used |
| Actual Rate | Actual unit cost paid |

### Inventory Control
| Field | Description |
|-------|-------------|
| Current Stock | Available quantity |
| Minimum Stock | Alert threshold |
| Daily Consumption | Average daily usage |
| Lead Time | Supplier delivery days |
| Safety Stock | Buffer stock quantity |

## Tech Stack

- **Python 3.8+**: Core programming language
- **Streamlit**: Web application framework
- **Pandas**: Data manipulation
- **Plotly**: Interactive visualizations
- **SQLite**: Local database storage

## Tips

- Run `python load_sample_data.py --clear` to reset the database
- Export reports to CSV for further analysis
- Check the Dashboard regularly for quick insights
- Set up proper safety stock levels to avoid stockouts

## License

MIT License - Feel free to use and modify for your needs.
