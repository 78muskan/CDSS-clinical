import { useEffect, useState } from "react";

import {
  Users,
  Stethoscope,
  ShieldCheck,
  Clock,
  RefreshCw
} from "lucide-react";

interface Account {
  id: number;
  username: string;
  role: "administrator" | "doctor" | "researcher";
  active: boolean;
}

interface Props {
  loadAccounts: () => Promise<Account[]>;
  updateAccount: (
    id: number,
    active: boolean
  ) => Promise<void>;
}

export default function AccountManagement({
  loadAccounts,
  updateAccount
}: Props) {

  const [users, setUsers] = useState<Account[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [filter, setFilter] = useState("all");

  async function refresh() {

    setLoading(true);
    setError("");

    try {
      setUsers(await loadAccounts());
    } catch {
      setError("Unable to load accounts.");
    } finally {
      setLoading(false);
    }

  }

  useEffect(() => {
    void refresh();
  }, []);

  async function changeStatus(account: Account) {

    const active = !account.active;

    if (!window.confirm(
      `${active ? "Activate" : "Deactivate"} ${account.username}?`
    )) {
      return;
    }

    setBusy(account.id);
    setError("");
    setMessage("");

    try {

      await updateAccount(account.id, active);

      setMessage(
        active
          ? "Account activated successfully."
          : "Account deactivated successfully."
      );

      await refresh();

    } catch {

      setError("Unable to update account status.");

    } finally {

      setBusy(null);

    }

  }

  const doctors = users.filter(
    user => user.role === "doctor"
  );

  const inactive = users.filter(
    user => !user.active
  );

  const active = users.filter(
    user => user.active
  );

  const filtered = users.filter(user => {

    if (filter === "doctors") {
      return user.role === "doctor";
    }

    if (filter === "inactive") {
      return !user.active;
    }

    if (filter === "active") {
      return user.active;
    }

    return true;

  });

  const cards = [
    {
      label: "Total accounts",
      count: users.length,
      icon: Users
    },
    {
      label: "Doctors",
      count: doctors.length,
      icon: Stethoscope
    },
    {
      label: "Active accounts",
      count: active.length,
      icon: ShieldCheck
    },
    {
      label: "Inactive accounts",
      count: inactive.length,
      icon: Clock
    }
  ];

  return (

    <section className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <h2 className="text-2xl font-bold">
            Account Management
          </h2>

          <p className="text-sm opacity-70">
            Review and manage authorized system accounts.
          </p>

        </div>

        <button
          type="button"
          onClick={() => void refresh()}
          disabled={loading || busy !== null}
          className="flex items-center gap-2 rounded-xl border border-slate-500/30 px-4 py-2"
        >

          <RefreshCw size={16} />

          Refresh

        </button>

      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">

        {cards.map(card => (

          <div
            key={card.label}
            className="rounded-2xl border border-slate-500/20 p-5"
          >

            <card.icon
              size={22}
              className="mb-4 text-teal-500"
            />

            <p className="text-sm opacity-70">
              {card.label}
            </p>

            <p className="mt-2 text-3xl font-bold">
              {loading ? "-" : card.count}
            </p>

          </div>

        ))}

      </div>

      <div className="flex flex-wrap gap-2">

        {[
          ["all", "All accounts"],
          ["doctors", "Doctors"],
          ["active", "Active"],
          ["inactive", "Pending / Inactive"]
        ].map(([value, label]) => (

          <button
            key={value}
            type="button"
            onClick={() => setFilter(value)}
            className={
              "rounded-xl px-4 py-2 text-sm " +
              (
                filter === value
                  ? "bg-teal-700 text-white"
                  : "border border-slate-500/30"
              )
            }
          >

            {label}

          </button>

        ))}

      </div>

      {error && (
        <p role="alert" className="text-sm text-red-500">
          {error}
        </p>
      )}

      {message && (
        <p role="status" className="text-sm text-teal-500">
          {message}
        </p>
      )}

      <div className="overflow-x-auto rounded-2xl border border-slate-500/20">

        <table className="w-full text-left text-sm">

          <thead className="border-b border-slate-500/20">

            <tr>
              <th className="p-4">Username</th>
              <th className="p-4">Role</th>
              <th className="p-4">Status</th>
              <th className="p-4">Action</th>
            </tr>

          </thead>

          <tbody>

            {loading ? (

              <tr>
                <td colSpan={4} className="p-8 text-center">
                  Loading accounts...
                </td>
              </tr>

            ) : filtered.length === 0 ? (

              <tr>
                <td colSpan={4} className="p-8 text-center">
                  No matching accounts.
                </td>
              </tr>

            ) : filtered.map(account => (

              <tr
                key={account.id}
                className="border-b border-slate-500/10"
              >

                <td className="p-4 font-medium">
                  {account.username}
                </td>

                <td className="p-4 capitalize">
                  {account.role}
                </td>

                <td className="p-4">

                  <span className={
                    account.active
                      ? "text-teal-500"
                      : "text-amber-500"
                  }>

                    {account.active
                      ? "Active"
                      : "Pending / Inactive"}

                  </span>

                </td>

                <td className="p-4">

                  {account.role === "administrator" ? (

                    <span className="text-xs opacity-60">
                      Protected
                    </span>

                  ) : (

                    <button
                      type="button"
                      disabled={busy !== null}
                      onClick={() => void changeStatus(account)}
                      className={
                        "rounded-lg px-3 py-2 text-xs text-white disabled:opacity-50 " +
                        (
                          account.active
                            ? "bg-red-700"
                            : "bg-teal-700"
                        )
                      }
                    >

                      {busy === account.id
                        ? "Updating..."
                        : account.active
                          ? "Deactivate"
                          : "Activate"}

                    </button>

                  )}

                </td>

              </tr>

            ))}

          </tbody>

        </table>

      </div>

    </section>

  );

}
