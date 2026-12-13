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
