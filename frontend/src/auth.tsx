import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { api, session, type User } from "./api";
import { loadAccess } from "./workarounds";

type Auth = {
  status: "signed-out" | "loading" | "error" | "ready";
  me?: User;
  isSuperAdmin: boolean;
  expired: boolean;
  can: (key: string) => boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => void;
  retry: () => void;
};

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState(session.get);
  const [expired, setExpired] = useState(false);

  const end = useCallback(
    (wasExpired: boolean) => {
      session.clear();
      setToken(null);
      setExpired(wasExpired);
      queryClient.clear();
    },
    [queryClient],
  );

  useEffect(() => session.onExpired(() => end(true)), [end]);

  const identity = useQuery({
    queryKey: ["identity", token],
    enabled: token !== null,
    queryFn: async () => {
      const me = await api.me();
      return { me, access: await loadAccess(me) };
    },
  });

  const access = identity.data?.access;
  const value: Auth = {
    status: !token
      ? "signed-out"
      : identity.data
        ? "ready"
        : identity.isError
          ? "error"
          : "loading",
    me: identity.data?.me,
    isSuperAdmin: access?.isSuperAdmin ?? false,
    expired,
    can: (key) => !!access && (access.isSuperAdmin || access.keys.includes(key)),
    signIn: async (user_email, password) => {
      const { access_token } = await api.login({ user_email, password });
      queryClient.clear();
      session.set(access_token);
      setExpired(false);
      setToken(access_token);
    },
    signOut: () => end(false),
    retry: () => void identity.refetch(),
  };

  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside AuthProvider");
  return auth;
}
