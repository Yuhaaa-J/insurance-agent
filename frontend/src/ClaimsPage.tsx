import {
  ArrowLeftOutlined,
  DownloadOutlined,
  FileTextOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { Alert, Button, Empty, Modal, Select, Skeleton, Tag } from 'antd';
import { useCallback, useEffect, useState } from 'react';

import { API_BASE, getClaim, listClaims } from './api';
import { ClaimGuideModal } from './ClaimGuideModal';
import type { AuthSession, Claim, ClaimStatus, ClaimType } from './types';

interface ClaimsPageProps {
  session: AuthSession;
  onBack: () => void;
}

type StatusFilter = ClaimStatus | 'all';

const STATUS_META: Record<ClaimStatus, { label: string; color: string }> = {
  submitted: { label: '已提交', color: 'default' },
  reviewing: { label: '审核中', color: 'processing' },
  approved: { label: '已通过', color: 'success' },
  rejected: { label: '已拒赔', color: 'error' },
  paid: { label: '已支付', color: 'green' },
};

const TYPE_LABELS: Record<ClaimType, string> = {
  medical: '医疗险',
  accident: '意外险',
  critical_illness: '重疾险',
  life: '寿险',
};

const STATUS_OPTIONS: Array<{ label: string; value: StatusFilter }> = [
  { label: '全部状态', value: 'all' },
  { label: '已提交', value: 'submitted' },
  { label: '审核中', value: 'reviewing' },
  { label: '已通过', value: 'approved' },
  { label: '已拒赔', value: 'rejected' },
  { label: '已支付', value: 'paid' },
];

function formatDate(value?: string | null): string {
  if (!value) return '-';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString('zh-CN');
}

export function ClaimsPage({ session, onBack }: ClaimsPageProps) {
  const [status, setStatus] = useState<StatusFilter>('all');
  const [claims, setClaims] = useState<Claim[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const [detail, setDetail] = useState<Claim | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [guidePolicyId, setGuidePolicyId] = useState<string | null>(null);

  const load = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      try {
        const data = await listClaims(session.user.id, { status });
        if (signal?.aborted) return;
        setClaims(data.items ?? []);
      } catch (reason) {
        if (signal?.aborted) return;
        setError(reason instanceof Error ? reason.message : '理赔记录加载失败');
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

  async function openDetail(claim: Claim) {
    setDetail(claim);
    setDetailError(null);
    setDetailLoading(true);
    try {
      setDetail(await getClaim(session.user.id, claim.id));
    } catch (reason) {
      setDetailError(reason instanceof Error ? reason.message : '理赔详情加载失败');
    } finally {
      setDetailLoading(false);
    }
  }

  return (
    <div className="claims-page">
      <header className="advisor-header">
        <div className="brand">
          <span className="brand__mark"><SafetyCertificateOutlined /></span>
          <span><strong>安心保</strong><small>理赔记录</small></span>
        </div>
        <div>
          <span>{session.user.displayName || session.user.username}</span>
          <Button icon={<ArrowLeftOutlined />} onClick={onBack}>返回商城</Button>
        </div>
      </header>

      <main className="claims-shell">
        <section className="claims-heading">
          <div>
            <h1>理赔记录</h1>
            <p>查看理赔进度；可下载理赔申请表，或按保单查看理赔指引。</p>
          </div>
          <div className="claims-actions">
            <Select<StatusFilter>
              value={status}
              options={STATUS_OPTIONS}
              onChange={setStatus}
              style={{ width: 140 }}
            />
            <Button
              icon={<DownloadOutlined />}
              href={`${API_BASE}/claim-guides/application-form`}
              target="_blank"
              rel="noreferrer"
            >
              下载申请表
            </Button>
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
            message="理赔记录加载失败"
            description={error}
            action={<Button onClick={() => setReloadKey((value) => value + 1)}>重试</Button>}
          />
        ) : null}

        {loading ? (
          <div className="claims-loading">
            <Skeleton active />
            <Skeleton active />
          </div>
        ) : claims.length === 0 ? (
          <Empty description="暂无理赔记录" />
        ) : (
          <div className="claims-list">
            {claims.map((claim) => {
              const meta = STATUS_META[claim.status] ?? STATUS_META.submitted;
              return (
                <article className="claim-card" key={claim.id}>
                  <div className="claim-card__head">
                    <div>
                      <h2>{claim.claim_number || `理赔 #${claim.id.slice(0, 8)}`}</h2>
                      <p>
                        {TYPE_LABELS[claim.claim_type] ?? claim.claim_type}
                        {claim.policy ? ` · 保单 ${claim.policy.policy_number}` : ''}
                      </p>
                    </div>
                    <Tag color={meta.color}>{meta.label}</Tag>
                  </div>

                  <dl className="claim-card__meta">
                    <div><dt>理赔金额</dt><dd>{claim.amount ? `¥${claim.amount}` : '-'}</dd></div>
                    <div><dt>提交时间</dt><dd>{formatDate(claim.submitted_at)}</dd></div>
                    <div><dt>更新时间</dt><dd>{formatDate(claim.updated_at)}</dd></div>
                  </dl>

                  {claim.status_message ? (
                    <p className="claim-card__message">{claim.status_message}</p>
                  ) : null}

                  <div className="claim-card__actions">
                    <Button size="small" icon={<FileTextOutlined />} onClick={() => void openDetail(claim)}>
                      查看详情
                    </Button>
                    {claim.policy_id ? (
                      <Button
                        size="small"
                        icon={<SafetyCertificateOutlined />}
                        onClick={() => setGuidePolicyId(claim.policy_id ?? null)}
                      >
                        理赔指引
                      </Button>
                    ) : null}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </main>

      <Modal
        open={detail !== null}
        title="理赔详情"
        footer={<Button onClick={() => setDetail(null)}>关闭</Button>}
        onCancel={() => setDetail(null)}
        width={620}
      >
        {detailLoading ? <Skeleton active /> : null}
        {detailError ? <Alert type="error" showIcon message={detailError} /> : null}
        {detail && !detailLoading ? (
          <div className="claim-detail">
            <dl>
              <div><dt>理赔编号</dt><dd>{detail.claim_number || '-'}</dd></div>
              <div><dt>理赔类型</dt><dd>{TYPE_LABELS[detail.claim_type] ?? detail.claim_type}</dd></div>
              <div><dt>状态</dt><dd>{STATUS_META[detail.status]?.label ?? detail.status}</dd></div>
              <div><dt>理赔金额</dt><dd>{detail.amount ? `¥${detail.amount}` : '-'}</dd></div>
              <div><dt>关联保单</dt><dd>{detail.policy?.policy_number ?? '-'}</dd></div>
              <div><dt>提交时间</dt><dd>{formatDate(detail.submitted_at)}</dd></div>
            </dl>
            {detail.status_message ? <Alert type="info" showIcon message={detail.status_message} /> : null}
            {detail.description ? (
              <>
                <h4>案件说明</h4>
                <p>{detail.description}</p>
              </>
            ) : null}
          </div>
        ) : null}
      </Modal>

      <ClaimGuideModal
        open={guidePolicyId !== null}
        policyId={guidePolicyId}
        userId={session.user.id}
        onClose={() => setGuidePolicyId(null)}
      />
    </div>
  );
}
