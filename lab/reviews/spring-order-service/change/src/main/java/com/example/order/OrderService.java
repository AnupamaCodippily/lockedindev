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
