import { createContext, useCallback, useEffect, useMemo, useState } from "react";

import * as authApi from "../services/authApi";
import { setSessionExpiredHandler } from "../services/api";
import { clearSession, readSession, writeSession } from "../utils/storage";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => readSession());
  const [initialising, setInitialising] = useState(Boolean(readSession().accessToken));
  const [sessionMessage, setSessionMessage] = useState("");

  const signOutLocally = useCallback((message = "") => {
    clearSession();
    setSession({ accessToken: null, refreshToken: null, user: null });
    setSessionMessage(message);
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => signOutLocally("Your session expired. Please sign in again."));
    return () => setSessionExpiredHandler(null);
  }, [signOutLocally]);

  useEffect(() => {
    let active = true;

    async function hydrate() {
      if (!session.accessToken) {
        setInitialising(false);
        return;
      }
      try {
        const user = await authApi.fetchCurrentUser();
        if (!active) return;
        writeSession({ user });
        setSession((current) => ({ ...current, user }));
      } catch {
        if (active) signOutLocally();
      } finally {
        if (active) setInitialising(false);
      }
    }

    hydrate();
    return () => {
      active = false;
    };
  }, []);

  const signIn = useCallback(async (credentials) => {
    const data = await authApi.login(credentials);
    const nextSession = {
      accessToken: data.tokens.access_token,
      refreshToken: data.tokens.refresh_token,
      user: data.user,
    };
    writeSession(nextSession);
    setSession(nextSession);
    setSessionMessage("");
    return data.user;
  }, []);

  const signUp = useCallback(async (payload) => authApi.register(payload), []);

  const signOut = useCallback(async () => {
    const { refreshToken } = readSession();
    try {
      if (refreshToken) await authApi.logout(refreshToken);
    } catch {
      setSessionMessage("");
    }
    signOutLocally();
  }, [signOutLocally]);

  const value = useMemo(
    () => ({
      user: session.user,
      isAuthenticated: Boolean(session.accessToken && session.user),
      initialising,
      sessionMessage,
      clearSessionMessage: () => setSessionMessage(""),
      signIn,
      signUp,
      signOut,
    }),
    [session, initialising, sessionMessage, signIn, signUp, signOut],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
