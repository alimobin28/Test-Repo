"""Inventory and stock management service."""
from typing import Optional, List
from datetime import datetime
from ..models.product import Inventory, StockMovement
from ..database.connection import execute_query, execute_write, get_connection


class InventoryService:
    MOVEMENT_IN = "IN"
    MOVEMENT_OUT = "OUT"
    MOVEMENT_ADJUSTMENT = "ADJUSTMENT"
    MOVEMENT_RESERVE = "RESERVE"
    MOVEMENT_UNRESERVE = "UNRESERVE"

    @staticmethod
    def get_inventory(product_id: int) -> Optional[Inventory]:
        rows = execute_query("SELECT * FROM inventory WHERE product_id=?", (product_id,))
        return Inventory.from_dict(rows[0]) if rows else None

    @staticmethod
    def get_all_inventory() -> List[dict]:
        return execute_query(
            """SELECT p.id, p.sku, p.name, p.unit_of_measure, p.reorder_level,
                      p.reorder_quantity, c.name as category_name,
                      COALESCE(i.quantity_on_hand, 0) as quantity_on_hand,
                      COALESCE(i.quantity_reserved, 0) as quantity_reserved,
                      COALESCE(i.quantity_on_order, 0) as quantity_on_order,
                      COALESCE(i.quantity_on_hand, 0) - COALESCE(i.quantity_reserved, 0) as quantity_available,
                      p.unit_price * COALESCE(i.quantity_on_hand, 0) as stock_value
               FROM products p
               LEFT JOIN inventory i ON p.id = i.product_id
               LEFT JOIN categories c ON p.category_id = c.id
               WHERE p.is_active=1
               ORDER BY p.name"""
        )

    @staticmethod
    def _do_adjust_stock(conn, product_id: int, quantity_change: int, movement_type: str,
                         reference_id: Optional[int] = None, reference_type: Optional[str] = None,
                         notes: str = "", created_by: Optional[int] = None):
        """Internal: adjust stock using existing connection."""
        cursor = conn.execute("SELECT * FROM inventory WHERE product_id=?", (product_id,))
        inv = cursor.fetchone()
        if not inv:
            raise ValueError(f"No inventory record for product {product_id}")
        new_qty = inv['quantity_on_hand'] + quantity_change
        if new_qty < 0:
            raise ValueError(
                f"Insufficient stock. Available: {inv['quantity_on_hand']}, Requested: {abs(quantity_change)}"
            )
        conn.execute(
            "UPDATE inventory SET quantity_on_hand=?, last_updated=? WHERE product_id=?",
            (new_qty, datetime.now().isoformat(), product_id)
        )
        conn.execute(
            """INSERT INTO stock_movements (product_id, movement_type, quantity,
               reference_id, reference_type, notes, created_by)
               VALUES (?,?,?,?,?,?,?)""",
            (product_id, movement_type, quantity_change, reference_id,
             reference_type, notes, created_by)
        )

    @staticmethod
    def adjust_stock(product_id: int, quantity_change: int, movement_type: str,
                     reference_id: Optional[int] = None, reference_type: Optional[str] = None,
                     notes: str = "", created_by: Optional[int] = None):
        """Adjust stock quantity and record movement."""
        with get_connection() as conn:
            InventoryService._do_adjust_stock(
                conn, product_id, quantity_change, movement_type,
                reference_id, reference_type, notes, created_by
            )

    @staticmethod
    def reserve_stock(product_id: int, quantity: int):
        """Reserve stock for a sales order."""
        with get_connection() as conn:
            cursor = conn.execute("SELECT * FROM inventory WHERE product_id=?", (product_id,))
            inv = cursor.fetchone()
            if not inv:
                raise ValueError("Product inventory not found")
            available = inv['quantity_on_hand'] - inv['quantity_reserved']
            if available < quantity:
                raise ValueError(
                    f"Insufficient available stock. Available: {available}, Requested: {quantity}"
                )
            conn.execute(
                "UPDATE inventory SET quantity_reserved=quantity_reserved+? WHERE product_id=?",
                (quantity, product_id)
            )

    @staticmethod
    def unreserve_stock(product_id: int, quantity: int):
        """Release reserved stock."""
        with get_connection() as conn:
            conn.execute(
                "UPDATE inventory SET quantity_reserved=MAX(0,quantity_reserved-?) WHERE product_id=?",
                (quantity, product_id)
            )

    @staticmethod
    def update_on_order(product_id: int, quantity_change: int):
        """Update quantity on order (from purchase orders)."""
        execute_write(
            "UPDATE inventory SET quantity_on_order=MAX(0,quantity_on_order+?) WHERE product_id=?",
            (quantity_change, product_id)
        )

    @staticmethod
    def get_stock_movements(product_id: Optional[int] = None, limit: int = 100) -> List[StockMovement]:
        q = """SELECT sm.*, p.name as product_name FROM stock_movements sm
               JOIN products p ON sm.product_id = p.id WHERE 1=1"""
        params = []
        if product_id:
            q += " AND sm.product_id=?"
            params.append(product_id)
        q += " ORDER BY sm.created_at DESC LIMIT ?"
        params.append(limit)
        return [StockMovement.from_dict(r) for r in execute_query(q, tuple(params))]

    @staticmethod
    def get_stock_value_summary() -> dict:
        rows = execute_query(
            """SELECT
                  COUNT(p.id) as total_products,
                  SUM(COALESCE(i.quantity_on_hand, 0)) as total_units,
                  SUM(p.cost_price * COALESCE(i.quantity_on_hand, 0)) as total_cost_value,
                  SUM(p.unit_price * COALESCE(i.quantity_on_hand, 0)) as total_retail_value
               FROM products p
               LEFT JOIN inventory i ON p.id = i.product_id
               WHERE p.is_active=1"""
        )
        return rows[0] if rows else {}
