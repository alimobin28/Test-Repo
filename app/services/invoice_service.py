"""Invoice and Payment management service."""
from typing import Optional, List
from datetime import datetime, date, timedelta
from ..models.order import Invoice, Payment
from ..database.connection import execute_query, execute_write, get_connection


class InvoiceService:
    @staticmethod
    def _generate_invoice_number(inv_type: str) -> str:
        prefix = "INV" if inv_type == "sales" else "PINV"
        rows = execute_query("SELECT COUNT(*) as cnt FROM invoices WHERE invoice_type=?", (inv_type,))
        num = (rows[0]['cnt'] if rows else 0) + 1
        return f"{prefix}-{datetime.now().strftime('%Y%m')}-{num:04d}"

    @staticmethod
    def create_sales_invoice(so_id: int) -> int:
        """Create invoice from a sales order."""
        rows = execute_query(
            """SELECT so.*, c.name as customer_name FROM sales_orders so
               JOIN customers c ON so.customer_id=c.id WHERE so.id=?""",
            (so_id,)
        )
        if not rows:
            raise ValueError("Sales order not found")
        so = rows[0]

        inv_number = InvoiceService._generate_invoice_number("sales")
        due_date = (date.today() + timedelta(days=30)).isoformat()

        return execute_write(
            """INSERT INTO invoices (invoice_number, invoice_type, reference_id, customer_id,
               invoice_date, due_date, subtotal, tax_amount, total_amount, status, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (inv_number, 'sales', so_id, so['customer_id'],
             date.today().isoformat(), due_date,
             so['subtotal'], so['tax_amount'], so['total_amount'],
             'unpaid', f"Invoice for Sales Order {so['so_number']}")
        )

    @staticmethod
    def create_purchase_invoice(po_id: int) -> int:
        """Create payable invoice from a purchase order."""
        rows = execute_query(
            """SELECT po.*, s.name as supplier_name, s.payment_terms FROM purchase_orders po
               JOIN suppliers s ON po.supplier_id=s.id WHERE po.id=?""",
            (po_id,)
        )
        if not rows:
            raise ValueError("Purchase order not found")
        po = rows[0]

        inv_number = InvoiceService._generate_invoice_number("purchase")
        payment_terms = po.get('payment_terms', 30)
        due_date = (date.today() + timedelta(days=payment_terms)).isoformat()

        return execute_write(
            """INSERT INTO invoices (invoice_number, invoice_type, reference_id, supplier_id,
               invoice_date, due_date, subtotal, tax_amount, total_amount, status, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (inv_number, 'purchase', po_id, po['supplier_id'],
             date.today().isoformat(), due_date,
             po['subtotal'], po['tax_amount'], po['total_amount'],
             'unpaid', f"Payable for Purchase Order {po['po_number']}")
        )

    @staticmethod
    def get_all(invoice_type: Optional[str] = None, status: Optional[str] = None) -> List[Invoice]:
        q = """SELECT inv.*,
                      COALESCE(c.name, s.name) as party_name
               FROM invoices inv
               LEFT JOIN customers c ON inv.customer_id = c.id
               LEFT JOIN suppliers s ON inv.supplier_id = s.id
               WHERE 1=1"""
        params = []
        if invoice_type:
            q += " AND inv.invoice_type=?"
            params.append(invoice_type)
        if status:
            q += " AND inv.status=?"
            params.append(status)
        q += " ORDER BY inv.created_at DESC"
        return [Invoice.from_dict(r) for r in execute_query(q, tuple(params))]

    @staticmethod
    def get_by_id(inv_id: int) -> Optional[Invoice]:
        rows = execute_query(
            """SELECT inv.*, COALESCE(c.name, s.name) as party_name
               FROM invoices inv
               LEFT JOIN customers c ON inv.customer_id = c.id
               LEFT JOIN suppliers s ON inv.supplier_id = s.id
               WHERE inv.id=?""",
            (inv_id,)
        )
        return Invoice.from_dict(rows[0]) if rows else None

    @staticmethod
    def record_payment(invoice_id: int, amount: float, payment_date: str,
                       payment_method: str, reference_number: str,
                       notes: str, created_by: Optional[int] = None) -> int:
        """Record payment against an invoice."""
        inv = InvoiceService.get_by_id(invoice_id)
        if not inv:
            raise ValueError("Invoice not found")
        if inv.status == 'paid':
            raise ValueError("Invoice is already fully paid")

        balance_due = inv.balance_due
        if amount > balance_due:
            raise ValueError(
                f"Payment amount ({amount:.2f}) exceeds balance due ({balance_due:.2f})"
            )

        payment_id = execute_write(
            """INSERT INTO payments (invoice_id, payment_date, amount, payment_method,
               reference_number, notes, created_by) VALUES (?,?,?,?,?,?,?)""",
            (invoice_id, payment_date, amount, payment_method,
             reference_number, notes, created_by)
        )

        # Update invoice
        new_paid = inv.amount_paid + amount
        new_status = 'paid' if new_paid >= inv.total_amount - 0.01 else 'partial'

        execute_write(
            "UPDATE invoices SET amount_paid=?, status=? WHERE id=?",
            (new_paid, new_status, invoice_id)
        )

        # Reduce customer outstanding balance for sales invoices
        if inv.invoice_type == 'sales' and inv.customer_id:
            from .stakeholder_service import CustomerService
            CustomerService.update_balance(inv.customer_id, -amount)

        return payment_id

    @staticmethod
    def get_payments(invoice_id: int) -> List[Payment]:
        rows = execute_query(
            """SELECT p.*, i.invoice_number FROM payments p
               JOIN invoices i ON p.invoice_id=i.id
               WHERE p.invoice_id=? ORDER BY p.payment_date DESC""",
            (invoice_id,)
        )
        return [Payment.from_dict(r) for r in rows]

    @staticmethod
    def get_overdue_invoices() -> List[Invoice]:
        rows = execute_query(
            """SELECT inv.*, COALESCE(c.name, s.name) as party_name
               FROM invoices inv
               LEFT JOIN customers c ON inv.customer_id = c.id
               LEFT JOIN suppliers s ON inv.supplier_id = s.id
               WHERE inv.status IN ('unpaid','partial')
               AND inv.due_date < date('now')
               ORDER BY inv.due_date ASC"""
        )
        return [Invoice.from_dict(r) for r in rows]

    @staticmethod
    def get_financial_summary() -> dict:
        rows = execute_query(
            """SELECT
                  SUM(CASE WHEN invoice_type='sales' THEN total_amount ELSE 0 END) as total_receivable,
                  SUM(CASE WHEN invoice_type='sales' THEN amount_paid ELSE 0 END) as total_received,
                  SUM(CASE WHEN invoice_type='purchase' THEN total_amount ELSE 0 END) as total_payable,
                  SUM(CASE WHEN invoice_type='purchase' THEN amount_paid ELSE 0 END) as total_paid,
                  SUM(CASE WHEN invoice_type='sales' AND status IN ('unpaid','partial') THEN total_amount-amount_paid ELSE 0 END) as outstanding_receivable,
                  SUM(CASE WHEN invoice_type='purchase' AND status IN ('unpaid','partial') THEN total_amount-amount_paid ELSE 0 END) as outstanding_payable
               FROM invoices"""
        )
        return rows[0] if rows else {}
