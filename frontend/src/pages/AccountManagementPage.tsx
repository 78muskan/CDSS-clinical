import { Navigate } from "react-router-dom";

import AccountManagement from "../portals/AccountManagement";
import { useAuthUser } from "../security/AuthContext";
import { api } from "../services/api";

export default function AccountManagementPage() {

  const user = useAuthUser();

  if (
    !user ||
    !user.active ||
    user.role !== "administrator"
  ) {
    return <Navigate to="/" replace />;
  }

  return (
    <div className="space-y-6">

      <AccountManagement
        loadAccounts={async () => {
          const response = await api.get("/auth/users");
          return response.data;
        }}
        updateAccount={async (id, active) => {
          await api.patch(
            `/auth/users/${id}`,
            { active }
          );
        }}
      />

    </div>
  );
}
