import {
  ArrowLeftOutlined,
  DownloadOutlined,
  FileTextOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { Alert, Button, Empty, Modal, Segmented, Skeleton, Tag } from 'antd';
import { useCallback, useEffect, useState } from 'react';

import { API_BASE, getClaimGuide, listPolicies } from './api';
import { formatCategoryLabel } from './categoryLabels';
import type { AuthSession, ClaimGuide, Policy } from './types';

interface PoliciesPageProps {
  session: AuthSession;
  onBack: () => void;
}

type StatusFilter = 'active' | 'expired' | 'all';

const STATUS_META: Record<Policy['status'], { label: string; color: string }> = {
  pending: { label: '待生效', color: 'warning' },
  active: { label: '生效中', color: 'success' },
  expired: { label: '已过期', color: 'default' },
  cancelled: { label: '已取消', color: 'error' },
  terminated: { label: '已终止', color: 'error' },
};

const FILTER_OPTIONS: Array<{ label: string; value: StatusFilter }> = [
  { label: '生效中', value: 'active' },
  { label: '已过期', value: 'expired' },
  { label: '全部', value: 'all' },
];

function formatDate(value?: string | null): string {
  if (!value) return '-';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString('zh-CN');
}

export function PoliciesPage({ session, onBack }: PoliciesPageProps) {
  const [status, setStatus] = useState<StatusFilter>('active');
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const [guidePolicy, setGuidePolicy] = useState<Policy | null>(null);
  const [guide, setGuide] = useState<ClaimGuide | null>(null);
  const [guideLoading, setGuideLoading] = useState(false);
  const [guideError, setGuideError] = useState<string | null>(null);

  async function openGuide(policy: Policy) {
    setGuidePolicy(policy);
    setGuide(null);
    setGuideError(null);
    setGuideLoading(true);
    try {
      setGuide(await getClaimGuide(session.user.id, policy.id));
    } catch (reason) {
      setGuideError(reason instanceof Error ? reason.message : '理赔指引加载失败');
    } finally {
      setGuideLoading(false);
    }
  }

  function closeGuide() {
    setGuidePolicy(null);
    setGuide(null);
    setGuideError(null);
  }

  const load = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const data = await listPolicies(session.user.id, status);
        if (signal?.aborted) return;
        setPolicies(data.items ?? []);
      } catch (reason) {
        if (signal?.aborted) return;
        setError(reason instanceof Error ? reason.message : '保单加载失败');
      } finally {
        if (!signal?.aborted) setLoading(false);
      }
    },
    [session.user.id, status],
  );

  useEffect(() => {
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, reloadKey]);

  return (
    <div className="policies-page">
      <header className="advisor-header">
        <div className="brand">
          <span className="brand__mark"><SafetyCertificateOutlined /></span>
          <span><strong>安心保</strong><small>我的保单</small></span>
        </div>
        <div>
          <span>{session.user.displayName || session.user.username}</span>
          <Button icon={<ArrowLeftOutlined />} onClick={onBack}>返回商城</Button>
        </div>
      </header>

      <main className="policies-shell">
        <section className="policies-heading">
          <div>
            <h1>我的保单</h1>
            <p>方案项标记为已投保后，会自动生成这里的保单记录。</p>
          </div>
          <div className="policies-actions">
            <Segmented<StatusFilter>
              value={status}
              options={FILTER_OPTIONS}
              onChange={setStatus}
            />
            <Button
              icon={<ReloadOutlined />}
              loading={loading}
              onClick={() => setReloadKey((value) => value + 1)}
            >
              刷新
            </Button>
          </div>
        </section>

        {error ? (
          <Alert
            type="error"
            showIcon
            message="保单加载失败"
            description={error}
            action={<Button onClick={() => setReloadKey((value) => value + 1)}>重试</Button>}
          />
        ) : null}

        {loading ? (
          <div className="policies-loading">
            <Skeleton active />
            <Skeleton active />
          </div>
        ) : policies.length === 0 ? (
          <Empty
            description={
              status === 'active'
                ? '还没有生效中的保单，去"我的方案"完成投保吧'
                : '该状态下暂无保单'
            }
          />
        ) : (
          <div className="policies-list">
            {policies.map((policy) => {
              const meta = STATUS_META[policy.status] ?? STATUS_META.pending;
              return (
                <article className="policy-card" key={policy.id}>
                  <div className="policy-card__head">
                    <div>
                      <h2>{policy.product?.name ?? `产品 #${policy.product_id}`}</h2>
                      <p>
                        {formatCategoryLabel(policy.product?.category)}
                        <span className="policy-card__no">保单号 {policy.policy_number}</span>
                      </p>
                    </div>
                    <Tag color={meta.color}>{meta.label}</Tag>
                  </div>

                  <dl className="policy-card__meta">
                    <div><dt>投保人</dt><dd>{policy.holder_name || '-'}</dd></div>
                    <div><dt>被保人</dt><dd>{policy.insured_name || '-'}</dd></div>
                    <div><dt>保费</dt><dd>{policy.premium_amount ? `¥${policy.premium_amount}/年` : '-'}</dd></div>
                    <div><dt>保额</dt><dd>{policy.coverage_amount ? `¥${policy.coverage_amount}` : '-'}</dd></div>
                    <div><dt>生效日期</dt><dd>{formatDate(policy.effective_at)}</dd></div>
                    <div><dt>到期日期</dt><dd>{formatDate(policy.expires_at)}</dd></div>
                  </dl>

                  {policy.application_no ? (
                    <p className="policy-card__app">投保单号：{policy.application_no}</p>
                  ) : null}

                  <div className="policy-card__actions">
                    <Button
                      size="small"
                      icon={<FileTextOutlined />}
                      onClick={() => void openGuide(policy)}
                    >
                      理赔指引
                    </Button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </main>

      <Modal
        open={guidePolicy !== null}
        title={guide ? `理赔指引 · ${guide.product_name}` : '理赔指引'}
        onCancel={closeGuide}
        footer={[
          <Button key="close" onClick={closeGuide}>关闭</Button>,
          guide ? (
            <Button
              key="download"
              type="primary"
              icon={<DownloadOutlined />}
              href={`${API_BASE}${guide.download_uri}`}
              target="_blank"
              rel="noreferrer"
            >
              下载理赔申请表
            </Button>
          ) : null,
        ]}
        width={680}
      >
        {guideLoading ? <Skeleton active /> : null}
        {guideError ? <Alert type="error" showIcon message={guideError} /> : null}
        {guide && !guideLoading ? (
          <div className="claim-guide">
            <h4>办理步骤</h4>
            <ol className="claim-guide__steps">
              {guide.steps.map((step) => (
                <li key={step.title}>
                  <strong>{step.title}</strong>
                  <span>{step.description}</span>
                </li>
              ))}
            </ol>

            <h4>材料清单</h4>
            <ul className="claim-guide__materials">
              {guide.materials.map((material) => (
                <li key={material.name}>
                  <strong>{material.name}</strong>
                  <Tag color={material.required ? 'red' : 'default'}>
                    {material.required ? '必需' : '可选'}
                  </Tag>
                  <span>{material.remark}</span>
                </li>
              ))}
            </ul>

            <h4>注意事项</h4>
            <ul className="claim-guide__notes">
              {guide.notes.map((note) => <li key={note}>{note}</li>)}
            </ul>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
