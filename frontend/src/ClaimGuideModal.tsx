import { DownloadOutlined } from '@ant-design/icons';
import { Alert, Button, Modal, Skeleton, Tag } from 'antd';
import { useEffect, useState } from 'react';

import { API_BASE, getClaimGuide } from './api';
import type { ClaimGuide } from './types';

interface ClaimGuideModalProps {
  open: boolean;
  policyId: string | null;
  userId: number;
  onClose: () => void;
}

export function ClaimGuideModal({ open, policyId, userId, onClose }: ClaimGuideModalProps) {
  const [guide, setGuide] = useState<ClaimGuide | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !policyId) return;

    let ignore = false;
    setLoading(true);
    setGuide(null);
    setError(null);

    getClaimGuide(userId, policyId)
      .then((data) => {
        if (!ignore) setGuide(data);
      })
      .catch((reason) => {
        if (!ignore) {
          setError(reason instanceof Error ? reason.message : '理赔指引加载失败');
        }
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [open, policyId, userId]);

  return (
    <Modal
      open={open}
      title={guide ? `理赔指引 · ${guide.product_name}` : '理赔指引'}
      onCancel={onClose}
      footer={[
        <Button key="close" onClick={onClose}>关闭</Button>,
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
      {loading ? <Skeleton active /> : null}
      {error ? <Alert type="error" showIcon message={error} /> : null}
      {guide && !loading ? (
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
  );
}
