from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from decimal import Decimal
import json
import uuid
from enum import Enum

app = FastAPI(
    title="E-Commerce Chat API",
    description="API для електронної комерції з чатом у реальному часі",
    version="1.0.0"
)

class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class MessageType(str, Enum):
    TEXT = "text"
    ORDER_UPDATE = "order_update"
    USER_JOIN = "user_join"
    USER_LEAVE = "user_leave"
    SYSTEM = "system"

class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Decimal = Field(..., gt=0, decimal_places=2)
    category: str = Field(..., min_length=1, max_length=100)
    stock_quantity: int = Field(..., ge=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Customer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = Field(None, max_length=500)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class OrderItem(BaseModel):
    product_id: str
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., gt=0, decimal_places=2)

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    items: List[OrderItem]
    status: OrderStatus = OrderStatus.PENDING
    total_amount: Decimal = Field(..., gt=0, decimal_places=2)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = None

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_name: str
    message: str
    message_type: MessageType = MessageType.TEXT
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    order_id: Optional[str] = None

class CreateProduct(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    price: Decimal = Field(..., gt=0, decimal_places=2)
    category: str = Field(..., min_length=1, max_length=100)
    stock_quantity: int = Field(..., ge=0)

class CreateCustomer(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = Field(None, max_length=500)

class CreateOrder(BaseModel):
    customer_id: str
    items: List[OrderItem]

products_db: List[Product] = []
customers_db: List[Customer] = []
orders_db: List[Order] = []
chat_messages: List[ChatMessage] = []

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_name: str):
        await websocket.accept()
        self.active_connections.append(websocket)
        self.user_connections[user_name] = websocket
        
        join_message = ChatMessage(
            user_name="System",
            message=f"{user_name} приєднався до чату",
            message_type=MessageType.USER_JOIN
        )
        chat_messages.append(join_message)
        await self.broadcast(join_message.dict())

    def disconnect(self, websocket: WebSocket, user_name: str):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if user_name in self.user_connections:
            del self.user_connections[user_name]

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except:
                pass

manager = ConnectionManager()

@app.get("/")
async def root():
    return HTMLResponse(content="""
<!DOCTYPE html>
<html>
<head>
    <title>E-Commerce Chat</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .container { max-width: 800px; margin: 0 auto; }
        .chat-container { border: 1px solid #ccc; height: 400px; overflow-y: auto; padding: 10px; margin: 10px 0; }
        .message { margin: 5px 0; padding: 5px; border-radius: 5px; }
        .user-message { background-color: #e3f2fd; }
        .system-message { background-color: #f3e5f5; font-style: italic; }
        .input-group { margin: 10px 0; }
        input, button { padding: 8px; margin: 5px; }
        .stats { background-color: #f5f5f5; padding: 10px; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🛒 E-Commerce Chat</h1>
        
        <div class="stats">
            <p>📦 Продуктів: <span id="products-count">0</span></p>
            <p>👥 Клієнтів: <span id="customers-count">0</span></p>
            <p>📋 Замовлень: <span id="orders-count">0</span></p>
        </div>

        <div class="input-group">
            <input type="text" id="username" placeholder="Ваше ім'я" />
            <button onclick="connectChat()">Підключитися</button>
        </div>

        <div id="chat-container" class="chat-container"></div>

        <div class="input-group">
            <input type="text" id="messageInput" placeholder="Напишіть повідомлення..." disabled />
            <button onclick="sendMessage()" disabled id="sendBtn">Відправити</button>
        </div>

        <div>
            <h3>🔗 API Посилання:</h3>
            <p><a href="/docs" target="_blank">📚 API Документація</a></p>
            <p><a href="/products" target="_blank">📦 Продукти</a></p>
            <p><a href="/customers" target="_blank">👥 Клієнти</a></p>
            <p><a href="/orders" target="_blank">📋 Замовлення</a></p>
        </div>
    </div>

    <script>
        let ws = null;
        let username = '';

        function connectChat() {
            username = document.getElementById('username').value;
            if (!username) return;

            ws = new WebSocket(`ws://localhost:8002/ws/${username}`);
            
            ws.onopen = function(event) {
                document.getElementById('messageInput').disabled = false;
                document.getElementById('sendBtn').disabled = false;
                updateStats();
            };

            ws.onmessage = function(event) {
                const message = JSON.parse(event.data);
                displayMessage(message);
            };

            ws.onclose = function(event) {
                document.getElementById('messageInput').disabled = true;
                document.getElementById('sendBtn').disabled = true;
            };
        }

        function sendMessage() {
            const input = document.getElementById('messageInput');
            if (ws && input.value) {
                ws.send(input.value);
                input.value = '';
            }
        }

        function displayMessage(message) {
            const container = document.getElementById('chat-container');
            const div = document.createElement('div');
            div.className = message.message_type === 'SYSTEM' ? 'message system-message' : 'message user-message';
            div.innerHTML = `<strong>${message.user_name}:</strong> ${message.message} <small>(${new Date(message.timestamp).toLocaleTimeString()})</small>`;
            container.appendChild(div);
            container.scrollTop = container.scrollHeight;
        }

        async function updateStats() {
            try {
                const [products, customers, orders] = await Promise.all([
                    fetch('/products').then(r => r.json()),
                    fetch('/customers').then(r => r.json()),
                    fetch('/orders').then(r => r.json())
                ]);
                document.getElementById('products-count').textContent = products.length;
                document.getElementById('customers-count').textContent = customers.length;
                document.getElementById('orders-count').textContent = orders.length;
            } catch (error) {
                console.error('Error updating stats:', error);
            }
        }

        document.getElementById('messageInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    </script>
</body>
</html>
    """)

@app.websocket("/ws/{user_name}")
async def websocket_endpoint(websocket: WebSocket, user_name: str):
    await manager.connect(websocket, user_name)
    try:
        while True:
            data = await websocket.receive_text()
            message = ChatMessage(
                user_name=user_name,
                message=data,
                message_type=MessageType.TEXT
            )
            chat_messages.append(message)
            await manager.broadcast(message.dict())
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_name)
        leave_message = ChatMessage(
            user_name="System",
            message=f"{user_name} покинув чат",
            message_type=MessageType.USER_LEAVE
        )
        chat_messages.append(leave_message)
        await manager.broadcast(leave_message.dict())

@app.post("/products", response_model=Product, tags=["Products"])
async def create_product(product: CreateProduct):
    new_product = Product(**product.dict())
    products_db.append(new_product)
    return new_product

@app.get("/products", response_model=List[Product], tags=["Products"])
async def get_products():
    return products_db

@app.get("/products/{product_id}", response_model=Product, tags=["Products"])
async def get_product(product_id: str):
    product = next((p for p in products_db if p.id == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не знайдено")
    return product

@app.post("/customers", response_model=Customer, tags=["Customers"])
async def create_customer(customer: CreateCustomer):
    if any(c.email == customer.email for c in customers_db):
        raise HTTPException(status_code=400, detail="Клієнт з таким email вже існує")
    
    new_customer = Customer(**customer.dict())
    customers_db.append(new_customer)
    return new_customer

@app.get("/customers", response_model=List[Customer], tags=["Customers"])
async def get_customers():
    return customers_db

@app.post("/orders", response_model=Order, tags=["Orders"])
async def create_order(order: CreateOrder):
    customer = next((c for c in customers_db if c.id == order.customer_id), None)
    if not customer:
        raise HTTPException(status_code=404, detail="Клієнта не знайдено")
    
    total_amount = Decimal('0')
    for item in order.items:
        product = next((p for p in products_db if p.id == item.product_id), None)
        if not product:
            raise HTTPException(status_code=404, detail=f"Продукт {item.product_id} не знайдено")
        if product.stock_quantity < item.quantity:
            raise HTTPException(status_code=400, detail=f"Недостатньо товару {product.name}")
        
        total_amount += item.unit_price * item.quantity
    
    new_order = Order(
        customer_id=order.customer_id,
        items=order.items,
        total_amount=total_amount
    )
    orders_db.append(new_order)
    
    for item in order.items:
        product = next(p for p in products_db if p.id == item.product_id)
        product.stock_quantity -= item.quantity
    
    return new_order

@app.get("/orders", response_model=List[Order], tags=["Orders"])
async def get_orders():
    return orders_db

@app.get("/chat/messages", response_model=List[ChatMessage], tags=["Chat"])
async def get_chat_messages():
    return chat_messages[-50:]

@app.post("/seed", tags=["Data"])
async def seed_data():
    global products_db, customers_db, orders_db
    
    products_db = [
        Product(name="Laptop", description="Gaming laptop", price=Decimal('25000.00'), category="Electronics", stock_quantity=10),
        Product(name="Mouse", description="Wireless mouse", price=Decimal('500.00'), category="Accessories", stock_quantity=50),
        Product(name="Keyboard", description="Mechanical keyboard", price=Decimal('1500.00'), category="Accessories", stock_quantity=30)
    ]
    
    customers_db = [
        Customer(name="Іван Петренко", email="ivan@example.com", phone="+380123456789"),
        Customer(name="Марія Коваленко", email="maria@example.com", phone="+380987654321")
    ]
    
    return {"message": "Тестові дані створено", "products": len(products_db), "customers": len(customers_db)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
