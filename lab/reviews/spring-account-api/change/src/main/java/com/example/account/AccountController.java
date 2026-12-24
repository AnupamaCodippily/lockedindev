package com.example.account;

import jakarta.persistence.EntityManager;
import java.util.List;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/accounts")
public class AccountController {
    private final AccountRepository accounts;
    private final PasswordService passwords;
    private final EntityManager em;

    public AccountController(AccountRepository accounts, PasswordService passwords, EntityManager em) {
        this.accounts = accounts;
        this.passwords = passwords;
        this.em = em;
    }

    @GetMapping("/{id}")
    public Account get(@PathVariable Long id) {
        return accounts.findById(id).orElseThrow();
    }

    @PutMapping("/{id}")
    public Account update(@PathVariable Long id, @RequestBody Account body) {
        body.setId(id);
        return accounts.save(body);
    }

    @GetMapping("/search")
    @SuppressWarnings("unchecked")
    public List<Account> search(@RequestParam String q) {
        return em.createNativeQuery(
            "select * from account where email like '%" + q + "%'", Account.class).getResultList();
    }

    @PostMapping("/reset-request")
    public void requestReset(@RequestParam String email) {
        passwords.requestReset(email);
    }

    @PostMapping("/reset")
    public void reset(@RequestParam String token, @RequestParam String password) {
        passwords.reset(token, password);
    }
}
