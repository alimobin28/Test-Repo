"""Tests for purchase and sales order services."""
import pytest
from datetime import date, timedelta
from app.services.purchase_service import PurchaseService
from app.services.sales_service import SalesService
from app.services.inventory_service import InventoryService


class TestPurchaseService:
    def _make_po_items(self, seeded_db):
        return [
            {'product_id': seeded_db['prod1_id'], 'quantity': 5, 'unit_cost': 600.00},
            {'product_id': seeded_db['prod2_id'], 'quantity': 20, 'unit_cost': 12.00},
        ]

    def test_create_purchase_order(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=(date.today() + timedelta(days=14)).isoformat(),
            notes="Test PO",
            created_by=seeded_db['admin_id'],
            items=self._make_po_items(seeded_db)
        )
        assert po_id > 0

    def test_po_number_generated(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_po_items(seeded_db)
        )
        po = PurchaseService.get_by_id(po_id)
        assert po.po_number.startswith("PO-")

    def test_po_calculates_totals(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod1_id'], 'quantity': 10, 'unit_cost': 100.0}]
        )
        po = PurchaseService.get_by_id(po_id)
        assert po.subtotal == 1000.0
        assert po.tax_amount == pytest.approx(100.0, 0.01)  # 10% tax
        assert po.total_amount == pytest.approx(1100.0, 0.01)

    def test_confirm_po(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_po_items(seeded_db)
        )
        PurchaseService.confirm_order(po_id)
        po = PurchaseService.get_by_id(po_id)
        assert po.status == 'confirmed'

    def test_receive_po_updates_inventory(self, seeded_db):
        initial_inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        initial_qty = initial_inv.quantity_on_hand

        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod1_id'], 'quantity': 10, 'unit_cost': 600.00}]
        )
        PurchaseService.confirm_order(po_id)
        po = PurchaseService.get_by_id(po_id)

        PurchaseService.receive_order(po_id, [
            {'po_item_id': po.items[0].id, 'quantity_received': 10}
        ])

        updated_inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert updated_inv.quantity_on_hand == initial_qty + 10

    def test_cancel_draft_po(self, seeded_db):
        po_id = PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_po_items(seeded_db)
        )
        PurchaseService.cancel_order(po_id)
        po = PurchaseService.get_by_id(po_id)
        assert po.status == 'cancelled'

    def test_empty_po_raises(self, seeded_db):
        with pytest.raises(ValueError, match="at least one item"):
            PurchaseService.create_order(
                supplier_id=seeded_db['sup_id'],
                order_date=date.today().isoformat(),
                expected_date=date.today().isoformat(),
                notes="", created_by=None, items=[]
            )

    def test_get_all_purchase_orders(self, seeded_db):
        PurchaseService.create_order(
            supplier_id=seeded_db['sup_id'],
            order_date=date.today().isoformat(),
            expected_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_po_items(seeded_db)
        )
        orders = PurchaseService.get_all()
        assert len(orders) >= 1


class TestSalesService:
    def _make_so_items(self, seeded_db):
        return [
            {'product_id': seeded_db['prod1_id'], 'quantity': 2,
             'unit_price': 999.99, 'discount': 5},
        ]

    def test_create_sales_order(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=(date.today() + timedelta(days=7)).isoformat(),
            notes="Test SO",
            created_by=seeded_db['admin_id'],
            items=self._make_so_items(seeded_db)
        )
        assert so_id > 0

    def test_so_number_generated(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_so_items(seeded_db)
        )
        so = SalesService.get_by_id(so_id)
        assert so.so_number.startswith("SO-")

    def test_so_calculates_totals_with_discount(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{
                'product_id': seeded_db['prod2_id'],
                'quantity': 10, 'unit_price': 30.0, 'discount': 10
            }]
        )
        so = SalesService.get_by_id(so_id)
        # 10 * 30 * (1 - 0.10) = 270 subtotal
        assert so.subtotal == pytest.approx(270.0, 0.01)
        assert so.total_amount > so.subtotal  # includes tax

    def test_confirm_so_reserves_stock(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod1_id'], 'quantity': 5,
                    'unit_price': 999.99, 'discount': 0}]
        )
        SalesService.confirm_order(so_id)
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_reserved == 5

    def test_ship_so_deducts_inventory(self, seeded_db):
        initial_inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        initial_qty = initial_inv.quantity_on_hand

        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod1_id'], 'quantity': 3,
                    'unit_price': 999.99, 'discount': 0}]
        )
        SalesService.confirm_order(so_id)
        SalesService.ship_order(so_id)

        updated_inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert updated_inv.quantity_on_hand == initial_qty - 3
        assert updated_inv.quantity_reserved == 0

    def test_cancel_draft_so(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=self._make_so_items(seeded_db)
        )
        SalesService.cancel_order(so_id)
        so = SalesService.get_by_id(so_id)
        assert so.status == 'cancelled'

    def test_cancel_confirmed_unreserves_stock(self, seeded_db):
        so_id = SalesService.create_order(
            customer_id=seeded_db['cust_id'],
            order_date=date.today().isoformat(),
            required_date=date.today().isoformat(),
            notes="", created_by=None,
            items=[{'product_id': seeded_db['prod1_id'], 'quantity': 5,
                    'unit_price': 999.99, 'discount': 0}]
        )
        SalesService.confirm_order(so_id)
        SalesService.cancel_order(so_id)

        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_reserved == 0

    def test_oversell_raises(self, seeded_db):
        with pytest.raises(ValueError, match="Insufficient"):
            SalesService.create_order(
                customer_id=seeded_db['cust_id'],
                order_date=date.today().isoformat(),
                required_date=date.today().isoformat(),
                notes="", created_by=None,
                items=[{'product_id': seeded_db['prod1_id'], 'quantity': 9999,
                        'unit_price': 999.99, 'discount': 0}]
            )

    def test_empty_so_raises(self, seeded_db):
        with pytest.raises(ValueError, match="at least one item"):
            SalesService.create_order(
                customer_id=seeded_db['cust_id'],
                order_date=date.today().isoformat(),
                required_date=date.today().isoformat(),
                notes="", created_by=None, items=[]
            )
