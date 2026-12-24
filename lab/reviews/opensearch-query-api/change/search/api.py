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
