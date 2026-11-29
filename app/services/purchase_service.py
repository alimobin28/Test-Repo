"""Purchase Order management service."""
from typing import Optional, List
from datetime import datetime, date, timedelta
from ..models.order import PurchaseOrder, PurchaseOrderItem
from ..database.connection import execute_query, execute_write, get_connection
from .inventory_service import InventoryService


class PurchaseService:
    TAX_RATE = 0.10  # 10% tax

    @staticmethod
    def _generate_po_number() -> str:
        rows = execute_query("SELECT COUNT(*) as cnt FROM purchase_orders")
        num = (rows[0]['cnt'] if rows else 0) + 1
        return f"PO-{datetime.now().strftime('%Y%m')}-{num:04d}"

    @staticmethod
    def create_order(supplier_id: int, order_date: str, expected_date: str,
                     notes: str, created_by: Optional[int],
                     items: List[dict]) -> int:
        """Create a purchase order with line items."""
        if not items:
            raise ValueError("Purchase order must have at least one item")

        po_number = PurchaseService._generate_po_number()
        subtotal = sum(item['quantity'] * item['unit_cost'] for item in items)
        tax_amount = subtotal * PurchaseService.TAX_RATE
        total_amount = subtotal + tax_amount

        with get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO purchase_orders (po_number, supplier_id, status, order_date,
                   expected_date, subtotal, tax_amount, total_amount, notes, created_by)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (po_number, supplier_id, 'draft', order_date, expected_date,
                 subtotal, tax_amount, total_amount, notes, created_by)
            )
            po_id = cursor.lastrowid

            for item in items:
                total_cost = item['quantity'] * item['unit_cost']
                conn.execute(
                    """INSERT INTO purchase_order_items (po_id, product_id, quantity_ordered,
                       unit_cost, total_cost) VALUES (?,?,?,?,?)""",
                    (po_id, item['product_id'], item['quantity'], item['unit_cost'], total_cost)
                )

        return po_id

    @staticmethod
    def get_all(status_filter: Optional[str] = None) -> List[PurchaseOrder]:
        q = """SELECT po.*, s.name as supplier_name FROM purchase_orders po
               JOIN suppliers s ON po.supplier_id = s.id WHERE 1=1"""
        params = []
        if status_filter:
            q += " AND po.status=?"
            params.append(status_filter)
        q += " ORDER BY po.created_at DESC"
        return [PurchaseOrder.from_dict(r) for r in execute_query(q, tuple(params))]

    @staticmethod
    def get_by_id(po_id: int) -> Optional[PurchaseOrder]:
        rows = execute_query(
            """SELECT po.*, s.name as supplier_name FROM purchase_orders po
               JOIN suppliers s ON po.supplier_id=s.id WHERE po.id=?""",
            (po_id,)
        )
        if not rows:
            return None
        po = PurchaseOrder.from_dict(rows[0])
        # Load items
        item_rows = execute_query(
            """SELECT poi.*, p.name as product_name, p.sku FROM purchase_order_items poi
               JOIN products p ON poi.product_id=p.id WHERE poi.po_id=?""",
            (po_id,)
        )
        po.items = [PurchaseOrderItem.from_dict(r) for r in item_rows]
        return po

    @staticmethod
    def confirm_order(po_id: int):
        """Confirm a draft PO - updates on-order quantities."""
        po = PurchaseService.get_by_id(po_id)
        if not po:
            raise ValueError("Purchase order not found")
        if po.status != 'draft':
            raise ValueError(f"Cannot confirm order with status '{po.status}'")

        with get_connection() as conn:
            conn.execute("UPDATE purchase_orders SET status='confirmed' WHERE id=?", (po_id,))

        # Update on-order quantities
        for item in po.items:
            InventoryService.update_on_order(item.product_id, item.quantity_ordered)

    @staticmethod
    def receive_order(po_id: int, received_items: List[dict], created_by: Optional[int] = None):
        """Receive goods from a purchase order - updates inventory."""
        po = PurchaseService.get_by_id(po_id)
        if not po:
            raise ValueError("Purchase order not found")
        if po.status not in ('confirmed', 'pending'):
            raise ValueError(f"Cannot receive order with status '{po.status}'")

        with get_connection() as conn:
            for item_data in received_items:
                po_item_id = item_data['po_item_id']
                qty_received = item_data['quantity_received']

                if qty_received <= 0:
                    continue

                # Update PO item
                cursor = conn.execute(
                    "SELECT * FROM purchase_order_items WHERE id=?", (po_item_id,)
                )
                poi = cursor.fetchone()
                if not poi:
                    continue

                new_received = poi['quantity_received'] + qty_received
                conn.execute(
                    "UPDATE purchase_order_items SET quantity_received=? WHERE id=?",
                    (new_received, po_item_id)
                )

                # Adjust inventory (IN) using same connection
                try:
                    InventoryService._do_adjust_stock(
                        conn, poi['product_id'], qty_received,
                        InventoryService.MOVEMENT_IN,
                        po_id, 'purchase_order',
                        f"Received from PO {po.po_number}",
                        created_by
                    )
                    # Reduce on-order quantity
                    conn.execute(
                        "UPDATE inventory SET quantity_on_order=MAX(0,quantity_on_order-?) WHERE product_id=?",
                        (qty_received, poi['product_id'])
                    )
                except Exception as e:
                    raise ValueError(f"Stock update failed: {e}")

            conn.execute(
                "UPDATE purchase_orders SET status='received', received_date=? WHERE id=?",
                (date.today().isoformat(), po_id)
            )

        # Create invoice for received PO
        from .invoice_service import InvoiceService
        InvoiceService.create_purchase_invoice(po_id)

    @staticmethod
    def cancel_order(po_id: int):
        po = PurchaseService.get_by_id(po_id)
        if not po:
            raise ValueError("Purchase order not found")
        if po.status == 'received':
            raise ValueError("Cannot cancel a received order")

        with get_connection() as conn:
            conn.execute("UPDATE purchase_orders SET status='cancelled' WHERE id=?", (po_id,))
            # Restore on-order quantities if confirmed
            if po.status == 'confirmed':
                for item in po.items:
                    InventoryService.update_on_order(item.product_id, -item.quantity_ordered)

    @staticmethod
    def get_stats() -> dict:
        rows = execute_query(
            """SELECT
                  COUNT(*) as total_orders,
                  SUM(CASE WHEN status='draft' THEN 1 ELSE 0 END) as draft_count,
                  SUM(CASE WHEN status='confirmed' THEN 1 ELSE 0 END) as confirmed_count,
                  SUM(CASE WHEN status='received' THEN 1 ELSE 0 END) as received_count,
                  SUM(CASE WHEN status='received' THEN total_amount ELSE 0 END) as total_received_value
               FROM purchase_orders"""
        )
        return rows[0] if rows else {}
