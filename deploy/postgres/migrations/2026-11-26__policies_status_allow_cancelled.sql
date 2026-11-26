-- 保单状态补充 'cancelled'（与《保险业务接口文档》4.4 保单状态一致）
ALTER TABLE policies DROP CONSTRAINT IF EXISTS chk_policies_status;
ALTER TABLE policies ADD CONSTRAINT chk_policies_status
    CHECK (status IN ('pending', 'active', 'expired', 'cancelled', 'terminated'));
