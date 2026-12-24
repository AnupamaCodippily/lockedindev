package com.example.gateway;

import jakarta.servlet.*;
import jakarta.servlet.http.HttpServletRequest;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import org.springframework.stereotype.Component;

@Component
public class RateLimitFilter implements Filter {
    static final int LIMIT = 100;
    static final long WINDOW_MS = 60_000;

    private final Map<String, Integer> counts = new HashMap<>();
    private volatile long windowStart = System.currentTimeMillis();

    @Override
    public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain)
            throws IOException, ServletException {
        HttpServletRequest http = (HttpServletRequest) req;
        String client = http.getHeader("X-Forwarded-For");
        if (client == null) client = http.getRemoteAddr();

        if (!allow(client)) {
            throw new ServletException("rate limit exceeded for " + client);
        }
        chain.doFilter(req, res);
    }

    boolean allow(String client) {
        if (System.currentTimeMillis() - windowStart > WINDOW_MS) {
            resetWindow();
        }
        int n = counts.getOrDefault(client, 0);
        if (n >= LIMIT) return false;
        counts.put(client, n + 1);
        return true;
    }

    private synchronized void resetWindow() {
        for (Map.Entry<String, Integer> e : counts.entrySet()) {
            e.setValue(0);
        }
        windowStart = System.currentTimeMillis();
    }
}
