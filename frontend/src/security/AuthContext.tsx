import { createContext, useContext } from "react";

interface AuthUser {
  id: number;
  username: string;
  role: "administrator" | "doctor" | "researcher";
  active: boolean;
}

export const AuthContext =
  createContext<AuthUser | null>(null);

export function useAuthUser() {
  return useContext(AuthContext);
}
