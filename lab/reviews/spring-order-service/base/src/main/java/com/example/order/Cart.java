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
