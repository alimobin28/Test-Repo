"""Tests for product and category services."""
import pytest
from app.services.product_service import ProductService, CategoryService


class TestCategoryService:
    def test_create_category(self, test_db):
        cat_id = CategoryService.create("Electronics", "Electronic items")
        assert cat_id > 0

    def test_get_all_categories(self, test_db):
        CategoryService.create("Cat A", "A")
        CategoryService.create("Cat B", "B")
        cats = CategoryService.get_all()
        assert len(cats) >= 2

    def test_get_category_by_id(self, test_db):
        cat_id = CategoryService.create("Test Cat", "Description")
        cat = CategoryService.get_by_id(cat_id)
        assert cat is not None
        assert cat.name == "Test Cat"

    def test_duplicate_category_raises(self, test_db):
        CategoryService.create("Unique Cat", "")
        with pytest.raises(Exception):
            CategoryService.create("Unique Cat", "")

    def test_empty_name_raises(self, test_db):
        with pytest.raises(ValueError):
            CategoryService.create("", "")

    def test_deactivate_category(self, test_db):
        cat_id = CategoryService.create("ToDeactivate", "")
        CategoryService.deactivate(cat_id)
        cats = CategoryService.get_all(active_only=True)
        active_names = [c.name for c in cats]
        assert "ToDeactivate" not in active_names


class TestProductService:
    def test_create_product(self, seeded_db):
        pid = ProductService.create(
            sku="NEW-001", name="New Product", description="Desc",
            category_id=seeded_db['cat_id'], supplier_id=seeded_db['sup_id'],
            unit_price=99.99, cost_price=50.00,
            reorder_level=5, reorder_quantity=20, unit_of_measure="pcs"
        )
        assert pid > 0

    def test_get_product_by_id(self, seeded_db):
        prod = ProductService.get_by_id(seeded_db['prod1_id'])
        assert prod is not None
        assert prod.sku == "TEST-001"
        assert prod.name == "Test Laptop"

    def test_get_product_by_sku(self, seeded_db):
        prod = ProductService.get_by_sku("TEST-002")
        assert prod is not None
        assert prod.name == "Test Mouse"

    def test_get_all_products(self, seeded_db):
        products = ProductService.get_all()
        assert len(products) >= 3

    def test_search_products(self, seeded_db):
        results = ProductService.get_all(search="Laptop")
        assert len(results) >= 1
        assert any(p.name == "Test Laptop" for p in results)

    def test_duplicate_sku_raises(self, seeded_db):
        with pytest.raises(ValueError, match="already exists"):
            ProductService.create(
                sku="TEST-001", name="Duplicate", description="",
                category_id=None, supplier_id=None,
                unit_price=10.0, cost_price=5.0,
                reorder_level=5, reorder_quantity=20, unit_of_measure="pcs"
            )

    def test_product_profit_margin(self, seeded_db):
        prod = ProductService.get_by_id(seeded_db['prod1_id'])
        # (999.99 - 600) / 999.99 * 100 ≈ 40%
        assert prod.profit_margin > 0
        assert prod.profit_margin < 100

    def test_product_needs_reorder(self, seeded_db):
        from app.services.inventory_service import InventoryService
        prod = ProductService.get_by_id(seeded_db['prod1_id'])
        # Stock is 50, reorder_level is 5, so should NOT need reorder
        assert prod.needs_reorder is False

    def test_update_product(self, seeded_db):
        ProductService.update(
            seeded_db['prod1_id'],
            "Updated Laptop", "Updated desc",
            seeded_db['cat_id'], seeded_db['sup_id'],
            1099.99, 650.00, 10, 25, "pcs"
        )
        prod = ProductService.get_by_id(seeded_db['prod1_id'])
        assert prod.name == "Updated Laptop"
        assert prod.unit_price == 1099.99

    def test_deactivate_product(self, seeded_db):
        ProductService.deactivate(seeded_db['prod2_id'])
        prod = ProductService.get_by_id(seeded_db['prod2_id'])
        assert prod.is_active == 0

    def test_get_low_stock_products(self, seeded_db):
        from app.services.inventory_service import InventoryService
        # Remove all stock from prod1 to trigger low stock
        inv = InventoryService.get_inventory(seeded_db['prod1_id'])
        InventoryService.adjust_stock(
            seeded_db['prod1_id'], -inv.quantity_on_hand,
            InventoryService.MOVEMENT_OUT, notes="Test depletion"
        )
        low = ProductService.get_low_stock_products()
        low_ids = [p.id for p in low]
        assert seeded_db['prod1_id'] in low_ids
