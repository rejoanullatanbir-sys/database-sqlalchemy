#Homework: Databases from Python (SQLAlchemy)
import os
import sys
from datetime import datetime
from decimal import Decimal
from dotenv import load_dotenv
from sqlalchemy import Numeric, create_engine, func, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

# Setup: create the engine from DATABASE_URL in the .env file
load_dotenv()

database_url = os.getenv("DATABASE_URL")
if not database_url:
    sys.exit("ERROR: DATABASE_URL is missing. Add it to your .env file.")

engine = create_engine(database_url)

# Task 1 (Core): the cheapest products in a category
def get_cheapest_products(category, limit):
    """Return the name and price of the cheapest products in a category,
    cheapest first. Uses named parameters, so user input is never glued
    into the SQL text."""
    query = text(
        "SELECT name, price "
        "FROM products "
        "WHERE category = :category "
        "ORDER BY price ASC "
        "LIMIT :limit"
    )
    with engine.connect() as conn:
        result = conn.execute(query, {"category": category, "limit": limit})
        return result.fetchall()


# Task 3 (ORM): a Product class that matches the products table
class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    category: Mapped[str]
    description: Mapped[str | None]
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    stock: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Task 4 (ORM): products with less than 10 items in stock
def print_low_stock_products():
    """Print products with stock below 10, lowest stock first."""
    with Session(engine) as session:
        query = select(Product).where(Product.stock < 10).order_by(Product.stock)
        products = session.scalars(query).all()

        print(f"Products with less than 10 in stock: {len(products)}")
        for product in products:
            print(f"  {product.stock:>2} in stock - {product.name}")

# Task 5 (ORM): add a product, then restock it
def add_product(name, category, price, stock):
    """Save a new product and return its id."""
    with Session(engine) as session:
        product = Product(
            name=name,
            category=category,
            price=Decimal(str(price)),
            stock=stock,
        )
        session.add(product)
        session.commit()  # the INSERT happens here
        return product.id  # filled in by the database after the commit


def restock(product_id, amount):
    """Increase a product's stock and print the stock before and after."""
    with Session(engine) as session:
        product = session.get(Product, product_id)  # find it by primary key
        if product is None:
            print(f"No product with id {product_id}.")
            return

        print(f"Stock before: {product.stock}")
        product.stock = product.stock + amount
        session.commit()  # the UPDATE happens here
        print(f"Stock after:  {product.stock}")

# Run all tasks
if __name__ == "__main__":
    print("=== Task 1: cheapest Office products ===")
    for row in get_cheapest_products("Office", 5):
        print(f"  {row.name} - {row.price}")

    print("\n=== Task 2: SQL injection attempt ===")
    # The input "Office' OR '1'='1" returns an empty list because it is sent
    # as a named parameter (:category). The database treats the whole string
    # as one plain value, never as SQL code, so it looks for a category that
    # is literally called "Office' OR '1'='1". No category has that name, so
    # nothing matches. If we had built the query with an f-string instead,
    # the OR '1'='1' part would become real SQL, the condition would always be
    # true, and every product would be returned (SQL injection).
    attack = "Office' OR '1'='1"
    print(f"  Result: {get_cheapest_products(attack, 5)}")

    print("\n=== Task 4: low stock products ===")
    print_low_stock_products()

    print("\n=== Task 5: add and restock a product ===")
    new_id = add_product("Homework Lamp", "Office", 29.99, 15)
    print(f"New product id: {new_id}")
    restock(new_id, 10)
