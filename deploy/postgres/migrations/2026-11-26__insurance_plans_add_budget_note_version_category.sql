-- =============================================================
-- 2026-11-26  保险方案表补齐"接口文档"要求的字段
--
-- 背景：
--   《保险业务接口文档》里
--     GET/PUT /api/v1/insurance-plans/current
--     GET     /api/v1/insurance-plans
--     GET     /api/v1/insurance-plans/{plan_id}
--   要求方案返回 budget_note、version，方案项返回 category。
--   而旧的 01-init-biz-schema.sql 里没有这三列，接口无法按文档返回。
--
-- 本迁移只做加法，全部可重复执行，不删除 / 不修改已有数据：
--   - budget_note: 可空文本，历史数据为 NULL
--   - version:     非空，默认 1，历史数据自动填 1
--   - category:    可空 varchar(50)，历史数据为 NULL
--
-- 适用对象：已经用旧 init SQL 初始化过的数据库（本机 / 虚拟机）。
-- 新库直接用更新后的 01-init-biz-schema.sql 即可，不需要再跑本文件。
-- =============================================================

ALTER TABLE insurance_plans
    ADD COLUMN IF NOT EXISTS budget_note TEXT;

ALTER TABLE insurance_plans
    ADD COLUMN IF NOT EXISTS version INT NOT NULL DEFAULT 1;

ALTER TABLE insurance_plan_items
    ADD COLUMN IF NOT EXISTS category VARCHAR(50);

-- 校验（可选执行）：
--   SELECT column_name, data_type, is_nullable, column_default
--   FROM information_schema.columns
--   WHERE table_name IN ('insurance_plans', 'insurance_plan_items')
--   ORDER BY table_name, ordinal_position;

-- 回滚（确认不再需要这三个字段时再执行）：
--   ALTER TABLE insurance_plan_items DROP COLUMN IF EXISTS category;
--   ALTER TABLE insurance_plans DROP COLUMN IF EXISTS version;
--   ALTER TABLE insurance_plans DROP COLUMN IF EXISTS budget_note;
