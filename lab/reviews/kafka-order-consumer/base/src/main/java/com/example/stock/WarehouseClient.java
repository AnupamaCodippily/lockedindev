package com.example.stock;

public interface WarehouseClient {
    /** Reserves stock for the order. Usually 200 ms, up to 30 s at peak. Not idempotent. */
    void reserve(String orderJson);
}
