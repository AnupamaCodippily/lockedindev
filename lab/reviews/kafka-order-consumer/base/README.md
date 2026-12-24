# stock-service

Topic `orders`: 12 partitions, keyed by order id. Consumers of `stock-events` rely on events for one order arriving in sequence.
