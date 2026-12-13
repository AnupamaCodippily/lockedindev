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
