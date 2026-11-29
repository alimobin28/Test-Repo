"""Tests for invoice and payment services."""
import pytest
from datetime import date, timedelta
from app.services.invoice_service import InvoiceService
from app.services.sales_service import SalesService
from app.services.purchase_service import PurchaseService


class TestInvoiceService:
    def _create_shipped_so(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod2_id'], 'quantity': 5,
                    'unit_price': 29.99, 'discount': 0}]
        )
        SalesService.confirm_order(so_id)
        SalesService.ship_order(so_id)
        return so_id

    def _create_received_po(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod2_id'], 'quantity': 20, 'unit_cost': 12.0}]
        )
        PurchaseService.confirm_order(po_id)
        po = PurchaseService.get_by_id(po_id)
        PurchaseService.receive_order(po_id, [
            {'po_item_id': po.items[0].id, 'quantity_received': 20}
        ])
        return po_id

    def test_sales_invoice_created_on_shipment(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        assert len(invoices) >= 1

    def test_purchase_invoice_created_on_receipt(self, seeded_db):
        self._create_received_po(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='purchase')
        assert len(invoices) >= 1

    def test_invoice_has_correct_amount(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        inv = invoices[0]
        assert inv.total_amount > 0
        assert inv.status == 'unpaid'
        assert inv.amount_paid == 0

    def test_record_full_payment(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        inv = invoices[0]

        InvoiceService.record_payment(
            invoice_id=inv.id,
            amount=inv.total_amount,
            payment_date=date.today().isoformat(),
            payment_method='bank_transfer',
            reference_number='REF-001',
            notes='Full payment'
        )

        updated = InvoiceService.get_by_id(inv.id)
        assert updated.status == 'paid'
        assert updated.amount_paid == inv.total_amount
        assert updated.balance_due == pytest.approx(0.0, abs=0.01)

    def test_record_partial_payment(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        inv = invoices[0]
        partial = inv.total_amount / 2

        InvoiceService.record_payment(
            invoice_id=inv.id,
            amount=partial,
            payment_date=date.today().isoformat(),
            payment_method='cash',
            reference_number='',
            notes=''
        )

        updated = InvoiceService.get_by_id(inv.id)
        assert updated.status == 'partial'
        assert updated.amount_paid == pytest.approx(partial, abs=0.01)

    def test_overpayment_raises(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        inv = invoices[0]

        with pytest.raises(ValueError, match="exceeds balance"):
            InvoiceService.record_payment(
                invoice_id=inv.id,
                amount=inv.total_amount * 2,
                payment_date=date.today().isoformat(),
                payment_method='cash',
                reference_number='', notes=''
            )

    def test_get_payment_history(self, seeded_db):
        self._create_shipped_so(seeded_db)
        invoices = InvoiceService.get_all(invoice_type='sales')
        inv = invoices[0]

        InvoiceService.record_payment(
            invoice_id=inv.id, amount=10.0,
            payment_date=date.today().isoformat(),
            payment_method='cash', reference_number='', notes='Part 1'
        )
        InvoiceService.record_payment(
            invoice_id=inv.id, amount=10.0,
            payment_date=date.today().isoformat(),
            payment_method='cash', reference_number='', notes='Part 2'
        )

        payments = InvoiceService.get_payments(inv.id)
        assert len(payments) == 2

    def test_get_financial_summary(self, seeded_db):
        self._create_shipped_so(seeded_db)
        summary = InvoiceService.get_financial_summary()
        assert summary['total_receivable'] > 0
        assert summary['outstanding_receivable'] > 0
