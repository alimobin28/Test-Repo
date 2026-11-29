"""Product and Category service."""
from typing import Optional, List
from ..models.product import Product, Category
from ..database.connection import execute_query, execute_write


class CategoryService:
    @staticmethod
    def create(name: str, description: str = "", parent_id: Optional[int] = None) -> int:
        cat = Category(name=name, description=description, parent_id=parent_id)
        if not cat.validate():
            raise ValueError("Category name is required")
        return execute_write(
            "INSERT INTO categories (name, description, parent_id) VALUES (?,?,?)",
            (name, description, parent_id)
        )

    @staticmethod
    def get_all(active_only: bool = True) -> List[Category]:
        q = "SELECT * FROM categories"
        if active_only:
            q += " WHERE is_active=1"
        q += " ORDER BY name"
        return [Category.from_dict(r) for r in execute_query(q)]

    @staticmethod
    def get_by_id(cat_id: int) -> Optional[Category]:
        rows = execute_query("SELECT * FROM categories WHERE id=?", (cat_id,))
        return Category.from_dict(rows[0]) if rows else None

    @staticmethod
    def update(cat_id: int, name: str, description: str, parent_id: Optional[int]):
        execute_write(
            "UPDATE categories SET name=?, description=?, parent_id=? WHERE id=?",
            (name, description, parent_id, cat_id)
        )

    @staticmethod
    def deactivate(cat_id: int):
        execute_write("UPDATE categories SET is_active=0 WHERE id=?", (cat_id,))

    @staticmethod
    def get_product_count(cat_id: int) -> int:
        rows = execute_query(
            "SELECT COUNT(*) as cnt FROM products WHERE category_id=? AND is_active=1", (cat_id,)
        )
        return rows[0]['cnt'] if rows else 0


class ProductService:
    @staticmethod
    def create(sku: str, name: str, description: str, category_id: Optional[int],
               supplier_id: Optional[int], unit_price: float, cost_price: float,
               reorder_level: int, reorder_quantity: int, unit_of_measure: str) -> int:
        p = Product(sku=sku, name=name, unit_price=unit_price, cost_price=cost_price)
        if not p.validate():
            raise ValueError("Invalid product data: SKU, name and price required")
        # Check SKU uniqueness
        existing = execute_query("SELECT id FROM products WHERE sku=?", (sku,))
        if existing:
            raise ValueError(f"SKU '{sku}' already exists")
        prod_id = execute_write(
            """INSERT INTO products (sku, name, description, category_id, supplier_id,
               unit_price, cost_price, reorder_level, reorder_quantity, unit_of_measure)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (sku, name, description, category_id, supplier_id,
             unit_price, cost_price, reorder_level, reorder_quantity, unit_of_measure)
        )
        # Initialize inventory record
        execute_write(
            "INSERT INTO inventory (product_id, quantity_on_hand) VALUES (?,?)",
            (prod_id, 0)
        )
        return prod_id

    @staticmethod
    def get_all(active_only: bool = True, search: str = "") -> List[Product]:
        q = """SELECT p.*, c.name as category_name, s.name as supplier_name,
                      COALESCE(i.quantity_on_hand, 0) as quantity_on_hand
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               LEFT JOIN inventory i ON p.id = i.product_id
               WHERE 1=1"""
        params = []
        if active_only:
            q += " AND p.is_active=1"
        if search:
            q += " AND (p.name LIKE ? OR p.sku LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])
        q += " ORDER BY p.name"
        return [Product.from_dict(r) for r in execute_query(q, tuple(params))]

    @staticmethod
    def get_by_id(product_id: int) -> Optional[Product]:
        rows = execute_query(
            """SELECT p.*, c.name as category_name, s.name as supplier_name,
                      COALESCE(i.quantity_on_hand, 0) as quantity_on_hand
               FROM products p
               LEFT JOIN categories c ON p.category_id = c.id
               LEFT JOIN suppliers s ON p.supplier_id = s.id
               LEFT JOIN inventory i ON p.id = i.product_id
               WHERE p.id=?""",
            (product_id,)
        )
        return Product.from_dict(rows[0]) if rows else None

    @staticmethod
    def get_by_sku(sku: str) -> Optional[Product]:
        rows = execute_query(
            """SELECT p.*, COALESCE(i.quantity_on_hand, 0) as quantity_on_hand
               FROM products p LEFT JOIN inventory i ON p.id=i.product_id
               WHERE p.sku=?""", (sku,)
        )
        return Product.from_dict(rows[0]) if rows else None

    @staticmethod
    def update(product_id: int, name: str, description: str, category_id: Optional[int],
               supplier_id: Optional[int], unit_price: float, cost_price: float,
               reorder_level: int, reorder_quantity: int, unit_of_measure: str):
        execute_write(
            """UPDATE products SET name=?, description=?, category_id=?, supplier_id=?,
               unit_price=?, cost_price=?, reorder_level=?, reorder_quantity=?, unit_of_measure=?
               WHERE id=?""",
            (name, description, category_id, supplier_id, unit_price, cost_price,
             reorder_level, reorder_quantity, unit_of_measure, product_id)
        )

    @staticmethod
    def deactivate(product_id: int):
        execute_write("UPDATE products SET is_active=0 WHERE id=?", (product_id,))

    @staticmethod
    def get_low_stock_products() -> List[Product]:
        rows = execute_query(
            """SELECT p.*, c.name as category_name, s.name as supplier_name,
                      COALESCE(i.quantity_on_hand, 0) as quantity_on_hand
               FROM products p
               LEFT JOIN categories c ON p.category_id=c.id
               LEFT JOIN suppliers s ON p.supplier_id=s.id
               LEFT JOIN inventory i ON p.id=i.product_id
               WHERE p.is_active=1 AND COALESCE(i.quantity_on_hand,0) <= p.reorder_level
               ORDER BY quantity_on_hand ASC"""
        )
        return [Product.from_dict(r) for r in rows]
