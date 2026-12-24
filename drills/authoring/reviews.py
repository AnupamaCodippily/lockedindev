"""Generates lab/reviews/<slug>/{meta.json,base/,change/}. change/ overlays base/ on the MR branch."""
import json, sys
from pathlib import Path
from textwrap import dedent

ROOT = Path(sys.argv[1])

def w(slug, side, path, text):
    p = ROOT / slug / side / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dedent(text).lstrip("\n"), encoding="utf-8", newline="\n")

def meta(slug, title, branch, description):
    (ROOT / slug).mkdir(parents=True, exist_ok=True)
    (ROOT / slug / "meta.json").write_text(json.dumps(
        {"slug": slug, "title": title, "branch": branch, "description": dedent(description).strip()}, indent=2), encoding="utf-8", newline="\n")

# ---------------------------------------------------------------- 1 docker
s = "docker-compose-hardening"
meta(s, "Containerise notes-api for local + staging", "feat/containerise",
"""Hey! Added Docker + compose so we can run everything with one command 🎉

- Dockerfile for the API
- compose with Postgres
- mounted the docker socket so the API can spin up sandbox containers for the new 'run snippet' feature

Tested locally, works on my machine. Would love a quick approve so I can demo tomorrow 🙏""")
w(s, "base", "app/main.py", """
    import os
    import psycopg
    from fastapi import FastAPI

    app = FastAPI()

    def conn():
        return psycopg.connect(
            host=os.environ["DB_HOST"], user="notes",
            password=os.environ["DB_PASSWORD"], dbname="notes")

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/notes")
    def notes():
        with conn() as c:
            return c.execute("select id, body from notes").fetchall()
    """)
w(s, "base", "requirements.txt", "fastapi==0.115.0\nuvicorn==0.30.6\npsycopg[binary]==3.2.1\n")
w(s, "base", "README.md", "# notes-api\n\nTiny notes service.\n")
w(s, "change", "Dockerfile", """
    FROM python:latest
    WORKDIR /app
    COPY . .
    RUN pip install -r requirements.txt
    ENV DB_PASSWORD=Sup3rS3cret!
    ENV OPENAI_API_KEY=sk-live-9f8a7b6c5d4e3f2a1b0c
    EXPOSE 8000
    CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
    """)
w(s, "change", "docker-compose.yml", """
    services:
      api:
        build: .
        ports:
          - "8000:8000"
        environment:
          DB_HOST: localhost
        depends_on:
          - db
        volumes:
          - /var/run/docker.sock:/var/run/docker.sock
      db:
        image: postgres:16
        environment:
          POSTGRES_USER: notes
          POSTGRES_PASSWORD: Sup3rS3cret!
          POSTGRES_DB: notes
        ports:
          - "5432:5432"
    """)

# ---------------------------------------------------------------- 2 spring
s = "spring-order-service"
meta(s, "Order placement: reserve stock + notify fulfilment", "feat/place-order",
"""Implements POST /orders:
1. loads cart items
2. reserves stock
3. calls fulfilment-service to create a shipment
4. saves the order

Added a small cache for product lookups to speed things up. All unit tests green.""")
w(s, "base", "pom.xml", """
    <project xmlns="http://maven.apache.org/POM/4.0.0">
      <modelVersion>4.0.0</modelVersion>
      <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>3.3.4</version>
      </parent>
      <groupId>com.example</groupId>
      <artifactId>order-service</artifactId>
      <version>0.1.0</version>
      <properties><java.version>21</java.version></properties>
      <dependencies>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
        <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-jpa</artifactId></dependency>
        <dependency><groupId>org.postgresql</groupId><artifactId>postgresql</artifactId></dependency>
      </dependencies>
    </project>
    """)
w(s, "base", "src/main/java/com/example/order/Cart.java", """
    package com.example.order;

    import jakarta.persistence.*;
    import java.util.List;

    @Entity
    public class Cart {
        @Id Long id;
        Long customerId;
        @OneToMany(mappedBy = "cart", fetch = FetchType.LAZY)
        List<CartItem> items;
        public List<CartItem> getItems() { return items; }
        public Long getCustomerId() { return customerId; }
    }
    """)
w(s, "base", "src/main/java/com/example/order/CartItem.java", """
    package com.example.order;

    import jakarta.persistence.*;

    @Entity
    public class CartItem {
        @Id Long id;
        @ManyToOne Cart cart;
        @ManyToOne(fetch = FetchType.LAZY) Product product;
        int quantity;
        public Product getProduct() { return product; }
        public int getQuantity() { return quantity; }
    }
    """)
w(s, "base", "src/main/java/com/example/order/Product.java", """
    package com.example.order;

    import jakarta.persistence.*;

    @Entity
    public class Product {
        @Id Long id;
        String sku;
        int stock;
        long priceCents;
        public String getSku() { return sku; }
        public int getStock() { return stock; }
        public void setStock(int s) { this.stock = s; }
        public long getPriceCents() { return priceCents; }
    }
    """)
w(s, "change", "src/main/java/com/example/order/OrderService.java", """
    package com.example.order;

    import org.slf4j.Logger;
    import org.slf4j.LoggerFactory;
    import org.springframework.stereotype.Service;
    import org.springframework.transaction.annotation.Transactional;
    import org.springframework.web.client.RestTemplate;

    import java.util.HashMap;
    import java.util.Map;

    @Service
    public class OrderService {
        private static final Logger log = LoggerFactory.getLogger(OrderService.class);

        private final CartRepository carts;
        private final ProductRepository products;
        private final OrderRepository orders;
        private final RestTemplate http = new RestTemplate();
        private final Map<String, Product> productCache = new HashMap<>();

        public OrderService(CartRepository carts, ProductRepository products, OrderRepository orders) {
            this.carts = carts;
            this.products = products;
            this.orders = orders;
        }

        public Order placeOrder(long cartId) throws FulfilmentException {
            return doPlaceOrder(cartId);
        }

        @Transactional
        private Order doPlaceOrder(long cartId) throws FulfilmentException {
            Cart cart = carts.findById(cartId).orElseThrow();
            long total = 0;
            for (CartItem item : cart.getItems()) {
                Product p = cachedProduct(item.getProduct().getSku());
                if (p.getStock() < item.getQuantity()) {
                    throw new IllegalStateException("out of stock: " + p.getSku());
                }
                p.setStock(p.getStock() - item.getQuantity());
                products.save(p);
                total += p.getPriceCents() * item.getQuantity();
            }

            try {
                http.postForObject("http://fulfilment/shipments", cart, String.class);
            } catch (Exception e) {
                log.warn("fulfilment failed, continuing", e);
            }

            Order order = orders.save(new Order(cart.getCustomerId(), total));
            if (total > 1_000_000) {
                throw new FulfilmentException("manual review required");
            }
            return order;
        }

        private Product cachedProduct(String sku) {
            if (!productCache.containsKey(sku)) {
                productCache.put(sku, products.findBySku(sku));
            }
            return productCache.get(sku);
        }
    }
    """)

# ---------------------------------------------------------------- 3 celery
s = "celery-billing-tasks"
meta(s, "Monthly billing via Celery", "feat/billing-tasks",
"""Moves monthly billing out of the cron script into Celery 🚀

- `charge_invoice` charges the card and marks the invoice paid, retries automatically on any error
- `schedule_dunning` reminds customers 3 days later
- `generate_statements` builds PDF statements for all customers

Ran it against staging Stripe, looks good.""")
w(s, "base", "billing/celery_app.py", """
    from celery import Celery

    app = Celery("billing", broker="redis://redis:6379/0", backend="redis://redis:6379/1")
    app.conf.task_acks_late = True
    # visibility_timeout left at default (1 hour)
    """)
w(s, "base", "billing/models.py", """
    # Django-style models (simplified)
    class Invoice(Model):
        customer = ForeignKey("Customer")
        total_cents = IntegerField()
        status = CharField(default="OPEN")
    """)
w(s, "change", "billing/tasks.py", """
    import stripe
    from .celery_app import app
    from .models import Invoice, Customer
    from .pdf import render_statement

    stripe.api_key = "sk_live_51Hx9QeKZk2v8mN3pR7tY"

    _rendered = []


    @app.task(bind=True, autoretry_for=(Exception,), max_retries=10)
    def charge_invoice(self, invoice):
        charge = stripe.Charge.create(
            amount=invoice.total_cents,
            currency="usd",
            customer=invoice.customer.stripe_id,
        )
        invoice.status = "PAID"
        invoice.save()
        schedule_dunning.apply_async(args=[invoice.id], countdown=3 * 24 * 3600)
        return charge.id


    @app.task
    def schedule_dunning(invoice_id):
        inv = Invoice.objects.get(id=invoice_id)
        if inv.status != "PAID":
            send_reminder(inv.customer.email)


    @app.task
    def generate_statements():
        for customer in Customer.objects.all():
            pdf = render_statement.delay(customer.id).get()
            _rendered.append(pdf)
        return len(_rendered)
    """)

# ---------------------------------------------------------------- 4 aws
s = "aws-ingest-pipeline"
meta(s, "S3 → SQS ingest worker", "feat/ingest-worker",
"""New worker that pulls S3 event notifications from SQS, fetches the object, enriches it and stores a summary in DynamoDB.

Infra JSON included for the queue + role. Processing usually takes ~2 min per file for big PDFs.""")
w(s, "base", "README.md", "# ingest\n\nS3 uploads are announced to SQS `ingest-events`.\n")
w(s, "change", "worker/consumer.py", """
    import json
    import time
    import boto3

    QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/ingest-events"


    def run():
        while True:
            sqs = boto3.client("sqs", region_name="us-east-1",
                               aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
                               aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
            resp = sqs.receive_message(QueueUrl=QUEUE_URL, MaxNumberOfMessages=10)
            for msg in resp.get("Messages", []):
                sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
                handle(json.loads(msg["Body"]))


    def handle(event):
        s3 = boto3.client("s3")
        ddb = boto3.resource("dynamodb").Table("ingest-summaries")
        for rec in event["Records"]:
            bucket = rec["s3"]["bucket"]["name"]
            key = rec["s3"]["object"]["key"]
            body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
            # skip if we've seen this checksum before
            existing = ddb.scan(FilterExpression="checksum = :c",
                                ExpressionAttributeValues={":c": checksum(body)})
            if existing["Items"]:
                continue
            summary = enrich(body)   # ~2 minutes for big PDFs
            for attempt in range(5):
                try:
                    ddb.put_item(Item={"key": key, "checksum": checksum(body), "summary": summary})
                    break
                except Exception:
                    time.sleep(0.1)
    """)
w(s, "change", "infra/queue.json", """
    {
      "QueueName": "ingest-events",
      "Attributes": {
        "VisibilityTimeout": "30",
        "MessageRetentionPeriod": "345600"
      }
    }
    """)
w(s, "change", "infra/worker-policy.json", """
    {
      "Version": "2012-10-17",
      "Statement": [
        { "Effect": "Allow", "Action": "*", "Resource": "*" }
      ]
    }
    """)

# ---------------------------------------------------------------- 5 search indexer
s = "search-indexer-contention"
meta(s, "Faster indexer: parallel bulk + immediate visibility", "perf/parallel-indexer",
"""Product wanted new docs searchable instantly, and indexing was slow, so:
- 8 worker threads
- refresh=true so docs show up right away
- one shared bulk buffer, flushed whenever a worker sees it non-empty
- simple retry loop

Indexing throughput looked better in my local test with 1k docs.""")
w(s, "base", "src/main/java/com/example/search/Doc.java", """
    package com.example.search;

    public record Doc(String id, String body, float[] vector) {}
    """)
w(s, "change", "src/main/java/com/example/search/Indexer.java", """
    package com.example.search;

    import org.opensearch.client.opensearch.OpenSearchClient;
    import org.opensearch.client.opensearch.core.BulkRequest;
    import org.opensearch.client.opensearch.core.BulkResponse;
    import org.opensearch.client.opensearch._types.Refresh;

    import java.util.ArrayList;
    import java.util.List;
    import java.util.concurrent.ExecutorService;
    import java.util.concurrent.Executors;

    public class Indexer {
        private final OpenSearchClient client;
        private final ExecutorService pool = Executors.newFixedThreadPool(8);
        private final List<Doc> buffer = new ArrayList<>();

        public Indexer(OpenSearchClient client) {
            this.client = client;
        }

        public void submit(Doc doc) {
            pool.submit(() -> {
                synchronized (buffer) {
                    buffer.add(doc);
                    flush();
                }
            });
        }

        private void flush() {
            if (buffer.isEmpty()) return;
            BulkRequest.Builder br = new BulkRequest.Builder().refresh(Refresh.True);
            for (Doc d : buffer) {
                br.operations(op -> op.index(i -> i.index("products-v3").id(d.id()).document(d)));
            }
            while (true) {
                try {
                    BulkResponse resp = client.bulk(br.build());
                    buffer.clear();
                    return;
                } catch (Exception e) {
                    // retry until it works
                }
            }
        }
    }
    """)
print("ok")

# extra base files so the spring project reads like a real repo
s = "spring-order-service"
for name, body in {
 "CartRepository": "public interface CartRepository extends JpaRepository<Cart, Long> {}",
 "ProductRepository": "public interface ProductRepository extends JpaRepository<Product, Long> {\n    Product findBySku(String sku);\n}",
 "OrderRepository": "public interface OrderRepository extends JpaRepository<Order, Long> {}",
}.items():
    w(s, "base", f"src/main/java/com/example/order/{name}.java",
      f"package com.example.order;\n\nimport org.springframework.data.jpa.repository.JpaRepository;\n\n{body}\n")
w(s, "base", "src/main/java/com/example/order/Order.java", """
    package com.example.order;

    import jakarta.persistence.*;

    @Entity
    @Table(name = "orders")
    public class Order {
        @Id @GeneratedValue Long id;
        Long customerId;
        long totalCents;
        protected Order() {}
        public Order(Long customerId, long totalCents) { this.customerId = customerId; this.totalCents = totalCents; }
    }
    """)
w(s, "base", "src/main/java/com/example/order/FulfilmentException.java", """
    package com.example.order;

    public class FulfilmentException extends Exception {
        public FulfilmentException(String msg) { super(msg); }
    }
    """)
print("ok2")

# days 6-10
import reviews2
reviews2.write_all(w, meta)
print("ok3")

# days 11-13: Linux systems track
import reviews3
reviews3.write_all(w, meta)
print("ok4")
