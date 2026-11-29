"""Reports and analytics service."""
from typing import List, Dict, Any, Optional
from ..database.connection import execute_query


class ReportService:
    @staticmethod
    def get_dashboard_summary() -> Dict[str, Any]:
        """Get key metrics for dashboard."""
        # Sales stats
        sales = execute_query(
            """SELECT
                  COUNT(*) as total_orders,
                  SUM(CASE WHEN status IN ('shipped','delivered') THEN total_amount ELSE 0 END) as revenue,
                  COUNT(CASE WHEN status='draft' THEN 1 END) as pending_orders
               FROM sales_orders"""
        )
        # Purchase stats
        purchases = execute_query(
            """SELECT
                  COUNT(*) as total_po,
                  SUM(CASE WHEN status='received' THEN total_amount ELSE 0 END) as total_spent
               FROM purchase_orders"""
        )
        # Inventory stats
        inv = execute_query(
            """SELECT
                  COUNT(*) as total_products,
                  SUM(quantity_on_hand) as total_units,
                  SUM(CASE WHEN quantity_on_hand <= (SELECT reorder_level FROM products WHERE id=product_id) THEN 1 ELSE 0 END) as low_stock_count
               FROM inventory i
               JOIN products p ON i.product_id = p.id
               WHERE p.is_active=1"""
        )
        # Customer stats
        customers = execute_query(
            "SELECT COUNT(*) as total FROM customers WHERE is_active=1"
        )
        # Supplier stats
        suppliers = execute_query(
            "SELECT COUNT(*) as total FROM suppliers WHERE is_active=1"
        )
        # Outstanding invoices
        invoices = execute_query(
            """SELECT
                  SUM(CASE WHEN invoice_type='sales' AND status IN ('unpaid','partial')
                      THEN total_amount-amount_paid ELSE 0 END) as outstanding_ar,
                  SUM(CASE WHEN invoice_type='purchase' AND status IN ('unpaid','partial')
                      THEN total_amount-amount_paid ELSE 0 END) as outstanding_ap
               FROM invoices"""
        )

        return {
            'sales': sales[0] if sales else {},
            'purchases': purchases[0] if purchases else {},
            'inventory': inv[0] if inv else {},
            'customers': customers[0] if customers else {},
            'suppliers': suppliers[0] if suppliers else {},
            'invoices': invoices[0] if invoices else {}
        }

    @staticmethod
    def get_sales_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[dict]:
        q = """SELECT so.so_number, c.name as customer, so.order_date,
                      so.status, so.subtotal, so.discount_amount, so.tax_amount, so.total_amount
               FROM sales_orders so JOIN customers c ON so.customer_id=c.id
               WHERE so.status IN ('confirmed','shipped','delivered')"""
        params = []
        if start_date:
            q += " AND so.order_date >= ?"
            params.append(start_date)
        if end_date:
            q += " AND so.order_date <= ?"
            params.append(end_date)
        q += " ORDER BY so.order_date DESC"
        return execute_query(q, tuple(params))

    @staticmethod
    def get_purchase_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[dict]:
        q = """SELECT po.po_number, s.name as supplier, po.order_date,
                      po.status, po.subtotal, po.tax_amount, po.total_amount
               FROM purchase_orders po JOIN suppliers s ON po.supplier_id=s.id
               WHERE po.status IN ('confirmed','received')"""
        params = []
        if start_date:
            q += " AND po.order_date >= ?"
            params.append(start_date)
        if end_date:
            q += " AND po.order_date <= ?"
            params.append(end_date)
        q += " ORDER BY po.order_date DESC"
        return execute_query(q, tuple(params))

    @staticmethod
    def get_inventory_report() -> List[dict]:
        return execute_query(
            """SELECT p.sku, p.name, c.name as category, p.unit_of_measure,
                      COALESCE(i.quantity_on_hand,0) as qty_on_hand,
                      COALESCE(i.quantity_reserved,0) as qty_reserved,
                      COALESCE(i.quantity_on_order,0) as qty_on_order,
                      p.reorder_level, p.cost_price, p.unit_price,
                      p.cost_price * COALESCE(i.quantity_on_hand,0) as cost_value,
                      p.unit_price * COALESCE(i.quantity_on_hand,0) as retail_value,
                      CASE WHEN COALESCE(i.quantity_on_hand,0) <= p.reorder_level
                           THEN 'Low Stock' ELSE 'OK' END as stock_status
               FROM products p
               LEFT JOIN inventory i ON p.id=i.product_id
               LEFT JOIN categories c ON p.category_id=c.id
               WHERE p.is_active=1
               ORDER BY stock_status, p.name"""
        )

    @staticmethod
    def get_customer_report() -> List[dict]:
        return execute_query(
            """SELECT c.customer_code, c.name, c.city, c.country,
                      COUNT(so.id) as total_orders,
                      COALESCE(SUM(so.total_amount),0) as total_purchases,
                      c.credit_limit, c.outstanding_balance,
                      c.credit_limit - c.outstanding_balance as available_credit
               FROM customers c
               LEFT JOIN sales_orders so ON c.id=so.customer_id AND so.status IN ('shipped','delivered')
               WHERE c.is_active=1
               GROUP BY c.id ORDER BY total_purchases DESC"""
        )

    @staticmethod
    def get_supplier_report() -> List[dict]:
        return execute_query(
            """SELECT s.supplier_code, s.name, s.city, s.country,
                      COUNT(po.id) as total_orders,
                      COALESCE(SUM(po.total_amount),0) as total_purchases,
                      s.payment_terms
               FROM suppliers s
               LEFT JOIN purchase_orders po ON s.id=po.supplier_id AND po.status='received'
               WHERE s.is_active=1
               GROUP BY s.id ORDER BY total_purchases DESC"""
        )

    @staticmethod
    def get_profit_loss_report(start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
        # Revenue from sales
        rev_q = """SELECT COALESCE(SUM(soi.total_price),0) as revenue,
                          COALESCE(SUM(soi.quantity_ordered * p.cost_price),0) as cogs
                   FROM sales_order_items soi
                   JOIN sales_orders so ON soi.so_id=so.id
                   JOIN products p ON soi.product_id=p.id
                   WHERE so.status IN ('shipped','delivered')"""
        rev_params = []
        if start_date:
            rev_q += " AND so.order_date >= ?"
            rev_params.append(start_date)
        if end_date:
            rev_q += " AND so.order_date <= ?"
            rev_params.append(end_date)

        rows = execute_query(rev_q, tuple(rev_params))
        if rows:
            revenue = rows[0]['revenue'] or 0
            cogs = rows[0]['cogs'] or 0
            gross_profit = revenue - cogs
            gross_margin = (gross_profit / revenue * 100) if revenue > 0 else 0
            return {
                'revenue': revenue,
                'cogs': cogs,
                'gross_profit': gross_profit,
                'gross_margin_pct': gross_margin
            }
        return {'revenue': 0, 'cogs': 0, 'gross_profit': 0, 'gross_margin_pct': 0}

    @staticmethod
    def get_transaction_history(entity_type: str, entity_id: int) -> List[dict]:
        """Get complete transaction history for a customer or supplier."""
        if entity_type == 'customer':
            return execute_query(
                """SELECT 'Sales Order' as type, so_number as reference,
                          order_date as date, total_amount as amount, status
                   FROM sales_orders WHERE customer_id=?
                   UNION ALL
                   SELECT 'Invoice' as type, invoice_number as reference,
                          invoice_date as date, total_amount as amount, status
                   FROM invoices WHERE customer_id=?
                   UNION ALL
                   SELECT 'Payment' as type, COALESCE(reference_number,'N/A') as reference,
                          payment_date as date, amount, 'completed' as status
                   FROM payments WHERE invoice_id IN (SELECT id FROM invoices WHERE customer_id=?)
                   ORDER BY date DESC""",
                (entity_id, entity_id, entity_id)
            )
        elif entity_type == 'supplier':
            return execute_query(
                """SELECT 'Purchase Order' as type, po_number as reference,
                          order_date as date, total_amount as amount, status
                   FROM purchase_orders WHERE supplier_id=?
                   UNION ALL
                   SELECT 'Invoice' as type, invoice_number as reference,
                          invoice_date as date, total_amount as amount, status
                   FROM invoices WHERE supplier_id=?
                   ORDER BY date DESC""",
                (entity_id, entity_id)
            )
        return []
