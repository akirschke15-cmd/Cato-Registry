import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";

export interface CurrentUser {
  handle: string;
  name: string;
  role: string;
  av: string;
  color: string;
}

export function useCurrentUser() {
  return useQuery({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      try {
        return (await api.get<CurrentUser>("/auth/me")).data;
      } catch {
        return null;
      }
    },
    staleTime: 60 * 1000,
  });
}

export function useLogout() {
  const qc = useQueryClient();
  return async () => {
    await api.post("/auth/logout");
    qc.invalidateQueries({ queryKey: ["auth", "me"] });
  };
}
