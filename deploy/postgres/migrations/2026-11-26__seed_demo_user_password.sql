-- 演示账号密码初始化：用户名 demo / 密码 123456（仅用于本地演示）
UPDATE users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$hkbaxCjFw6b2d3hV7sqp4A$tk6mYBgX6njMv4MAZJh0AB9qGhr/Mxa/ILsNCzTatGM',
    status = 'active',
    updated_at = CURRENT_TIMESTAMP
WHERE id = 1 AND username = 'demo';
