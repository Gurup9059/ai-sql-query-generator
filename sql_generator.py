import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


# --------------------------------
# Load Environment Variables
# --------------------------------

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


if not GOOGLE_API_KEY:
    raise ValueError(
        "GOOGLE_API_KEY is not set in the .env file"
    )


# --------------------------------
# Gemini Model
# --------------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash",
    google_api_key=GOOGLE_API_KEY,
    temperature=0
)


# --------------------------------
# Database Schema
# --------------------------------

DATABASE_SCHEMA = """
Database: company.db

TABLE: customers

Columns:
- customer_id INTEGER PRIMARY KEY
- customer_name TEXT
- city TEXT


TABLE: products

Columns:
- product_id INTEGER PRIMARY KEY
- product_name TEXT
- category TEXT
- price REAL


TABLE: orders

Columns:
- order_id INTEGER PRIMARY KEY
- customer_id INTEGER
- product_id INTEGER
- quantity INTEGER
- order_date TEXT


RELATIONSHIPS:

orders.customer_id = customers.customer_id

orders.product_id = products.product_id


SALES CALCULATION:

Total sales = products.price * orders.quantity
"""


# --------------------------------
# Generate SQL
# --------------------------------

def generate_sql(question):

    prompt = f"""
You are an expert SQLite SQL developer.

Your job is to convert a user's natural language
question into a valid SQLite SQL query.

Use ONLY the database schema provided below.

==============================
DATABASE SCHEMA
==============================

{DATABASE_SCHEMA}


==============================
USER QUESTION
==============================

{question}


==============================
SQL GENERATION RULES
==============================

1. Generate ONLY a SELECT query.

2. Never generate:
   INSERT
   UPDATE
   DELETE
   DROP
   ALTER
   CREATE
   TRUNCATE
   REPLACE

3. Use ONLY the tables and columns
   present in the database schema.

4. Never invent table names.

5. Never invent column names.

6. If information from multiple tables
   is required, use the correct JOIN.

7. Use these relationships:

   orders.customer_id = customers.customer_id

   orders.product_id = products.product_id

8. For sales calculations use:

   products.price * orders.quantity

9. For total sales use:

   SUM(products.price * orders.quantity)

10. When calculating sales by customer,
    group by customer.

11. When calculating sales by product,
    group by product.

12. Use ORDER BY when the user asks
    for highest, lowest, top, or bottom.

13. Use LIMIT when the user asks
    for a specific number of results.

14. Use SQLite-compatible SQL.

15. Do not include explanations.

16. Do not use markdown code blocks.

17. Return ONLY the SQL query.

18. If the user's question cannot be answered
    using the available database schema,
    return:

    SELECT 'Unable to answer using the available database information.' AS message;


==============================
GENERATED SQL
==============================
"""

    response = llm.invoke(prompt)

    content = response.content


    # --------------------------------
    # Handle Gemini Response
    # --------------------------------

    if isinstance(content, list):

        text = ""

        for item in content:

            if isinstance(item, dict):

                if "text" in item:
                    text += item["text"]

            elif isinstance(item, str):

                text += item

        return text.strip()


    return content.strip()