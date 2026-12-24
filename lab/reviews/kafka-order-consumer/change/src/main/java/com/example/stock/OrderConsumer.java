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
