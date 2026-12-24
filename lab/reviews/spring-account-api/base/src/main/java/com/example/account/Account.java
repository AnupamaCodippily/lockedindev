package com.example.account;

import jakarta.persistence.*;

@Entity
public class Account {
    @Id @GeneratedValue Long id;
    String email;
    String displayName;
    String role = "USER";
    String passwordHash;
    String resetToken;

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getEmail() { return email; }
    public void setEmail(String v) { this.email = v; }
    public String getDisplayName() { return displayName; }
    public void setDisplayName(String v) { this.displayName = v; }
    public String getRole() { return role; }
    public void setRole(String v) { this.role = v; }
    public String getPasswordHash() { return passwordHash; }
    public void setPasswordHash(String v) { this.passwordHash = v; }
    public String getResetToken() { return resetToken; }
    public void setResetToken(String v) { this.resetToken = v; }
}
