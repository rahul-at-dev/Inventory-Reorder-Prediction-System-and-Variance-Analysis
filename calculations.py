"""
Calculation module for Inventory Reorder Prediction System
Contains all business logic for variance and reorder calculations
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta


class VarianceStatus(Enum):
    LOSS = "Loss"
    PROFIT = "Profit"
    NEUTRAL = "Neutral"


class ReorderStatus(Enum):
    REORDER_NOW = "Reorder Now"
    LOW_STOCK = "Low Stock"
    ADEQUATE = "Adequate"


class RiskLevel(Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NONE = "NONE"


@dataclass
class VarianceResult:
    """Result of variance calculation"""
    planned_amount: float
    actual_amount: float
    difference: float
    status: VarianceStatus
    percentage_variance: float
    
    def to_dict(self) -> Dict:
        return {
            'planned_amount': self.planned_amount,
            'actual_amount': self.actual_amount,
            'difference': self.difference,
            'status': self.status.value,
            'percentage_variance': self.percentage_variance
        }


@dataclass
class ReorderResult:
    """Result of reorder prediction calculation"""
    item_name: str
    current_stock: float
    reorder_level: float
    reorder_quantity: float
    days_until_stockout: float
    status: ReorderStatus
    unit: str = "units"
    
    def to_dict(self) -> Dict:
        return {
            'item_name': self.item_name,
            'current_stock': self.current_stock,
            'reorder_level': self.reorder_level,
            'reorder_quantity': self.reorder_quantity,
            'days_until_stockout': self.days_until_stockout,
            'status': self.status.value,
            'unit': self.unit
        }


@dataclass
class ProductionRisk:
    """Result of production risk assessment"""
    item_name: str
    current_stock: float
    daily_consumption: float
    lead_time_days: int
    stock_needed_for_lead_time: float
    stock_deficit: float
    risk_level: RiskLevel
    estimated_downtime_days: float
    estimated_loss_amount: float
    recommendation: str
    
    def to_dict(self) -> Dict:
        return {
            'item_name': self.item_name,
            'current_stock': self.current_stock,
            'daily_consumption': self.daily_consumption,
            'lead_time_days': self.lead_time_days,
            'stock_needed_for_lead_time': self.stock_needed_for_lead_time,
            'stock_deficit': self.stock_deficit,
            'risk_level': self.risk_level.value,
            'estimated_downtime_days': self.estimated_downtime_days,
            'estimated_loss_amount': self.estimated_loss_amount,
            'recommendation': self.recommendation
        }


def calculate_production_risk(item_name: str, current_stock: float, 
                              daily_consumption: float, lead_time_days: int,
                              cost_per_downtime_day: float = 10000.0) -> ProductionRisk:
    """
    Calculate production risk for an item
    
    Risk assessment based on:
    - Stock needed for lead time = Daily Consumption × Lead Time
    - If Current Stock < Stock Needed → Production at risk
    
    Risk Levels:
    - CRITICAL: Stock will run out before lead time (deficit > 50%)
    - HIGH: Stock will run out during lead time (deficit 25-50%)
    - MEDIUM: Stock will run out near end of lead time (deficit 10-25%)
    - LOW: Stock is marginally sufficient (deficit 0-10%)
    - NONE: Adequate stock for lead time
    """
    if daily_consumption <= 0:
        return ProductionRisk(
            item_name=item_name,
            current_stock=current_stock,
            daily_consumption=0,
            lead_time_days=lead_time_days,
            stock_needed_for_lead_time=0,
            stock_deficit=0,
            risk_level=RiskLevel.NONE,
            estimated_downtime_days=0,
            estimated_loss_amount=0,
            recommendation="No consumption recorded - check data"
        )
    
    stock_needed = daily_consumption * lead_time_days
    stock_deficit = max(0, stock_needed - current_stock)
    deficit_percentage = (stock_deficit / stock_needed * 100) if stock_needed > 0 else 0
    
    # Calculate downtime days
    days_of_stock = current_stock / daily_consumption if daily_consumption > 0 else float('inf')
    downtime_days = max(0, lead_time_days - days_of_stock) if days_of_stock < lead_time_days else 0
    
    # Determine risk level
    if deficit_percentage > 50:
        risk_level = RiskLevel.CRITICAL
        recommendation = f"URGENT: Order immediately! Stock will run out in {days_of_stock:.1f} days. Need {stock_deficit:.0f} units minimum."
    elif deficit_percentage > 25:
        risk_level = RiskLevel.HIGH
        recommendation = f"High priority: Place order now. {downtime_days:.1f} days of production at risk."
    elif deficit_percentage > 10:
        risk_level = RiskLevel.MEDIUM
        recommendation = f"Order soon: Stock may become insufficient. Consider expedited shipping."
    elif deficit_percentage > 0:
        risk_level = RiskLevel.LOW
        recommendation = f"Monitor closely: Stock is marginally sufficient for lead time."
    else:
        risk_level = RiskLevel.NONE
        recommendation = f"Stock adequate: {days_of_stock:.1f} days of supply available."
    
    return ProductionRisk(
        item_name=item_name,
        current_stock=current_stock,
        daily_consumption=daily_consumption,
        lead_time_days=lead_time_days,
        stock_needed_for_lead_time=round(stock_needed, 2),
        stock_deficit=round(stock_deficit, 2),
        risk_level=risk_level,
        estimated_downtime_days=round(downtime_days, 2),
        estimated_loss_amount=round(downtime_days * cost_per_downtime_day, 2),
        recommendation=recommendation
    )


def estimate_production_loss(items_at_risk: List[ProductionRisk], 
                             cost_per_downtime_day: float = 10000.0) -> Dict:
    """
    Estimate total production loss from all items at risk
    
    Returns summary of:
    - Total items at risk
    - Total estimated downtime
    - Total estimated loss
    - Items by risk level
    """
    total_downtime = sum(item.estimated_downtime_days for item in items_at_risk)
    total_loss = sum(item.estimated_loss_amount for item in items_at_risk)
    
    by_risk_level = {
        'CRITICAL': [],
        'HIGH': [],
        'MEDIUM': [],
        'LOW': []
    }
    
    for item in items_at_risk:
        if item.risk_level != RiskLevel.NONE:
            by_risk_level[item.risk_level.value].append(item.item_name)
    
    return {
        'total_items_at_risk': len([i for i in items_at_risk if i.risk_level != RiskLevel.NONE]),
        'total_estimated_downtime_days': round(total_downtime, 2),
        'total_estimated_loss': round(total_loss, 2),
        'critical_items': by_risk_level['CRITICAL'],
        'high_risk_items': by_risk_level['HIGH'],
        'medium_risk_items': by_risk_level['MEDIUM'],
        'low_risk_items': by_risk_level['LOW']
    }


def get_items_needing_reorder(inventory_data: List[Dict], 
                              lead_time_days: int = 7) -> List[Dict]:
    """
    Check all inventory items and return those needing reorder
    Based on: Current Stock ≤ Reorder Level
    """
    items_to_reorder = []
    
    for item in inventory_data:
        current_stock = item.get('current_stock', 0)
        reorder_level = item.get('reorder_level', 0)
        
        if current_stock <= reorder_level:
            items_to_reorder.append({
                'item_name': item.get('item_name', 'Unknown'),
                'current_stock': current_stock,
                'reorder_level': reorder_level,
                'reorder_quantity': item.get('reorder_quantity', 0),
                'unit': item.get('unit', 'units'),
                'urgency': 'CRITICAL' if current_stock == 0 else 
                          'HIGH' if current_stock < reorder_level * 0.5 else 'NORMAL'
            })
    
    return sorted(items_to_reorder, key=lambda x: x['current_stock'])


def calculate_variance_trend(variance_history: List[Dict]) -> Dict:
    """
    Analyze variance trend over time
    
    Returns:
    - trend_direction: 'improving', 'worsening', 'stable'
    - average_variance_percentage
    - worst_period
    - best_period
    """
    if not variance_history or len(variance_history) < 2:
        return {
            'trend_direction': 'insufficient_data',
            'average_variance_percentage': 0,
            'worst_period': None,
            'best_period': None,
            'recommendation': 'Need more data for trend analysis'
        }
    
    # Extract variance percentages
    variances = [h.get('variance_percentage', 0) for h in variance_history]
    dates = [h.get('recorded_date', '') for h in variance_history]
    
    # Calculate trend (positive variance = loss, so decreasing is improving)
    recent_avg = sum(variances[-3:]) / min(3, len(variances[-3:]))
    older_avg = sum(variances[:-3]) / max(1, len(variances[:-3])) if len(variances) > 3 else variances[0]
    
    if recent_avg < older_avg - 2:
        trend_direction = 'improving'
        recommendation = 'Cost control measures are working. Continue current practices.'
    elif recent_avg > older_avg + 2:
        trend_direction = 'worsening'
        recommendation = 'Variance is increasing. Review recent rate changes and consumption patterns.'
    else:
        trend_direction = 'stable'
        recommendation = 'Variance is stable. Look for optimization opportunities.'
    
    # Find best and worst periods
    max_var_idx = variances.index(max(variances))
    min_var_idx = variances.index(min(variances))
    
    return {
        'trend_direction': trend_direction,
        'average_variance_percentage': round(sum(variances) / len(variances), 2),
        'worst_period': {'date': dates[max_var_idx], 'variance': variances[max_var_idx]},
        'best_period': {'date': dates[min_var_idx], 'variance': variances[min_var_idx]},
        'recommendation': recommendation
    }


def calculate_planned_amount(planned_qty: float, planned_rate: float) -> float:
    """
    Calculate planned amount
    Planned Amount = Planned Quantity × Planned Rate
    """
    return round(planned_qty * planned_rate, 2)


def calculate_actual_amount(actual_qty: float, actual_rate: float) -> float:
    """
    Calculate actual amount
    Actual Amount = Actual Quantity × Actual Rate
    """
    return round(actual_qty * actual_rate, 2)


def calculate_variance(planned_qty: float, planned_rate: float, 
                       actual_qty: float, actual_rate: float) -> VarianceResult:
    """
    Calculate cost variance
    
    Variance = Actual Amount - Planned Amount
    Positive = Loss (spent more than planned)
    Negative = Profit (spent less than planned)
    """
    planned_amount = calculate_planned_amount(planned_qty, planned_rate)
    actual_amount = calculate_actual_amount(actual_qty, actual_rate)
    difference = round(actual_amount - planned_amount, 2)
    
    # Determine status
    if difference > 0:
        status = VarianceStatus.LOSS
    elif difference < 0:
        status = VarianceStatus.PROFIT
    else:
        status = VarianceStatus.NEUTRAL
    
    # Calculate percentage variance
    if planned_amount > 0:
        percentage_variance = round((difference / planned_amount) * 100, 2)
    else:
        percentage_variance = 0.0
    
    return VarianceResult(
        planned_amount=planned_amount,
        actual_amount=actual_amount,
        difference=difference,
        status=status,
        percentage_variance=percentage_variance
    )


def calculate_reorder_level(daily_consumption: float, lead_time_days: int, 
                            safety_stock: float) -> float:
    """
    Calculate reorder level
    Reorder Level = (Daily Consumption × Lead Time) + Safety Stock
    """
    return round((daily_consumption * lead_time_days) + safety_stock, 2)


def calculate_reorder_quantity(reorder_level: float, current_stock: float) -> float:
    """
    Calculate reorder quantity
    Reorder Quantity = Reorder Level - Current Stock
    If negative, return 0 (no reorder needed)
    """
    quantity = reorder_level - current_stock
    return round(max(0, quantity), 2)


def calculate_days_until_stockout(current_stock: float, daily_consumption: float) -> float:
    """
    Calculate days until stock runs out
    Days = Current Stock / Daily Consumption
    """
    if daily_consumption <= 0:
        return float('inf')  # Never runs out if no consumption
    return round(current_stock / daily_consumption, 1)


def predict_reorder(item_name: str, current_stock: float, daily_consumption: float,
                    lead_time_days: int, safety_stock: float, 
                    minimum_stock: float = 0, unit: str = "units") -> ReorderResult:
    """
    Complete reorder prediction for an inventory item
    
    Returns reorder analysis including:
    - Reorder level
    - Reorder quantity (if needed)
    - Days until stockout
    - Status (Reorder Now / Low Stock / Adequate)
    """
    reorder_level = calculate_reorder_level(daily_consumption, lead_time_days, safety_stock)
    reorder_quantity = calculate_reorder_quantity(reorder_level, current_stock)
    days_until_stockout = calculate_days_until_stockout(current_stock, daily_consumption)
    
    # Determine status
    if reorder_quantity > 0:
        status = ReorderStatus.REORDER_NOW
    elif current_stock <= minimum_stock or days_until_stockout <= lead_time_days:
        status = ReorderStatus.LOW_STOCK
    else:
        status = ReorderStatus.ADEQUATE
    
    return ReorderResult(
        item_name=item_name,
        current_stock=current_stock,
        reorder_level=reorder_level,
        reorder_quantity=reorder_quantity,
        days_until_stockout=days_until_stockout,
        status=status,
        unit=unit
    )


def analyze_all_inventory(inventory_items: List[Dict]) -> List[ReorderResult]:
    """
    Analyze all inventory items and return reorder predictions
    """
    results = []
    for item in inventory_items:
        result = predict_reorder(
            item_name=item['item_name'],
            current_stock=item['current_stock'],
            daily_consumption=item['daily_consumption'],
            lead_time_days=item['lead_time_days'],
            safety_stock=item['safety_stock'],
            minimum_stock=item.get('minimum_stock', 0),
            unit=item.get('unit', 'units')
        )
        results.append(result)
    return results


def get_reorder_alerts(inventory_items: List[Dict]) -> List[ReorderResult]:
    """
    Get only items that need reordering
    """
    all_results = analyze_all_inventory(inventory_items)
    return [r for r in all_results if r.status == ReorderStatus.REORDER_NOW]


def calculate_order_totals(planning_items: List[Dict], 
                           consumption_records: Dict[int, Dict]) -> Dict:
    """
    Calculate totals for an order
    
    Args:
        planning_items: List of planning items for the order
        consumption_records: Dict mapping planning_id to consumption record
        
    Returns:
        Dict with total_planned, total_actual, total_variance
    """
    total_planned = 0.0
    total_actual = 0.0
    
    for item in planning_items:
        planned = calculate_planned_amount(item['planned_quantity'], item['planned_rate'])
        total_planned += planned
        
        if item['id'] in consumption_records:
            consumption = consumption_records[item['id']]
            actual = calculate_actual_amount(
                consumption['actual_quantity'], 
                consumption['actual_rate']
            )
            total_actual += actual
    
    return {
        'total_planned': round(total_planned, 2),
        'total_actual': round(total_actual, 2),
        'total_variance': round(total_actual - total_planned, 2)
    }


def format_currency(amount: float, symbol: str = "₹") -> str:
    """Format amount as currency"""
    if amount >= 0:
        return f"{symbol}{amount:,.2f}"
    else:
        return f"-{symbol}{abs(amount):,.2f}"


def format_variance_display(variance: float, symbol: str = "₹") -> Tuple[str, str]:
    """
    Format variance for display
    Returns: (formatted_string, status_color)
    """
    if variance > 0:
        return f"+{symbol}{variance:,.2f} (Loss)", "red"
    elif variance < 0:
        return f"-{symbol}{abs(variance):,.2f} (Savings)", "green"
    else:
        return f"{symbol}0.00 (On Target)", "gray"


def get_variance_summary_stats(variance_data: List[Dict]) -> Dict:
    """
    Calculate summary statistics for variance report
    """
    total_planned = sum(item.get('planned_amount', 0) or 0 for item in variance_data)
    total_actual = sum(item.get('actual_amount', 0) or 0 for item in variance_data)
    total_variance = total_actual - total_planned
    
    loss_items = [item for item in variance_data if (item.get('variance', 0) or 0) > 0]
    profit_items = [item for item in variance_data if (item.get('variance', 0) or 0) < 0]
    
    return {
        'total_planned': round(total_planned, 2),
        'total_actual': round(total_actual, 2),
        'total_variance': round(total_variance, 2),
        'variance_percentage': round((total_variance / total_planned * 100), 2) if total_planned > 0 else 0,
        'items_with_loss': len(loss_items),
        'items_with_profit': len(profit_items),
        'total_loss_amount': round(sum(item.get('variance', 0) or 0 for item in loss_items), 2),
        'total_savings_amount': round(abs(sum(item.get('variance', 0) or 0 for item in profit_items)), 2)
    }


def get_reorder_summary_stats(reorder_results: List[ReorderResult]) -> Dict:
    """
    Calculate summary statistics for reorder analysis
    """
    reorder_now = [r for r in reorder_results if r.status == ReorderStatus.REORDER_NOW]
    low_stock = [r for r in reorder_results if r.status == ReorderStatus.LOW_STOCK]
    adequate = [r for r in reorder_results if r.status == ReorderStatus.ADEQUATE]
    
    total_reorder_qty = sum(r.reorder_quantity for r in reorder_now)
    
    # Find most critical (lowest days until stockout)
    critical_items = sorted(
        [r for r in reorder_results if r.days_until_stockout != float('inf')],
        key=lambda x: x.days_until_stockout
    )[:5]
    
    return {
        'total_items': len(reorder_results),
        'reorder_now_count': len(reorder_now),
        'low_stock_count': len(low_stock),
        'adequate_count': len(adequate),
        'total_reorder_quantity': total_reorder_qty,
        'critical_items': [r.to_dict() for r in critical_items]
    }
