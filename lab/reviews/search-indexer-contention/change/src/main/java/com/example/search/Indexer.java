package com.example.search;

import org.opensearch.client.opensearch.OpenSearchClient;
import org.opensearch.client.opensearch.core.BulkRequest;
import org.opensearch.client.opensearch.core.BulkResponse;
import org.opensearch.client.opensearch._types.Refresh;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class Indexer {
    private final OpenSearchClient client;
    private final ExecutorService pool = Executors.newFixedThreadPool(8);
    private final List<Doc> buffer = new ArrayList<>();

    public Indexer(OpenSearchClient client) {
        this.client = client;
    }

    public void submit(Doc doc) {
        pool.submit(() -> {
            synchronized (buffer) {
                buffer.add(doc);
                flush();
            }
        });
    }

    private void flush() {
        if (buffer.isEmpty()) return;
        BulkRequest.Builder br = new BulkRequest.Builder().refresh(Refresh.True);
        for (Doc d : buffer) {
            br.operations(op -> op.index(i -> i.index("products-v3").id(d.id()).document(d)));
        }
        while (true) {
            try {
                BulkResponse resp = client.bulk(br.build());
                buffer.clear();
                return;
            } catch (Exception e) {
                // retry until it works
            }
        }
    }
}
