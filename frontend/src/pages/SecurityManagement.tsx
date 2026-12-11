
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import {
  ShieldCheck,
  Database,
  Users,
  ScrollText,
  RefreshCw
} from "lucide-react";

import {
  Card,
  Button,
  PageHeading,
  LoadingState,
  ErrorState
} from "../components/ui";

import {
  api,
  getErrorMessage
} from "../services/api";

import {
  useAuthUser
} from "../security/AuthContext";


type AuditEvent = Record<string, unknown>;


export default function SecurityManagement() {

  const user = useAuthUser();
  const navigate = useNavigate();

  const authorized =
    user?.active === true &&
    user.role === "administrator";

  const [search, setSearch] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const audit = useQuery({

    queryKey: ["admin-audit", user?.id],

    enabled: authorized,

    retry: false,

    gcTime: 0,

    queryFn: async () => {

      const { data } = await api.get(
        "/security/audit",
        { params: { limit: 100 } }
      );

      const records = Array.isArray(data)
        ? data
        : data?.events;

      if (!Array.isArray(records)) {
        throw new Error(
          "Unexpected audit response format"
        );
      }

      return records as AuditEvent[];

    }

  });

  const allowedFields = [
    "id",
    "created_at",
    "timestamp",
    "event",
    "action",
    "user_id",
    "route",
    "method",
    "status",
    "status_code"
  ];

  const records = audit.isError
    ? []
    : (audit.data || []).map(item =>
        Object.fromEntries(
          allowedFields
            .filter(field => field in item)
            .map(field => [field, item[field]])
        )
      );

  const filtered = records.filter(item =>
    JSON.stringify(item)
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  async function createBackup() {

    if (!authorized || !confirmed || busy) return;

    setBusy(true);
    setMessage("");

    try {

      await api.post(
        "/security/backup",
        { confirm: true }
      );

      setMessage(
        "Backend reported successful backup creation."
      );

      setConfirmed(false);

      void audit.refetch();

    } catch (error) {

      setMessage(
        "Backup failed: " +
        getErrorMessage(error)
      );

    } finally {

      setBusy(false);

    }

  }

  if (!authorized) {
    return <ErrorState message="Access denied" />;
  }

  return (

    <div className="space-y-6">

      <PageHeading
        title="Security and Maintenance"
        description="Administrator security monitoring and database maintenance."
      />

      <div className="grid md:grid-cols-2 gap-4">

        <Card>

          <div className="icon-tile">
            <Users size={22} />
          </div>

          <h2 className="font-bold mt-4">
            Account Management
          </h2>

          <p className="muted text-sm mt-2">
            Manage registered platform accounts.
          </p>

          <Button
            variant="secondary"
            className="mt-4"
            onClick={() =>
              navigate("/account-management")
            }
          >
            Manage accounts
          </Button>

        </Card>

        <Card>

          <div className="icon-tile">
            <ShieldCheck size={22} />
          </div>

          <h2 className="font-bold mt-4">
            Administrator Access
          </h2>

          <p className="muted text-sm mt-2">
            Signed in as {user?.username}
          </p>

          <p className="text-sm mt-3">
            Restricted administration workspace
          </p>

        </Card>

      </div>

      <Card>

        <div className="flex items-center gap-3">

          <Database size={23} />

          <h2 className="font-bold">
            Database Backup
          </h2>

        </div>

        <p className="muted text-sm mt-4">
          Create a backup using the existing backend
          database backup service.
        </p>

        <label className="flex items-center
          gap-3 text-sm mt-5">

          <input
            type="checkbox"
            checked={confirmed}
            disabled={busy}
            onChange={event =>
              setConfirmed(event.target.checked)
            }
          />

          Confirm backup creation

        </label>

        <Button
          className="mt-4"
          disabled={!confirmed || busy}
          onClick={createBackup}
        >

          {busy
            ? "Creating backup..."
            : "Create database backup"}

        </Button>

        {message && (

          <p className="text-sm mt-4" role="status">
            {message}
          </p>

        )}

      </Card>

      <Card>

        <div className="flex flex-wrap
          justify-between items-center gap-3">

          <div className="flex items-center gap-3">

            <ScrollText size={23} />

            <h2 className="font-bold">
              Security Audit Logs
            </h2>

          </div>

          <Button
            variant="secondary"
            disabled={audit.isFetching}
            onClick={() => audit.refetch()}
          >

            <RefreshCw size={16} />
            Refresh

          </Button>

        </div>

        <input
          className="field mt-5"
          aria-label="Search audit events"
          placeholder="Search security events..."
          value={search}
          onChange={event =>
            setSearch(event.target.value)
          }
        />

        {audit.isPending && <LoadingState />}

        {audit.isError && (

          <ErrorState
            message={getErrorMessage(audit.error)}
            retry={() => audit.refetch()}
          />

        )}

        {!audit.isPending && !audit.isError && (

          <div className="space-y-3 mt-5">

            <p className="muted text-xs">
              Showing {filtered.length} events
            </p>

            {filtered.map((item, index) => (

              <div
                key={String(item.id ?? index)}
                className="soft-surface p-4"
              >

                {Object.entries(item).map(
                  ([key, value]) => (

                    <div
                      key={key}
                      className="flex flex-wrap
                        justify-between gap-3
                        text-sm py-1"
                    >

                      <span className="muted">
                        {key.replaceAll("_", " ")}
                      </span>

                      <span className="break-all">
                        {String(value ?? "--")}
                      </span>

                    </div>

                  )
                )}

              </div>

            ))}

            {!filtered.length && (
              <p className="muted text-sm">
                No matching security events.
              </p>
            )}

          </div>

        )}

      </Card>

      <div className="safety-notice">

        Keep backups private. Backup creation does not
        prove successful recovery until restoration is tested.
        This application is an academic prototype.

      </div>

    </div>

  );

}
