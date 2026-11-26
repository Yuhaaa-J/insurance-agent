import {
  ArrowLeftOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
  ShoppingCartOutlined,
} from '@ant-design/icons';
import { Alert, Button, Empty, Skeleton, Tag } from 'antd';
import { useCallback, useEffect, useState } from 'react';

import { listInsurancePlans } from './api';
import { formatCategoryLabel } from './categoryLabels';
import type { AuthSession, InsurancePlan, InsurancePlanItem } from './types';

interface PlansPageProps {
  session: AuthSession;
  onBack: () => void;
  onApplyProduct: (target: { productId: string; planId: string; itemId: string }) => void;
}

const PLAN_STATUS: Record<InsurancePlan['status'], { label: string; color: string }> = {
  uninsured: { label: '未投保', color: 'default' },
  applying: { label: '部分已投保', color: 'processing' },
  insured: { label: '已全部投保', color: 'success' },
};

const ITEM_STATUS: Record<InsurancePlanItem['status'], { label: string; color: string }> = {
  uninsured: { label: '未投保', color: 'default' },
  insured: { label: '已投保', color: 'success' },
};

export function PlansPage({ session, onBack, onApplyProduct }: PlansPageProps) {
  const [plans, setPlans] = useState<InsurancePlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await listInsurancePlans(session.user.id);
      if (signal?.aborted) return;
      setPlans(data.items ?? []);
    } catch (reason) {
      if (signal?.aborted) return;
      setError(reason instanceof Error ? reason.message : '方案加载失败');
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [session.user.id]);

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  function applyItem(plan: InsurancePlan, item: InsurancePlanItem) {
    if (item.status === 'insured') return;
    onApplyProduct({
      productId: String(item.product_id),
      planId: plan.id,
      itemId: item.id,
    });
  }

  return (
    <div className="plans-page">
      <header className="advisor-header">
        <div className="brand">
          <span className="brand__mark"><SafetyCertificateOutlined /></span>
          <span><strong>安心保</strong><small>我的方案</small></span>
        </div>
        <div>
          <span>{session.user.displayName || session.user.username}</span>
          <Button icon={<ArrowLeftOutlined />} onClick={onBack}>返回商城</Button>
        </div>
      </header>

      <main className="plans-shell">
        <section className="plans-heading">
          <div>
            <h1>我的保险方案</h1>
            <p>顾问保存的方案会出现在这里，点"去投保"可继续完成投保。</p>
          </div>
          <Button
            icon={<ReloadOutlined />}
            onClick={() => setReloadKey((value) => value + 1)}
            loading={loading}
          >
            刷新
          </Button>
        </section>

        {error ? (
          <Alert
            type="error"
            showIcon
            message="方案加载失败"
            description={error}
            action={<Button onClick={() => setReloadKey((value) => value + 1)}>重试</Button>}
          />
        ) : null}

        {loading ? (
          <div className="plans-loading">
            <Skeleton active />
            <Skeleton active />
          </div>
        ) : plans.length === 0 ? (
          <Empty description="还没有保存过保险方案，去智能顾问那里聊聊吧" />
        ) : (
          <div className="plans-list">
            {plans.map((plan) => {
              const status = PLAN_STATUS[plan.status] ?? PLAN_STATUS.uninsured;
              return (
                <article className="plan-card" key={plan.id}>
                  <div className="plan-card__head">
                    <div>
                      <h2>{plan.plan_name}</h2>
                      <p>
                        {plan.summary || '暂无摘要'}
                        <span className="plan-card__meta">
                          v{plan.version}
                          {plan.annual_premium_budget ? ` · 年缴约 ¥${plan.annual_premium_budget}` : ''}
                        </span>
                      </p>
                    </div>
                    <Tag color={status.color}>{status.label}</Tag>
                  </div>

                  {plan.budget_note ? (
                    <p className="plan-card__note">预算说明：{plan.budget_note}</p>
                  ) : null}

                  <div className="plan-items">
                    {plan.items.length === 0 ? (
                      <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="方案里还没有产品" />
                    ) : (
                      plan.items.map((item) => {
                        const itemStatus = ITEM_STATUS[item.status] ?? ITEM_STATUS.uninsured;
                        const name = item.product?.name ?? `产品 #${item.product_id}`;
                        const category = formatCategoryLabel(item.category ?? item.product?.category);
                        return (
                          <div className="plan-item" key={item.id}>
                            <div className="plan-item__main">
                              <strong>{name}</strong>
                              <span>{category}</span>
                              {item.annual_premium_budget ? (
                                <span>年缴约 ¥{item.annual_premium_budget}</span>
                              ) : null}
                            </div>
                            <div className="plan-item__side">
                              <Tag color={itemStatus.color}>{itemStatus.label}</Tag>
                              <Button
                                size="small"
                                type={item.status === 'uninsured' ? 'primary' : 'default'}
                                icon={<ShoppingCartOutlined />}
                                disabled={item.status === 'insured'}
                                onClick={() => applyItem(plan, item)}
                              >
                                {item.status === 'insured' ? '已投保' : '去投保'}
                              </Button>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </main>
    </div>
  );
}
