"""Utility functions for formatting."""


def format_currency(amount: float, currency: str = "$") -> str:
    if amount is None:
        return f"{currency}0.00"
    return f"{currency}{amount:,.2f}"


def format_number(number) -> str:
    if number is None:
        return "0"
    return f"{int(number):,}"


def format_percent(value: float) -> str:
    if value is None:
        return "0.0%"
    return f"{value:.1f}%"


def status_color(status: str) -> str:
    colors = {
        'draft': '#6c757d',
        'pending': '#ffc107',
        'confirmed': '#17a2b8',
        'received': '#28a745',
        'shipped': '#007bff',
        'delivered': '#28a745',
        'cancelled': '#dc3545',
        'paid': '#28a745',
        'unpaid': '#dc3545',
        'partial': '#ffc107',
        'active': '#28a745',
        'inactive': '#6c757d',
    }
    return colors.get(status.lower(), '#6c757d')


def truncate(text: str, max_len: int = 50) -> str:
    if not text:
        return ""
    return text if len(text) <= max_len else text[:max_len - 3] + "..."
