"""Sales Order management service."""
from typing import Optional, List
from datetime import datetime, date
from ..models.order import SalesOrder, SalesOrderItem
from ..database.connection import execute_query, execute_write, get_connection
from .inventory_service import InventoryService


class SalesService:
    TAX_RATE = 0.08  # 8% sales tax

    @staticmethod
    def _generate_so_number() -> str:
        rows = execute_query("SELECT COUNT(*) as cnt FROM sales_orders")
        num = (rows[0]['cnt'] if rows else 0) + 1
        return f"SO-{datetime.now().strftime('%Y%m')}-{num:04d}"

    @staticmethod
    def create_order(customer_id: int, order_date: str, required_date: str,
                     notes: str, created_by: Optional[int],
                     items: List[dict]) -> int:
        """Create a sales order and reserve stock."""
        if not items:
            raise ValueError("Sales order must have at least one item")

        so_number = SalesService._generate_so_number()

        # Validate stock availability
        for item in items:
            inv = InventoryService.get_inventory(item['product_id'])
            if not inv:
                raise ValueError(f"No inventory for product {item['product_id']}")
            available = inv.quantity_available
            if available < item['quantity']:
                raise ValueError(
                    f"Insufficient stock for product {item['product_id']}. "
                    f"Available: {available}, Requested: {item['quantity']}"
                )

        # Calculate totals
        subtotal = sum(
            item['quantity'] * item['unit_price'] * (1 - item.get('discount', 0) / 100)
            for item in items
        )
        discount_amount = sum(
            item['quantity'] * item['unit_price'] * item.get('discount', 0) / 100
            for item in items
        )
        tax_amount = subtotal * SalesService.TAX_RATE
        total_amount = subtotal + tax_amount

        with get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO sales_orders (so_number, customer_id, status, order_date,
                   required_date, subtotal, discount_amount, tax_amount, total_amount, notes, created_by)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (so_number, customer_id, 'draft', order_date, required_date,
                 subtotal, discount_amount, tax_amount, total_amount, notes, created_by)
            )
            so_id = cursor.lastrowid

            for item in items:
                disc = item.get('discount', 0)
                total_price = item['quantity'] * item['unit_price'] * (1 - disc / 100)
                conn.execute(
                    """INSERT INTO sales_order_items (so_id, product_id, quantity_ordered,
                       unit_price, discount_percent, total_price) VALUES (?,?,?,?,?,?)""",
                    (so_id, item['product_id'], item['quantity'],
                     item['unit_price'], disc, total_price)
                )

        return so_id

    @staticmethod
    def get_all(status_filter: Optional[str] = None) -> List[SalesOrder]:
        q = """SELECT so.*, c.name as customer_name FROM sales_orders so
               JOIN customers c ON so.customer_id = c.id WHERE 1=1"""
        params = []
        if status_filter:
            q += " AND so.status=?"
            params.append(status_filter)
        q += " ORDER BY so.created_at DESC"
        return [SalesOrder.from_dict(r) for r in execute_query(q, tuple(params))]

    @staticmethod
    def get_by_id(so_id: int) -> Optional[SalesOrder]:
        rows = execute_query(
            """SELECT so.*, c.name as customer_name FROM sales_orders so
               JOIN customers c ON so.customer_id=c.id WHERE so.id=?""",
            (so_id,)
        )
        if not rows:
            return None
        so = SalesOrder.from_dict(rows[0])
        item_rows = execute_query(
            """SELECT soi.*, p.name as product_name, p.sku FROM sales_order_items soi
               JOIN products p ON soi.product_id=p.id WHERE soi.so_id=?""",
            (so_id,)
        )
        so.items = [SalesOrderItem.from_dict(r) for r in item_rows]
        return so

    @staticmethod
    def confirm_order(so_id: int):
        """Confirm order - reserve stock."""
        so = SalesService.get_by_id(so_id)
        if not so:
            raise ValueError("Sales order not found")
        if so.status != 'draft':
            raise ValueError(f"Cannot confirm order with status '{so.status}'")

        # Reserve stock for all items
        for item in so.items:
            try:
                InventoryService.reserve_stock(item.product_id, item.quantity_ordered)
            except ValueError as e:
                raise ValueError(f"Stock reservation failed: {e}")

        execute_write("UPDATE sales_orders SET status='confirmed' WHERE id=?", (so_id,))

    @staticmethod
    def ship_order(so_id: int, created_by: Optional[int] = None):
        """Ship order - deduct from inventory, create invoice."""
        so = SalesService.get_by_id(so_id)
        if not so:
            raise ValueError("Sales order not found")
        if so.status != 'confirmed':
            raise ValueError(f"Cannot ship order with status '{so.status}'")

        with get_connection() as conn:
            for item in so.items:
                # Deduct from inventory using same connection
                InventoryService._do_adjust_stock(
                    conn, item.product_id, -item.quantity_ordered,
                    InventoryService.MOVEMENT_OUT,
                    so_id, 'sales_order',
                    f"Shipped with SO {so.so_number}",
                    created_by
                )
                # Unreserve using same connection
                conn.execute(
                    "UPDATE inventory SET quantity_reserved=MAX(0,quantity_reserved-?) WHERE product_id=?",
                    (item.quantity_ordered, item.product_id)
                )

                # Update shipped qty
                conn.execute(
                    "UPDATE sales_order_items SET quantity_shipped=? WHERE id=?",
                    (item.quantity_ordered, item.id)
                )

            conn.execute(
                "UPDATE sales_orders SET status='shipped', shipped_date=? WHERE id=?",
                (date.today().isoformat(), so_id)
            )

        # Create invoice
        from .invoice_service import InvoiceService
        InvoiceService.create_sales_invoice(so_id)

        # Update customer balance
        from .stakeholder_service import CustomerService
        CustomerService.update_balance(so.customer_id, so.total_amount)

    @staticmethod
    def cancel_order(so_id: int):
        so = SalesService.get_by_id(so_id)
        if not so:
            raise ValueError("Sales order not found")
        if so.status in ('shipped', 'delivered'):
            raise ValueError("Cannot cancel a shipped order")

        with get_connection() as conn:
            if so.status == 'confirmed':
                for item in so.items:
                    InventoryService.unreserve_stock(item.product_id, item.quantity_ordered)
            conn.execute("UPDATE sales_orders SET status='cancelled' WHERE id=?", (so_id,))

    @staticmethod
    def get_stats() -> dict:
        rows = execute_query(
            """SELECT
                  COUNT(*) as total_orders,
                  SUM(CASE WHEN status='draft' THEN 1 ELSE 0 END) as draft_count,
                  SUM(CASE WHEN status='confirmed' THEN 1 ELSE 0 END) as confirmed_count,
                  SUM(CASE WHEN status='shipped' THEN 1 ELSE 0 END) as shipped_count,
                  SUM(CASE WHEN status IN ('shipped','delivered') THEN total_amount ELSE 0 END) as total_revenue
               FROM sales_orders"""
        )
        return rows[0] if rows else {}

    @staticmethod
    def get_top_products(limit: int = 10) -> List[dict]:
        return execute_query(
            """SELECT p.name, p.sku,
                      SUM(soi.quantity_ordered) as total_sold,
                      SUM(soi.total_price) as total_revenue
               FROM sales_order_items soi
               JOIN products p ON soi.product_id = p.id
               JOIN sales_orders so ON soi.so_id = so.id
               WHERE so.status IN ('shipped','delivered')
               GROUP BY p.id ORDER BY total_sold DESC LIMIT ?""",
            (limit,)
        )

    @staticmethod
    def get_monthly_sales() -> List[dict]:
        return execute_query(
            """SELECT strftime('%Y-%m', order_date) as month,
                      COUNT(*) as order_count,
                      SUM(total_amount) as revenue
               FROM sales_orders
               WHERE status IN ('shipped','delivered')
               GROUP BY month ORDER BY month DESC LIMIT 12"""
        )
