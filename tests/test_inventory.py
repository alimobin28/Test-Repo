"""Tests for inventory service."""
import pytest
from app.services.inventory_service import InventoryService


class TestInventoryService:
    def test_get_inventory(self, seeded_db):
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv is not None
        assert inv.quantity_on_hand == 50

    def test_adjust_stock_in(self, seeded_db):
        InventoryService.adjust_stock(
            seeded_db['prod1_id'], 20,
            InventoryService.MOVEMENT_IN, notes="Test addition"
        )
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_on_hand == 70

    def test_adjust_stock_out(self, seeded_db):
        InventoryService.adjust_stock(
            seeded_db['prod1_id'], -10,
            InventoryService.MOVEMENT_OUT, notes="Test removal"
        )
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_on_hand == 40

    def test_adjust_stock_insufficient_raises(self, seeded_db):
        with pytest.raises(ValueError, match="Insufficient stock"):
            InventoryService.adjust_stock(
                seeded_db['prod1_id'], -1000,
                InventoryService.MOVEMENT_OUT, notes="Over removal"
            )

    def test_reserve_stock(self, seeded_db):
        InventoryService.reserve_stock(seeded_db['prod1_id'], 15)
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_reserved == 15
        assert inv.quantity_available == 35  # 50 - 15

    def test_reserve_more_than_available_raises(self, seeded_db):
        with pytest.raises(ValueError, match="Insufficient available"):
            InventoryService.reserve_stock(seeded_db['prod1_id'], 200)

    def test_unreserve_stock(self, seeded_db):
        InventoryService.reserve_stock(seeded_db['prod1_id'], 20)
        InventoryService.unreserve_stock(seeded_db['prod1_id'], 10)
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_reserved == 10

    def test_get_all_inventory(self, seeded_db):
        all_inv = InventoryService.get_all_inventory()
        assert len(all_inv) >= 3

    def test_get_stock_movements(self, seeded_db):
        movements = InventoryService.get_stock_movements()
        # Initial stock adjustments for 3 products
        assert len(movements) >= 3

    def test_stock_movement_recorded(self, seeded_db):
        InventoryService.adjust_stock(
            seeded_db['prod2_id'], 5,
            InventoryService.MOVEMENT_ADJUSTMENT,
            notes="Physical count"
        )
        movements = InventoryService.get_stock_movements(
            product_id=seeded_db['prod2_id']
        )
        assert any(m.notes == "Physical count" for m in movements)

    def test_get_stock_value_summary(self, seeded_db):
        summary = InventoryService.get_stock_value_summary()
        assert summary['total_products'] >= 3
        assert summary['total_units'] > 0
        assert summary['total_retail_value'] > 0

    def test_update_on_order(self, seeded_db):
        InventoryService.update_on_order(seeded_db['prod1_id'], 10)
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_on_order == 10

        InventoryService.update_on_order(seeded_db['prod1_id'], -5)
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        assert inv.quantity_on_order == 5
