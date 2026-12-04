# 🤖 Sales Operations Assistant: LLM Tool Calling with OpenAI

An AI assistant that answers business questions about **customers, orders, products and payments**
by **calling Python functions (tools)** over a sales database, instead of guessing.

Built with the OpenAI **function-calling** API, pandas and an Excel data source. Available as a
step-by-step **Jupyter notebook** and a runnable **Python script**.

```text
You: Share the order details of customer C101 with product, quantity, delivery and payment status.

API call 1
  🔧 get_customer_orders({'customer_id': 'C101'})
API call 2
  🔧 get_product_details({'product_id': 'P101'})
  🔧 get_payment_status({'order_id': 'O101'})
  🔧 get_product_details({'product_id': 'P103'})
  🔧 get_payment_status({'order_id': 'O103'})
API call 3

| Order ID | Product Name             | Quantity | Delivery Status | Payment Status |
|----------|--------------------------|---------:|-----------------|----------------|
| O101     | Analytics Platform       | 10       | Delivered       | Paid           |
| O103     | Data Integration Service | 3        | Delivered       | Paid           |
```

---

## 💡 Why tool calling?

A plain LLM does not know your company's data and may invent numbers. With tool calling:

1. The LLM reads the question and **decides which tool(s) to call** and with which arguments.
2. **Your code runs the tool** on the real data (the LLM never touches the database directly).
3. The tool result is sent back to the LLM.
4. The loop repeats until the LLM has everything it needs, then it writes the final answer.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Assistant loop (Python)
    participant L as OpenAI LLM
    participant T as Tools (pandas + Excel)
    U->>A: Question
    A->>L: Question + tool schemas
    L-->>A: tool_calls: get_customer_orders(C101)
    A->>T: Run function
    T-->>A: Orders O101, O103
    A->>L: Tool results
    L-->>A: tool_calls: get_product_details, get_payment_status
    A->>T: Run functions
    T-->>A: Products, payments
    A->>L: Tool results
    L-->>A: Final answer (table)
    A-->>U: Answer
```

---

## 🧰 Tools available to the LLM

| Tool | Input | Returns |
|---|---|---|
| `get_customer_details` | `customer_id` | Name, city, segment |
| `get_customer_orders` | `customer_id` | All orders of the customer |
| `get_order_details` | `order_id` | Product, quantity, date, delivery status |
| `get_product_details` | `product_id` | Product name, unit price |
| `get_payment_status` | `order_id` | Amount paid, due date, payment status |
| `calculate_order_value` | `quantity`, `unit_price` | Total order value |

## 🗃️ Sample data (`data/sales_database.xlsx`)

| Sheet | Columns |
|---|---|
| Orders | order_id, customer_id, product_id, quantity, order_date, status |
| Customers | customer_id, customer_name, city, segment |
| Products | product_id, product_name, unit_price |
| Payments | payment_id, order_id, amount_paid, due_date, payment_status |

The data is fictional sample data for demonstration.

---

## 📁 Project structure

```
├── sales_assistant.ipynb   # step-by-step notebook: data → tools → schemas → agent loop
├── sales_assistant.py      # same assistant as a command-line script
├── data/
│   └── sales_database.xlsx # sample sales database (4 sheets)
├── requirements.txt
├── .env.example            # template for your API key (copy to .env)
└── README.md
```

## 🚀 Getting started

**1. Install**
```bash
git clone https://github.com/rahulns86/TestRepoLLM.git
cd TestRepoLLM
pip install -r requirements.txt
```

**2. Add your OpenAI API key**
```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Then open `.env` and set `OPENAI_API_KEY=...`. The `.env` file is git-ignored, so your key is never uploaded.

**3. Run**
```bash
# one question
python sales_assistant.py "What is the payment status of order O102?"

# interactive chat
python sales_assistant.py

# or open the notebook
jupyter notebook sales_assistant.ipynb
```

### Example questions
- *Show all orders of customer C101 with product names and payment status.*
- *Which orders are still pending delivery?*
- *What is the total value of order O102?*
- *Give me the details of customer C999.* → the assistant says the data is not available instead of inventing it

---

## 🛡️ Design choices

- **No invented data**: the system prompt makes tool results the only source of truth.
- **Safe tool execution**: unknown tools and tool errors are returned to the model as error messages instead of crashing.
- **Bounded loop**: at most 8 model calls per question, which prevents runaway costs.
- **Strict schemas**: `additionalProperties: false` stops the model passing unexpected arguments.
- **Secrets outside code**: the API key is read from `.env` or an environment variable.

## 🔭 Next steps

- Replace Excel with a real database (PostgreSQL / SQL Server)
- Add a Streamlit or FastAPI front end
- Add write tools (e.g. update order status) with human approval
- Log tool calls and add evaluation questions

## 📄 License

MIT. See [LICENSE](LICENSE).
