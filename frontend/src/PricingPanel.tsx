import { CalculatorOutlined } from '@ant-design/icons';
import { Alert, Button, Input, InputNumber, Select, Skeleton, Tag } from 'antd';
import { useEffect, useState } from 'react';

import { calculatePremium, getPricingSchema } from './api';
import type {
  PremiumQuote,
  PricingAnswers,
  PricingField,
  PricingOption,
  PricingSchema,
  Product,
} from './types';

interface PricingPanelProps {
  product: Product;
}

function toOptions(options: PricingOption[] | undefined) {
  return (options ?? []).map((option) =>
    typeof option === 'object'
      ? { label: option.label, value: option.value }
      : { label: String(option), value: option },
  );
}

export function PricingPanel({ product }: PricingPanelProps) {
  const [schema, setSchema] = useState<PricingSchema | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [answers, setAnswers] = useState<PricingAnswers>({});
  const [calculating, setCalculating] = useState(false);
  const [quote, setQuote] = useState<PremiumQuote | null>(null);

  useEffect(() => {
    let ignore = false;
    setLoading(true);
    setError(null);
    setQuote(null);
    setAnswers({});

    getPricingSchema(product.id)
      .then((data) => {
        if (!ignore) setSchema(data);
      })
      .catch((reason) => {
        if (ignore) return;
        setSchema(null);
        setError(reason instanceof Error ? reason.message : '试算模板加载失败');
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [product.id]);

  function update(key: string, value: string | number | null) {
    setAnswers((current) => ({ ...current, [key]: value }));
  }

  function validate(): string | null {
    if (!schema) return '试算模板未加载';
    const missing = schema.schema.fields
      .filter(
        (field) =>
          field.required &&
          (answers[field.key] === undefined ||
            answers[field.key] === null ||
            answers[field.key] === ''),
      )
      .map((field) => field.label);
    return missing.length ? `请填写：${missing.join('、')}` : null;
  }

  async function calculate() {
    if (!schema) return;
    const problem = validate();
    if (problem) {
      setError(problem);
      return;
    }

    setCalculating(true);
    setError(null);
    try {
      setQuote(await calculatePremium(product.id, answers));
    } catch (reason) {
      setQuote(null);
      setError(reason instanceof Error ? reason.message : '试算失败，请稍后重试');
    } finally {
      setCalculating(false);
    }
  }

  function renderField(field: PricingField) {
    const options = field.type === 'plan_select' ? schema?.schema.plan_options : field.options;
    const optionList = toOptions(options);

    if (
      field.type === 'plan_select' ||
      field.type === 'select' ||
      (field.type === 'money' && optionList.length > 0)
    ) {
      return (
        <Select
          value={(answers[field.key] as string | number | undefined) ?? undefined}
          options={optionList}
          placeholder={`请选择${field.label}`}
          onChange={(value) => update(field.key, value)}
          allowClear
        />
      );
    }

    if (field.type === 'integer' || field.type === 'number' || field.type === 'money') {
      return (
        <InputNumber
          value={(answers[field.key] as number | undefined) ?? undefined}
          min={field.min}
          max={field.max}
          placeholder={`请输入${field.label}`}
          onChange={(value) => update(field.key, value ?? null)}
          style={{ width: '100%' }}
        />
      );
    }

    return (
      <Input
        value={(answers[field.key] as string | undefined) ?? ''}
        placeholder={`请输入${field.label}`}
        onChange={(event) => update(field.key, event.target.value)}
      />
    );
  }

  if (loading) {
    return (
      <div className="pricing-panel">
        <Skeleton active paragraph={{ rows: 3 }} />
      </div>
    );
  }

  if (!schema) {
    return (
      <div className="pricing-panel">
        <Alert
          type="info"
          showIcon
          message="该产品暂不支持在线试算"
          description={error ?? undefined}
        />
      </div>
    );
  }

  return (
    <div className="pricing-panel">
      <div className="pricing-panel__head">
        <div>
          <h4><CalculatorOutlined /> 保费试算</h4>
          <p>{schema.schema.title ?? product.name} · 模板版本 {schema.schema_version}</p>
        </div>
        <Tag color="blue">mock 试算</Tag>
      </div>

      <div className="pricing-fields">
        {schema.schema.fields.map((field) => (
          <label className="pricing-field" key={field.key}>
            <span>
              {field.label}
              {field.required ? <em>*</em> : null}
            </span>
            {renderField(field)}
          </label>
        ))}
      </div>

      <div className="pricing-actions">
        <Button
          type="primary"
          icon={<CalculatorOutlined />}
          loading={calculating}
          onClick={() => void calculate()}
        >
          计算保费
        </Button>
        {quote ? (
          <Button
            onClick={() => {
              setQuote(null);
              setError(null);
            }}
          >
            重新填写
          </Button>
        ) : null}
      </div>

      {error ? <Alert type="error" showIcon message={error} /> : null}

      {quote ? (
        <div className="pricing-result">
          <div className="pricing-result__amount">
            <span>年缴保费</span>
            <strong>¥{quote.annual_premium}</strong>
            <Tag color="green">{quote.pricing_mode}</Tag>
          </div>
          <dl>
            <div><dt>保障计划</dt><dd>{quote.plan_code}</dd></div>
            <div><dt>缴费频率</dt><dd>{quote.payment_frequency}</dd></div>
            <div><dt>报价编号</dt><dd>{quote.quote_id.slice(0, 8)}</dd></div>
            <div><dt>有效期至</dt><dd>{new Date(quote.expires_at).toLocaleString('zh-CN')}</dd></div>
          </dl>
          <ul className="pricing-result__warnings">
            {quote.warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}
