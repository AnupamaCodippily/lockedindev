package com.example.gateway;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;

class RateLimitFilterTest {
    @Test
    void blocksAfterLimitAndRecovers() throws Exception {
        RateLimitFilter f = new RateLimitFilter();
        for (int i = 0; i < 100; i++) assertTrue(f.allow("a"));
        assertFalse(f.allow("a"));
        Thread.sleep(60_500);
        assertTrue(f.allow("a"));
    }
}
