CREATE TABLE wallets (
  id       bigserial PRIMARY KEY,
  user_id  bigint NOT NULL,
  nickname text,
  balance  double precision NOT NULL DEFAULT 0
);
