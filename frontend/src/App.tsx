import { useEffect, useState } from 'react';

import { AdvisorPage } from './AdvisorPage';
import { ApplicationPage } from './ApplicationPage';
import { logout as apiLogout } from './api';
import { clearSession, readSession, saveSession } from './auth';
import { HomePage } from './HomePage';
import { PlansPage } from './PlansPage';
import { PoliciesPage } from './PoliciesPage';
import { ClaimsPage } from './ClaimsPage';
import type { AuthSession } from './types';

function navigate(path: string) {
  window.history.pushState({}, '', path);
  window.dispatchEvent(new PopStateEvent('popstate'));
}

function applyPath(target: { productId: string; planId: string; itemId: string }) {
  const params = new URLSearchParams({
    product_id: target.productId,
    plan_id: target.planId,
    item_id: target.itemId,
  });
  return `/apply?${params.toString()}`;
}

export default function App() {
  const [path, setPath] = useState(window.location.pathname);
  const [session, setSession] = useState<AuthSession | null>(() => readSession());

  useEffect(() => {
    const updatePath = () => setPath(window.location.pathname);
    window.addEventListener('popstate', updatePath);
    return () => window.removeEventListener('popstate', updatePath);
  }, []);

  function authenticated(nextSession: AuthSession) {
    saveSession(nextSession);
    setSession(nextSession);
  }

  function logout() {
    void apiLogout();
    clearSession();
    setSession(null);
    if (path === '/advisor' || path === '/apply' || path === '/plans') navigate('/');
  }

  function sessionExpired() {
    clearSession();
    setSession(null);
    navigate('/');
  }

  if (path === '/advisor' && session) {
    return (
      <AdvisorPage
        session={session}
        onBack={() => navigate('/')}
        onSessionExpired={sessionExpired}
        onApplyProduct={(target) => navigate(applyPath(target))}
      />
    );
  }

  if (path === '/apply' && session) {
    return (
      <ApplicationPage
        session={session}
        onBack={() => navigate('/advisor')}
        onSessionExpired={sessionExpired}
      />
    );
  }

  if (path === '/plans' && session) {
    return (
      <PlansPage
        session={session}
        onBack={() => navigate('/')}
        onApplyProduct={(target) => navigate(applyPath(target))}
      />
    );
  }

  if (path === '/policies' && session) {
    return (
      <PoliciesPage
        session={session}
        onBack={() => navigate('/')}
      />
    );
  }

  if (path === '/claims' && session) {
    return (
      <ClaimsPage
        session={session}
        onBack={() => navigate('/')}
      />
    );
  }

  return (
    <HomePage
      session={session}
      initialAuthOpen={
        path === '/advisor' ||
        path === '/apply' ||
        path === '/plans' ||
        path === '/policies' ||
        path === '/claims'
      }
      onAuthenticated={authenticated}
      onLogout={logout}
      onConsult={() => navigate('/advisor')}
      onPlans={() => navigate('/plans')}
      onPolicies={() => navigate('/policies')}
      onClaims={() => navigate('/claims')}
    />
  );
}
