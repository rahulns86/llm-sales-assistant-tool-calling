"""Sales Operations Assistant: an LLM agent that answers questions by calling tools.

The model never sees the whole database. It decides which Python function (tool)
to call, we run it on the Excel data, send back the result, and the model writes
the final answer from those results only.

Usage:
    python sales_assistant.py "Show all orders of customer C101 with payment status"
    python sales_assistant.py            # interactive mode
"""

import argparse
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # reads OPENAI_API_KEY and optional OPENAI_MODEL from .env

DATA_FILE = Path(__file__).parent / "data" / "sales_database.xlsx"
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")

SYSTEM_PROMPT = """You are a Sales Operations Assistant.
Always use the available tools to answer questions about customers, orders, products, order value and payment status.
Do not invent business data. Treat tool results as the source of truth.
If any record is missing, clearly say the data is not available.
Present results as a Markdown table when there is more than one record."""

# ------------------------------------------------------------------ data
orders = pd.read_excel(DATA_FILE, sheet_name="Orders")
customers = pd.read_excel(DATA_FILE, sheet_name="Customers")
products = pd.read_excel(DATA_FILE, sheet_name="Products")
payments = pd.read_excel(DATA_FILE, sheet_name="Payments")


def _lookup(df: pd.DataFrame, column: str, value: str, not_found: str):
    result = df[df[column] == value]
    if result.empty:
        return {"error": not_found}
    return result.to_dict(orient="records")


# ------------------------------------------------------------------ tools
def get_customer_details(customer_id: str):
    return _lookup(customers, "customer_id", customer_id, "Customer not found")


def get_customer_orders(customer_id: str):
    return _lookup(orders, "customer_id", customer_id, "No orders found for this customer ID")


def get_order_details(order_id: str):
    return _lookup(orders, "order_id", order_id, "Order ID not found")


def get_product_details(product_id: str):
    return _lookup(products, "product_id", product_id, "Product ID not found")


def get_payment_status(order_id: str):
    return _lookup(payments, "order_id", order_id, "No payment found for this order ID")


def calculate_order_value(quantity: float, unit_price: float):
    return {"quantity": quantity, "unit_price": unit_price, "total": quantity * unit_price}


FUNCTIONS = {
    "get_customer_details": get_customer_details,
    "get_customer_orders": get_customer_orders,
    "get_order_details": get_order_details,
    "get_product_details": get_product_details,
    "get_payment_status": get_payment_status,
    "calculate_order_value": calculate_order_value,
}


# ------------------------------------------------------------------ tool schemas
def create_tool(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    create_tool("get_customer_details", "Get the details of a customer by Customer ID",
                {"customer_id": {"type": "string"}}, ["customer_id"]),
    create_tool("get_customer_orders", "Get all orders that belong to a customer",
                {"customer_id": {"type": "string"}}, ["customer_id"]),
    create_tool("get_order_details", "Get order information including quantity using the Order ID",
                {"order_id": {"type": "string"}}, ["order_id"]),
    create_tool("calculate_order_value", "Calculate the order value from quantity and unit price",
                {"quantity": {"type": "number"}, "unit_price": {"type": "number"}}, ["quantity", "unit_price"]),
    create_tool("get_payment_status", "Get the payment status and amount for an Order ID",
                {"order_id": {"type": "string"}}, ["order_id"]),
    create_tool("get_product_details", "Get product information and unit price using the Product ID",
                {"product_id": {"type": "string"}}, ["product_id"]),
]  # fmt: skip


# ------------------------------------------------------------------ agent loop
def execute_tool(tool_call) -> dict:
    name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)
    print(f"  🔧 {name}({arguments})")
    function = FUNCTIONS.get(name)
    if function is None:
        result = {"error": f"Unknown tool {name}"}
    else:
        try:
            result = function(**arguments)
        except Exception as exc:  # report tool errors to the model instead of crashing
            result = {"error": f"Tool execution failed: {exc}"}
    return {"role": "tool", "tool_call_id": tool_call.id, "content": json.dumps(result, default=str)}


def run_sales_assistant(query: str, client: OpenAI | None = None, model: str = DEFAULT_MODEL, max_rounds: int = 8) -> str:
    client = client or OpenAI()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": query}]
    for round_number in range(1, max_rounds + 1):
        print(f"API call {round_number}")
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        messages.append(message)
        if not message.tool_calls:  # no more tools needed: this is the final answer
            return message.content
        for tool_call in message.tool_calls:
            messages.append(execute_tool(tool_call))
    return "Stopped: the maximum number of tool rounds was reached."


def main() -> None:
    parser = argparse.ArgumentParser(description="Sales Operations Assistant (LLM tool calling)")
    parser.add_argument("query", nargs="?", help="question to ask; omit for interactive mode")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()

    if args.query:
        print("\n" + run_sales_assistant(args.query, model=args.model))
        return
    print("Sales Operations Assistant. Type a question, or 'exit' to quit.")
    while (query := input("\nYou: ").strip()).lower() not in {"exit", "quit", ""}:
        print("\nAssistant:\n" + run_sales_assistant(query, model=args.model))


if __name__ == "__main__":
    main()
