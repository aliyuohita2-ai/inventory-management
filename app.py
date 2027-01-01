from flask import Flask, request, redirect, render_template_string
import sqlite3
from pathlib import Path
app = Flask(__name__)

DB_PATH = Path(__file__).with_name("inventory.db")
with sqlite3.connect(DB_PATH) as connection:
    connection.execute("""
                       CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                       name TEXT NOT NULL, category TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 0 )""")
    
@app.route("/add-product", methods=["POST"])
def add_product():
    name = request.form.get("name", "").strip()
    category = request.form.get("category","").strip()
    quantity_text = request.form.get("quantity", "").strip()
    
    if not name or not category: 
        return "Enter a product name and category.", 400 
    try: 
        quantity = int(quantity_text)
        if quantity < 0:
            raise ValueError
    except ValueError: 
        return "Quantity must ba a whole number of zero or more,", 400 
    with sqlite3.connect(DB_PATH) as connection: 
        connection.execute(
                    "INSERT INTO products (name, category, quantity) VALUES (?, ?, ?)",
                    (name, category, quantity), )
    return redirect("/")

@app.route("/update-stock/<int:product_id>", methods=["POST"])
def update_stock(product_id: int):
    quantity_text = request.form.get("quantity", "").strip()
    try:
        quantity = int(quantity_text)
        if quantity < 0:
            raise ValueError
    except ValueError:
        return "Stock must be a whole number of zero or more.", 400

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "UPDATE products SET quantity = ? WHERE id = ?", (quantity, product_id)
        )
    return redirect("/")

@app.route("/edit-product/<int:product_id>", methods=["POST"])
def edit_product(product_id: int):
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()

    if not name or not category:
        return "Enter a product name and category.", 400

    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "UPDATE products SET name = ?, category = ? WHERE id = ?",
            (name, category, product_id),
        )
    return redirect("/")

@app.route("/")
def index():
    q = request.args.get("q", "").strip()

    with sqlite3.connect(DB_PATH) as connection:
        connection.row_factory = sqlite3.Row
        products = connection.execute(
            "SELECT id, name, category, quantity FROM products ORDER BY name"
        ).fetchall()
        
    total_products = len(products)
    total_units = sum(product["quantity"] for product in products)
    low_stock_count = sum(
        1 for product in products if product["quantity"] <= 5 
    )

    if q:
        q_lower = q.lower()
        products = [
            product for product in products
            if q_lower in product["name"].lower()
            or q_lower in product["category"].lower()
        ]
        

    page = """
    <!doctype html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Inventory Management</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
    </head>
    <body>
      <h1>Inventory Management System</h1>
      <h2>Reports dashboard</h2>
      <ul>
        <li>Total products: {{ total_products }}</li>
        <li>Total stock units: {{total_units }}</li>
        <li>Low stock (5 or fewer): {{ low_stock_count }}</li>
      </ul>
      <h2>Add a product</h2>
      <form action="/add-product" method="post">
        <label>Product name: <input name="name" required></label>  

        <label>Category: <input name="category" required></label>  

        <label>Starting quantity:
          <input type="number" name="quantity" min="0" step="1" required>
        </label>  

        <button type="submit">Add product</button>
      </form>

      <h2>Search products</h2>
      <form action="/" method="get">
        <input name="q" value="{{ q }}" placeholder="Name or category">
        <button type="submit">Search</button>
        <a href="/">Clear</a>
      </form>

        <h2>Products ({{ total_products }} total)</h2>
            <p>Total units: {{ total_units }} | Low-stock products: {{ low_stock_count }}</p>
      {% if products %}
      <table border="1" cellpadding="6">
        <tr><th>Name</th><th>Category</th><th>Quantity</th><th>Edit details</th><th>Update stock</th></tr>
        {% for product in products %}
        <tr>
          <td>{{ product["name"] }}</td>
          <td>{{ product["category"] }}</td>
          <td>{{ product["quantity"] }}</td>
        <td>
        <form action="/edit-product/{{ product['id'] }}" method="post">
        <input type="text" name="name" value="{{ product['name'] }}" required>
        <input type="text" name="category" value="{{ product['category'] }}" required>
        <button type="submit">Save details</button>
</form>
        </td>
        <td>
        <form action="/update-stock/{{ product['id'] }}" method="post">
  <input type="number" name="quantity" min="0" step="1" value="{{ product['quantity'] }}" required>
  <button type="submit">Save quantity</button>
</form>
        </td>
        </tr>
        {% endfor %}
      </table>
      {% else %}
      <p>No products found. Add one above or try another search.</p>
      {% endif %}
    </body>
    </html>
    """
    return render_template_string(
        page,
        products=products,
        q=q,
        total_products=total_products,
        total_units=total_units,
        low_stock_count=low_stock_count,
    )

    return "Inventory Management System is running!"

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)