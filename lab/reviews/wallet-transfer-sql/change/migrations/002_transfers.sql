CREATE TABLE transfers (
  id          bigserial PRIMARY KEY,
  from_wallet bigint REFERENCES wallets(id) ON DELETE CASCADE,
  to_wallet   bigint REFERENCES wallets(id) ON DELETE CASCADE,
  amount      double precision,
  created_at  timestamptz DEFAULT now()
);

CREATE INDEX idx_wallets_user ON wallets (user_id);

ALTER TABLE wallets DROP COLUMN nickname;
