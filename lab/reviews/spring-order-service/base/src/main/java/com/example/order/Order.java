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
