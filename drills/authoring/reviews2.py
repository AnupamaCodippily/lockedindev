"""MR scenarios for days 6-10. Run through reviews.py, which supplies w() and meta()."""


def write_all(w, meta):
    # ------------------------------------------------------------ day 6: CI
    s = "ci-deploy-pipeline"
    meta(s, "One-click deploys for the API", "feat/pipeline",
    """Replaces the manual deploy doc with a pipeline.

    - runs tests, builds and pushes the image, deploys, migrates, smoke-tests
    - prints some debug info, because the runner was confusing me
    - one test is failing on CI but passes locally, will look at it next week""")
    w(s, "base", "README.md", "# orders-api\n\nDeploy: see the wiki page (ssh to the box, pull, restart).\n")
    w(s, "base", "docker-compose.prod.yml", """
        services:
          api:
            image: registry.example.com/orders-api:latest
            ports: ["80:8000"]
        """)
    w(s, "change", ".gitlab-ci.yml", """
        stages: [test, build, deploy]

        variables:
          AWS_ACCESS_KEY_ID: AKIAIOSFODNN7EXAMPLE
          AWS_SECRET_ACCESS_KEY: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
          IMAGE: registry.example.com/orders-api:latest

        test:
          stage: test
          image: python:3.12-slim
          script:
            - pip install -r requirements.txt
            - pytest || true

        build:
          stage: build
          image: docker:27
          services: ["docker:27-dind"]
          script:
            - echo "$REGISTRY_PASSWORD" | docker login -u ci --password-stdin registry.example.com
            - docker build -t $IMAGE .
            - docker push $IMAGE

        deploy-production:
          stage: deploy
          script:
            - ./scripts/deploy.sh
        """)
    w(s, "change", "scripts/deploy.sh", """
        #!/usr/bin/env bash
        set -euxo pipefail
        env | sort

        ssh deploy@prod.example.com "docker compose -f docker-compose.prod.yml pull && docker compose -f docker-compose.prod.yml up -d"
        ssh deploy@prod.example.com "docker compose -f docker-compose.prod.yml exec -T api python manage.py migrate"

        sleep 5
        curl -s https://api.example.com/health
        echo "deploy OK"
        """)

    # ----------------------------------------------------------- day 6: k8s
    s = "k8s-checkout-rollout"
    meta(s, "Move checkout to Kubernetes", "feat/k8s-manifests",
    """Manifests for moving checkout off the VMs.

    - 3 replicas, autoscaling, disruption budget
    - liveness also checks the payment provider, so we notice when they are down
    - quick shutdown, so rollouts are fast

    `kubectl apply` works on the dev cluster.""")
    w(s, "base", "README.md", "# checkout\n\nSpring Boot service, listens on 8080. `/actuator/health/readiness` and `/actuator/health/liveness` are enabled.\n")
    w(s, "change", "k8s/deployment.yaml", """
        apiVersion: apps/v1
        kind: Deployment
        metadata:
          name: checkout
        spec:
          replicas: 3
          selector:
            matchLabels:
              app: checkout
          template:
            metadata:
              labels:
                app: checkout
            spec:
              terminationGracePeriodSeconds: 0
              containers:
                - name: checkout
                  image: registry.example.com/checkout:2.14.0
                  ports:
                    - containerPort: 8080
                  env:
                    - name: JAVA_TOOL_OPTIONS
                      value: "-Xms1g -Xmx1g"
                  envFrom:
                    - configMapRef:
                        name: checkout-config
                  resources:
                    requests: { cpu: 500m, memory: 512Mi }
                    limits: { memory: 768Mi }
                  readinessProbe:
                    httpGet: { path: /actuator/health/readiness, port: 8081 }
                  livenessProbe:
                    httpGet: { path: /health/payment-provider, port: 8080 }
                    periodSeconds: 5
                    failureThreshold: 2
        """)
    w(s, "change", "k8s/service.yaml", """
        apiVersion: v1
        kind: Service
        metadata:
          name: checkout
        spec:
          selector:
            app: checkout-service
          ports:
            - port: 80
              targetPort: 8080
        """)
    w(s, "change", "k8s/config.yaml", """
        apiVersion: v1
        kind: ConfigMap
        metadata:
          name: checkout-config
        data:
          LOG_LEVEL: info
          PAYMENT_BASE_URL: https://payments.example.com
          PAYMENT_API_KEY: live-7c1f0b52e9
        """)
    w(s, "change", "k8s/scaling.yaml", """
        apiVersion: autoscaling/v2
        kind: HorizontalPodAutoscaler
        metadata:
          name: checkout
        spec:
          scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: checkout }
          minReplicas: 1
          maxReplicas: 10
          metrics:
            - type: Resource
              resource:
                name: cpu
                target: { type: Utilization, averageUtilization: 70 }
        ---
        apiVersion: policy/v1
        kind: PodDisruptionBudget
        metadata:
          name: checkout
        spec:
          minAvailable: 3
          selector:
            matchLabels:
              app: checkout
        """)

    # ------------------------------------------------------- day 7: account
    s = "spring-account-api"
    pkg = "src/main/java/com/example/account"
    meta(s, "Account endpoints: profile, search, password reset", "feat/account-api",
    """Adds what the mobile team asked for:
    - GET/PUT /accounts/{id}
    - search for the support tool
    - password reset by token

    Opened up /accounts/** in the security config, because the app was getting 401s. Can tighten later.""")
    w(s, "base", f"{pkg}/Account.java", """
        package com.example.account;

        import jakarta.persistence.*;

        @Entity
        public class Account {
            @Id @GeneratedValue Long id;
            String email;
            String displayName;
            String role = "USER";
            String passwordHash;
            String resetToken;

            public Long getId() { return id; }
            public void setId(Long id) { this.id = id; }
            public String getEmail() { return email; }
            public void setEmail(String v) { this.email = v; }
            public String getDisplayName() { return displayName; }
            public void setDisplayName(String v) { this.displayName = v; }
            public String getRole() { return role; }
            public void setRole(String v) { this.role = v; }
            public String getPasswordHash() { return passwordHash; }
            public void setPasswordHash(String v) { this.passwordHash = v; }
            public String getResetToken() { return resetToken; }
            public void setResetToken(String v) { this.resetToken = v; }
        }
        """)
    w(s, "base", f"{pkg}/AccountRepository.java", """
        package com.example.account;

        import java.util.Optional;
        import org.springframework.data.jpa.repository.JpaRepository;

        public interface AccountRepository extends JpaRepository<Account, Long> {
            Optional<Account> findByEmail(String email);
            Optional<Account> findByResetToken(String token);
        }
        """)
    w(s, "change", f"{pkg}/SecurityConfig.java", """
        package com.example.account;

        import org.springframework.context.annotation.Bean;
        import org.springframework.context.annotation.Configuration;
        import org.springframework.security.config.Customizer;
        import org.springframework.security.config.annotation.web.builders.HttpSecurity;
        import org.springframework.security.web.SecurityFilterChain;

        @Configuration
        public class SecurityConfig {
            @Bean
            SecurityFilterChain api(HttpSecurity http) throws Exception {
                return http
                    .csrf(c -> c.disable())
                    .authorizeHttpRequests(a -> a
                        .requestMatchers("/accounts/**").permitAll()
                        .anyRequest().authenticated())
                    .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))
                    .build();
            }
        }
        """)
    w(s, "change", f"{pkg}/AccountController.java", """
        package com.example.account;

        import jakarta.persistence.EntityManager;
        import java.util.List;
        import org.springframework.web.bind.annotation.*;

        @RestController
        @RequestMapping("/accounts")
        public class AccountController {
            private final AccountRepository accounts;
            private final PasswordService passwords;
            private final EntityManager em;

            public AccountController(AccountRepository accounts, PasswordService passwords, EntityManager em) {
                this.accounts = accounts;
                this.passwords = passwords;
                this.em = em;
            }

            @GetMapping("/{id}")
            public Account get(@PathVariable Long id) {
                return accounts.findById(id).orElseThrow();
            }

            @PutMapping("/{id}")
            public Account update(@PathVariable Long id, @RequestBody Account body) {
                body.setId(id);
                return accounts.save(body);
            }

            @GetMapping("/search")
            @SuppressWarnings("unchecked")
            public List<Account> search(@RequestParam String q) {
                return em.createNativeQuery(
                    "select * from account where email like '%" + q + "%'", Account.class).getResultList();
            }

            @PostMapping("/reset-request")
            public void requestReset(@RequestParam String email) {
                passwords.requestReset(email);
            }

            @PostMapping("/reset")
            public void reset(@RequestParam String token, @RequestParam String password) {
                passwords.reset(token, password);
            }
        }
        """)
    w(s, "change", f"{pkg}/PasswordService.java", """
        package com.example.account;

        import java.math.BigInteger;
        import java.nio.charset.StandardCharsets;
        import java.security.MessageDigest;
        import java.util.Random;
        import org.slf4j.Logger;
        import org.slf4j.LoggerFactory;
        import org.springframework.stereotype.Service;

        @Service
        public class PasswordService {
            private static final Logger log = LoggerFactory.getLogger(PasswordService.class);
            private final Random random = new Random();
            private final AccountRepository accounts;

            public PasswordService(AccountRepository accounts) {
                this.accounts = accounts;
            }

            public void requestReset(String email) {
                Account a = accounts.findByEmail(email).orElseThrow();
                a.setResetToken(String.valueOf(random.nextInt(1_000_000)));
                accounts.save(a);
                log.info("reset token for {} is {}", email, a.getResetToken());
            }

            public void reset(String token, String password) {
                Account a = accounts.findByResetToken(token).orElseThrow();
                a.setPasswordHash(hash(password));
                a.setResetToken(null);
                accounts.save(a);
            }

            private String hash(String password) {
                try {
                    byte[] d = MessageDigest.getInstance("MD5").digest(password.getBytes(StandardCharsets.UTF_8));
                    return new BigInteger(1, d).toString(16);
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            }
        }
        """)

    # -------------------------------------------------- day 7: rate limiter
    s = "java-rate-limiter"
    pkg = "src/main/java/com/example/gateway"
    meta(s, "Rate limit: 100 requests/min per client", "feat/rate-limit",
    """We got hammered by a scraper last week, so this adds a servlet filter that limits each client to 100 requests a minute.

    No new dependencies, it's all in memory. Includes a test. We run 8 gateway instances behind the ALB.""")
    w(s, "base", "README.md", "# gateway\n\nPublic edge service. 8 instances behind an ALB, about 3k requests/s in total.\n")
    w(s, "change", f"{pkg}/RateLimitFilter.java", """
        package com.example.gateway;

        import jakarta.servlet.*;
        import jakarta.servlet.http.HttpServletRequest;
        import java.io.IOException;
        import java.util.HashMap;
        import java.util.Map;
        import org.springframework.stereotype.Component;

        @Component
        public class RateLimitFilter implements Filter {
            static final int LIMIT = 100;
            static final long WINDOW_MS = 60_000;

            private final Map<String, Integer> counts = new HashMap<>();
            private volatile long windowStart = System.currentTimeMillis();

            @Override
            public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain)
                    throws IOException, ServletException {
                HttpServletRequest http = (HttpServletRequest) req;
                String client = http.getHeader("X-Forwarded-For");
                if (client == null) client = http.getRemoteAddr();

                if (!allow(client)) {
                    throw new ServletException("rate limit exceeded for " + client);
                }
                chain.doFilter(req, res);
            }

            boolean allow(String client) {
                if (System.currentTimeMillis() - windowStart > WINDOW_MS) {
                    resetWindow();
                }
                int n = counts.getOrDefault(client, 0);
                if (n >= LIMIT) return false;
                counts.put(client, n + 1);
                return true;
            }

            private synchronized void resetWindow() {
                for (Map.Entry<String, Integer> e : counts.entrySet()) {
                    e.setValue(0);
                }
                windowStart = System.currentTimeMillis();
            }
        }
        """)
    w(s, "change", "src/test/java/com/example/gateway/RateLimitFilterTest.java", """
        package com.example.gateway;

        import static org.junit.jupiter.api.Assertions.*;

        import org.junit.jupiter.api.Test;

        class RateLimitFilterTest {
            @Test
            void blocksAfterLimitAndRecovers() throws Exception {
                RateLimitFilter f = new RateLimitFilter();
                for (int i = 0; i < 100; i++) assertTrue(f.allow("a"));
                assertFalse(f.allow("a"));
                Thread.sleep(60_500);
                assertTrue(f.allow("a"));
            }
        }
        """)

    # ------------------------------------------------------- day 8: uploads
    s = "fastapi-upload-service"
    meta(s, "Document upload + thumbnails", "feat/uploads",
    """Customers can upload documents and see a thumbnail 🎉

    - POST /documents, GET /documents/{id}
    - thumbnails through ImageMagick
    - CORS opened up so the frontend works from any preview URL

    We run 4 uvicorn workers.""")
    w(s, "base", "app/auth.py", """
        from fastapi import Header, HTTPException


        def current_user(authorization: str = Header(...)) -> str:
            user = verify_token(authorization.removeprefix("Bearer "))
            if user is None:
                raise HTTPException(status_code=401)
            return user


        def verify_token(token: str) -> str | None:
            ...
        """)
    w(s, "base", "requirements.txt", "fastapi==0.115.0\nuvicorn==0.30.6\npython-multipart==0.0.12\n")
    w(s, "change", "app/main.py", """
        import os
        import subprocess
        import uuid

        from fastapi import Depends, FastAPI, UploadFile
        from fastapi.middleware.cors import CORSMiddleware
        from fastapi.responses import FileResponse

        from .auth import current_user

        UPLOAD_DIR = "/data/uploads"

        app = FastAPI()
        app.add_middleware(
            CORSMiddleware,
            allow_origin_regex=".*",
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        documents = {}


        @app.post("/documents")
        async def upload(file: UploadFile, user: str = Depends(current_user)):
            try:
                data = await file.read()
                path = os.path.join(UPLOAD_DIR, file.filename)
                with open(path, "wb") as f:
                    f.write(data)
                subprocess.run(f"convert {path} -resize 200x200 {path}.thumb.png", shell=True, check=True)
                doc_id = str(uuid.uuid4())
                documents[doc_id] = {"path": path, "owner": user}
                return {"id": doc_id}
            except Exception as e:
                return {"error": str(e), "dir": UPLOAD_DIR}


        @app.get("/documents/{doc_id}")
        async def download(doc_id: str):
            return FileResponse(documents[doc_id]["path"])
        """)

    # -------------------------------------------------------- day 8: export
    s = "celery-nightly-export"
    meta(s, "Nightly customer export to partner", "feat/partner-export",
    """Sends yesterday's new customers to the partner's SFTP every night at 01:00.

    - beat runs with 2 replicas for high availability
    - Redis lock so that it never runs twice
    - retries if the partner is down

    Tested with 50 customers.""")
    w(s, "base", "export/celery_app.py", """
        from celery import Celery

        app = Celery("export", broker="redis://redis:6379/0")
        """)
    w(s, "base", "export/sftp.py", """
        def append(remote_path: str, line: str) -> None:
            \"\"\"Append one line to a file on the partner's SFTP server.\"\"\"
            ...
        """)
    w(s, "change", "deploy/docker-compose.yml", """
        services:
          worker:
            image: registry.example.com/export:1.8.0
            command: celery -A export.celery_app worker --concurrency=4
            deploy: { replicas: 3 }
          beat:
            image: registry.example.com/export:1.8.0
            command: celery -A export.celery_app beat
            deploy: { replicas: 2 }
        """)
    w(s, "change", "export/tasks.py", """
        import logging
        from datetime import datetime, timedelta

        import redis
        from celery.schedules import crontab

        from . import sftp
        from .celery_app import app
        from .models import Customer

        log = logging.getLogger(__name__)
        r = redis.Redis(host="redis")

        app.conf.beat_schedule = {
            "nightly-export": {"task": "export.tasks.nightly_export", "schedule": crontab(hour=1, minute=0)},
        }


        @app.task(bind=True, max_retries=None)
        def nightly_export(self):
            if not r.setnx("export-lock", "1"):
                log.info("export already running")
                return "ok"

            yesterday = (datetime.now() - timedelta(days=1)).date()
            customers = [c for c in list(Customer.objects.all()) if c.created_at.date() == yesterday]
            try:
                for c in customers:
                    line = f"{c.id},{c.name},{c.email},{c.phone},{c.date_of_birth}"
                    log.info("exporting %s", line)
                    sftp.append(f"/in/customers-{yesterday}.csv", line)
            except ConnectionError as e:
                r.delete("export-lock")
                raise self.retry(exc=e, countdown=0)
            except Exception as e:
                log.warning("export problem: %s", e)
            r.delete("export-lock")
            return "ok"
        """)

    # ----------------------------------------------------- day 9: terraform
    s = "terraform-web-stack"
    meta(s, "Terraform for the production web stack", "feat/prod-infra",
    """First production environment, all in Terraform.

    - web instance + Postgres + bucket for customer files
    - SSH open so that we can debug
    - admin role on the instance for now, since I kept hitting AccessDenied

    Applied from my laptop to a sandbox account and it came up fine.""")
    w(s, "base", "README.md", "# infra\n\nTerraform for all environments. Customer files are private documents (invoices, contracts).\n")
    w(s, "change", "prod/main.tf", """
        terraform {
          required_providers {
            aws = {
              source  = "hashicorp/aws"
              version = "~> 5.60"
            }
          }
        }

        provider "aws" {
          region = "eu-west-1"
        }

        data "aws_ami" "web" {
          most_recent = true
          filter {
            name   = "name"
            values = ["ubuntu-web-base-*"]
          }
        }

        resource "aws_instance" "web" {
          ami                    = data.aws_ami.web.id
          instance_type          = "m6i.large"
          availability_zone      = "eu-west-1a"
          iam_instance_profile   = aws_iam_instance_profile.web.name
          vpc_security_group_ids = [aws_security_group.web.id]
          metadata_options {
            http_endpoint = "enabled"
            http_tokens   = "optional"
          }
        }

        resource "aws_security_group" "web" {
          ingress {
            from_port   = 443
            to_port     = 443
            protocol    = "tcp"
            cidr_blocks = ["0.0.0.0/0"]
          }
          ingress {
            from_port   = 22
            to_port     = 22
            protocol    = "tcp"
            cidr_blocks = ["0.0.0.0/0"]
          }
          egress {
            from_port   = 0
            to_port     = 0
            protocol    = "-1"
            cidr_blocks = ["0.0.0.0/0"]
          }
        }
        """)
    w(s, "change", "prod/data.tf", """
        resource "aws_db_instance" "main" {
          identifier              = "prod-main"
          engine                  = "postgres"
          engine_version          = "16"
          instance_class          = "db.r6g.large"
          allocated_storage       = 100
          storage_encrypted       = true
          username                = "app"
          password                = "Pr0d-Postgres-2026"
          multi_az                = false
          backup_retention_period = 7
          deletion_protection     = false
          skip_final_snapshot     = true
        }

        resource "aws_s3_bucket" "files" {
          bucket = "acme-prod-customer-files"
        }

        resource "aws_s3_bucket_public_access_block" "files" {
          bucket                  = aws_s3_bucket.files.id
          block_public_acls       = false
          block_public_policy     = false
          ignore_public_acls      = false
          restrict_public_buckets = false
        }

        resource "aws_s3_bucket_policy" "files" {
          bucket = aws_s3_bucket.files.id
          policy = jsonencode({
            Version = "2012-10-17"
            Statement = [{
              Effect    = "Allow"
              Principal = "*"
              Action    = "s3:GetObject"
              Resource  = "${aws_s3_bucket.files.arn}/*"
            }]
          })
        }
        """)
    w(s, "change", "prod/iam.tf", """
        resource "aws_iam_role" "web" {
          name = "prod-web"
          assume_role_policy = jsonencode({
            Version = "2012-10-17"
            Statement = [{
              Effect    = "Allow"
              Principal = { Service = "ec2.amazonaws.com" }
              Action    = "sts:AssumeRole"
            }]
          })
        }

        resource "aws_iam_role_policy_attachment" "web" {
          role       = aws_iam_role.web.name
          policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
        }

        resource "aws_iam_instance_profile" "web" {
          name = "prod-web"
          role = aws_iam_role.web.name
        }
        """)

    # -------------------------------------------------------- day 9: search
    s = "opensearch-query-api"
    meta(s, "Product search API (hybrid, multi-tenant)", "feat/search-api",
    """New search endpoint, plus an admin endpoint to upsert a product.

    - lexical and vector search
    - each tenant sees only its own products
    - power users can use the full query syntax (AND/OR, field:value)

    Works well with the demo tenant.""")
    w(s, "base", "search/embed.py", """
        def embed(text: str) -> list[float]:
            \"\"\"Return a 384-dimension embedding for the text.\"\"\"
            ...
        """)
    w(s, "base", "README.md", "# search-api\n\nProducts of every tenant share the `products` alias. Users log in through the gateway, which sets a signed session.\n")
    w(s, "change", "search/api.py", """
        from fastapi import FastAPI
        from fastapi.responses import JSONResponse
        from opensearchpy import OpenSearch

        from .embed import embed

        app = FastAPI()
        client = OpenSearch(
            hosts=["https://search.internal:9200"],
            http_auth=("admin", "Adm1n-Search!"),
            verify_certs=False,
            timeout=None,
        )


        @app.get("/search")
        def search(q: str, tenant_id: str, page: int = 0, size: int = 20, semantic: bool = False):
            if semantic:
                body = {
                    "size": size,
                    "query": {"knn": {"embedding": {"vector": embed(q), "k": size}}},
                    "post_filter": {"term": {"tenant_id": tenant_id}},
                }
            else:
                body = {
                    "from": page * size,
                    "size": size,
                    "query": {
                        "bool": {
                            "must": [
                                {"query_string": {"query": q}},
                                {"term": {"tenant_id": tenant_id}},
                                {"term": {"status": "active"}},
                            ]
                        }
                    },
                }
            try:
                return client.search(index="products", body=body)["hits"]
            except Exception as e:
                return JSONResponse({"error": repr(e), "query": body}, status_code=500)


        @app.put("/admin/products/{product_id}")
        def upsert(product_id: str, product: dict):
            product["embedding"] = embed(product["title"])
            client.index(index="products", id=product_id, body=product)
            client.indices.refresh(index="products")
            return {"ok": True}
        """)

    # ------------------------------------------------------- day 10: wallet
    s = "wallet-transfer-sql"
    meta(s, "Wallet-to-wallet transfers", "feat/transfers",
    """Users can send money to each other 💸

    - POST /transfers
    - transfers table for history
    - cleaned up the unused `nickname` column while I was in there
    - the mobile app retries on timeout, so flaky networks are covered

    wallets has about 40M rows in production.""")
    w(s, "base", "app/db.py", """
        import os

        import psycopg


        def connect():
            return psycopg.connect(os.environ["DATABASE_URL"])
        """)
    w(s, "base", "migrations/001_wallets.sql", """
        CREATE TABLE wallets (
          id       bigserial PRIMARY KEY,
          user_id  bigint NOT NULL,
          nickname text,
          balance  double precision NOT NULL DEFAULT 0
        );
        """)
    w(s, "change", "migrations/002_transfers.sql", """
        CREATE TABLE transfers (
          id          bigserial PRIMARY KEY,
          from_wallet bigint REFERENCES wallets(id) ON DELETE CASCADE,
          to_wallet   bigint REFERENCES wallets(id) ON DELETE CASCADE,
          amount      double precision,
          created_at  timestamptz DEFAULT now()
        );

        CREATE INDEX idx_wallets_user ON wallets (user_id);

        ALTER TABLE wallets DROP COLUMN nickname;
        """)
    w(s, "change", "app/transfers.py", """
        from fastapi import APIRouter, Depends, HTTPException
        from pydantic import BaseModel

        from .auth import current_user
        from .db import connect

        router = APIRouter()


        class Transfer(BaseModel):
            from_wallet: int
            to_wallet: int
            amount: float


        @router.post("/transfers")
        def create_transfer(t: Transfer, user=Depends(current_user)):
            with connect() as db:
                row = db.execute("SELECT balance FROM wallets WHERE id = %s", (t.from_wallet,)).fetchone()
                if row is None:
                    raise HTTPException(404, "wallet not found")
                balance = row[0]
                if balance < t.amount:
                    raise HTTPException(400, "insufficient funds")

                db.execute("UPDATE wallets SET balance = %s WHERE id = %s", (balance - t.amount, t.from_wallet))
                db.commit()
                db.execute("UPDATE wallets SET balance = balance + %s WHERE id = %s", (t.amount, t.to_wallet))
                db.execute(
                    "INSERT INTO transfers (from_wallet, to_wallet, amount) VALUES (%s, %s, %s)",
                    (t.from_wallet, t.to_wallet, t.amount),
                )
                db.commit()
            return {"status": "ok"}
        """)
    w(s, "base", "app/auth.py", """
        def current_user():
            \"\"\"FastAPI dependency: returns the logged-in user (id, email) or raises 401.\"\"\"
            ...
        """)

    # -------------------------------------------------------- day 10: kafka
    s = "kafka-order-consumer"
    pkg = "src/main/java/com/example/stock"
    meta(s, "Stream orders from Kafka instead of the nightly batch", "feat/order-stream",
    """Stock is now reserved as orders arrive, not overnight.

    - consumes `orders`, calls warehouse-api for each order, publishes to `stock-events`
    - retries until the warehouse accepts it, so nothing gets lost
    - tuned the producer for speed

    Ran it against the dev topic for an hour with no errors.""")
    w(s, "base", f"{pkg}/WarehouseClient.java", """
        package com.example.stock;

        public interface WarehouseClient {
            /** Reserves stock for the order. Usually 200 ms, up to 30 s at peak. Not idempotent. */
            void reserve(String orderJson);
        }
        """)
    w(s, "base", "README.md", "# stock-service\n\nTopic `orders`: 12 partitions, keyed by order id. Consumers of `stock-events` rely on events for one order arriving in sequence.\n")
    w(s, "change", f"{pkg}/OrderConsumer.java", """
        package com.example.stock;

        import java.time.Duration;
        import java.util.List;
        import java.util.Properties;
        import java.util.UUID;
        import org.apache.kafka.clients.consumer.ConsumerRecord;
        import org.apache.kafka.clients.consumer.KafkaConsumer;
        import org.apache.kafka.clients.producer.KafkaProducer;
        import org.apache.kafka.clients.producer.ProducerRecord;
        import org.apache.kafka.common.serialization.StringDeserializer;
        import org.apache.kafka.common.serialization.StringSerializer;

        public class OrderConsumer implements Runnable {
            private final WarehouseClient warehouse;

            public OrderConsumer(WarehouseClient warehouse) {
                this.warehouse = warehouse;
            }

            @Override
            public void run() {
                Properties c = new Properties();
                c.put("bootstrap.servers", "kafka:9092");
                c.put("group.id", "stock-" + UUID.randomUUID());
                c.put("auto.offset.reset", "latest");
                c.put("enable.auto.commit", "true");
                c.put("auto.commit.interval.ms", "1000");
                c.put("max.poll.records", "500");
                c.put("key.deserializer", StringDeserializer.class.getName());
                c.put("value.deserializer", StringDeserializer.class.getName());

                Properties p = new Properties();
                p.put("bootstrap.servers", "kafka:9092");
                p.put("acks", "0");
                p.put("key.serializer", StringSerializer.class.getName());
                p.put("value.serializer", StringSerializer.class.getName());

                KafkaConsumer<String, String> consumer = new KafkaConsumer<>(c);
                KafkaProducer<String, String> producer = new KafkaProducer<>(p);
                consumer.subscribe(List.of("orders"));

                while (true) {
                    for (ConsumerRecord<String, String> rec : consumer.poll(Duration.ofMillis(500))) {
                        handle(rec, producer);
                    }
                }
            }

            private void handle(ConsumerRecord<String, String> rec, KafkaProducer<String, String> producer) {
                while (true) {
                    try {
                        warehouse.reserve(rec.value());
                        producer.send(new ProducerRecord<>("stock-events", UUID.randomUUID().toString(), rec.value()));
                        return;
                    } catch (Exception e) {
                        System.out.println("retrying " + rec.key());
                    }
                }
            }
        }
        """)
