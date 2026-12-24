package com.example.account;

import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Random;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

@Service
public class PasswordService {
    private static final Logger log = LoggerFactory.getLogger(PasswordService.class);
    private final Random random = new Random();
    private final AccountRepository accounts;

    public PasswordService(AccountRepository accounts) {
        this.accounts = accounts;
    }

    public void requestReset(String email) {
        Account a = accounts.findByEmail(email).orElseThrow();
        a.setResetToken(String.valueOf(random.nextInt(1_000_000)));
        accounts.save(a);
        log.info("reset token for {} is {}", email, a.getResetToken());
    }

    public void reset(String token, String password) {
        Account a = accounts.findByResetToken(token).orElseThrow();
        a.setPasswordHash(hash(password));
        a.setResetToken(null);
        accounts.save(a);
    }

    private String hash(String password) {
        try {
            byte[] d = MessageDigest.getInstance("MD5").digest(password.getBytes(StandardCharsets.UTF_8));
            return new BigInteger(1, d).toString(16);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
