/**
 * AuthShell — account chip in the global topbar (Epic #919 A5).
 *
 * Reads the ID token from sessionStorage on mount (client-only; renders nothing
 * on SSR). Shows "Sign in" when logged out and an avatar chip when logged in.
 * The logout route clears the local session and ends the Hosted UI session.
 * The header loads this component only when the public Cognito settings are present.
 */
import { useEffect, useState } from "react";
import { type AuthUser, currentUser } from "@watermark/viz/auth";

interface Props {
  /** Base URL path to /account/login (base-aware). */
  loginHref: string;
  accountHref: string;
}

export default function AuthShell({ loginHref, accountHref }: Props): JSX.Element | null {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setUser(currentUser());
    setReady(true);
  }, []);

  // Nothing on SSR or while hydrating — avoids a flash of wrong state.
  if (!ready) return null;

  if (!user) {
    return (
      <a className="account-chip account-chip--out" href={loginHref} aria-label="Sign in">
        <svg
          viewBox="0 0 24 24"
          width="15"
          height="15"
          fill="none"
          stroke="currentColor"
          strokeWidth={1.7}
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="8" r="3.6" />
          <path d="M5.5 20 a6.5 6.5 0 0 1 13 0" />
        </svg>
        <span className="account-chip-label">Sign in</span>
      </a>
    );
  }

  const initial = user.email.charAt(0).toUpperCase();

  return (
    <a
      className="account-chip account-chip--in"
      href={accountHref}
      aria-label={`Account for ${user.email}`}
      title="Your account"
    >
      <span className="account-chip-avatar" aria-hidden="true">
        {initial}
      </span>
      <span className="account-chip-label">Account</span>
    </a>
  );
}
