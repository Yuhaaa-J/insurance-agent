-- 理赔记录补充 status_message（《保险业务接口文档》10.1 要求返回状态说明）
ALTER TABLE claims ADD COLUMN IF NOT EXISTS status_message VARCHAR(200);

-- 演示数据补上状态说明，方便前端展示
UPDATE claims SET status_message = '保险公司正在审核材料，可能要求补充资料'
WHERE status = 'reviewing' AND status_message IS NULL;
UPDATE claims SET status_message = '理赔款已支付到指定账户'
WHERE status = 'paid' AND status_message IS NULL;
UPDATE claims SET status_message = '理赔申请已提交，等待受理'
WHERE status = 'submitted' AND status_message IS NULL;
UPDATE claims SET status_message = '理赔申请已通过，等待付款'
WHERE status = 'approved' AND status_message IS NULL;
UPDATE claims SET status_message = '理赔申请未通过，如有疑问请联系承保公司'
WHERE status = 'rejected' AND status_message IS NULL;

-- 演示数据补充金额/说明，便于前端展示
UPDATE claims SET amount = 800.00, description = '门诊医疗费用报销'
WHERE claim_number = 'CLM-DEMO-2026-0001' AND amount IS NULL;
UPDATE claims SET amount = 1200.00, description = '意外医疗费用报销'
WHERE claim_number = 'CLM-DEMO-2025-0002' AND amount IS NULL;
