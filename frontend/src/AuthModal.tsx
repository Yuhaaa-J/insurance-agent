import { LockOutlined, MailOutlined, UserOutlined } from '@ant-design/icons';
import { Alert, Button, Form, Input, Modal, Segmented } from 'antd';
import { useState } from 'react';

import { login, register } from './api';
import type { AuthSession } from './types';

interface AuthModalProps {
  open: boolean;
  onCancel: () => void;
  onSuccess: (session: AuthSession) => void;
}

interface AuthFormValues {
  username: string;
  password: string;
  email?: string;
}

type AuthMode = 'login' | 'register';

export function AuthModal({
  open,
  onCancel,
  onSuccess,
}: AuthModalProps) {
  const [mode, setMode] = useState<AuthMode>('login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(values: AuthFormValues) {
    setLoading(true);
    setError(null);
    try {
      const session =
        mode === 'login'
          ? await login(values.username.trim(), values.password)
          : await register(
              values.username.trim(),
              (values.email ?? '').trim(),
              values.password,
            );
      onSuccess(session);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  }

  function switchMode(next: AuthMode) {
    setMode(next);
    setError(null);
  }

  return (
    <Modal
      open={open}
      title={null}
      footer={null}
      width={420}
      onCancel={onCancel}
      destroyOnHidden
      centered
    >
      <div className="auth-modal__header">
        <h2>欢迎来到安心保</h2>
        <p>登录后可使用智能顾问、查看保险方案并完成投保</p>
      </div>

      <Segmented<AuthMode>
        block
        value={mode}
        options={[
          { label: '登录', value: 'login' },
          { label: '注册', value: 'register' },
        ]}
        onChange={switchMode}
      />

      {error ? (
        <Alert
          style={{ marginTop: 12 }}
          type="error"
          showIcon
          message={error}
        />
      ) : null}

      <Form<AuthFormValues>
        layout="vertical"
        initialValues={{ username: 'demo', password: '123456' }}
        onFinish={submit}
        requiredMark={false}
        style={{ marginTop: 12 }}
      >
        <Form.Item
          label={mode === 'login' ? '用户名或邮箱' : '用户名'}
          name="username"
          rules={[{ required: true, message: '请输入用户名' }]}
        >
          <Input prefix={<UserOutlined />} size="large" placeholder="demo" />
        </Form.Item>

        {mode === 'register' ? (
          <Form.Item
            label="邮箱"
            name="email"
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '邮箱格式不正确' },
            ]}
          >
            <Input prefix={<MailOutlined />} size="large" placeholder="you@example.com" />
          </Form.Item>
        ) : null}

        <Form.Item
          label="密码"
          name="password"
          rules={[{ required: true, min: 6, message: '密码至少需要 6 位' }]}
        >
          <Input.Password prefix={<LockOutlined />} size="large" placeholder="至少 6 位" />
        </Form.Item>

        <Button
          className="auth-submit"
          type="primary"
          htmlType="submit"
          block
          loading={loading}
        >
          {mode === 'login' ? '登录' : '注册并登录'}
        </Button>
      </Form>

      <p className="auth-modal__hint">
        演示账号：<code>demo</code> / <code>123456</code>，也可以直接注册新账号。
      </p>
    </Modal>
  );
}
