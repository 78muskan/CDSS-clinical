import ResearcherSignup from "../portals/ResearcherSignup";
import ResearchLabHome from "../portals/ResearchLabHome";
import { AuthContext } from "./AuthContext";
import DoctorSignup from "../portals/DoctorSignup";

import PortalHome from "../portals/PortalHome";
import type { PortalRole } from "../portals/PortalHome";

import LocalSignup from "./LocalSignup";
import {
  useEffect,
  useState
} from "react";

import type {
  FormEvent,
  ReactNode
} from "react";

import {
  useQueryClient
} from "@tanstack/react-query";

import {
  Activity,
  LockKeyhole,
  LogOut,
  ShieldCheck
} from "lucide-react";

import {
  api,
  getErrorMessage
} from "../services/api";


interface User {
  id: number;
  username: string;
  role: "administrator" | "researcher" | "doctor";
  active: boolean;
}


interface LoginResponse {
  access_token: string;
  expires_in: number;
  user: User;
}


let accessToken: string | null = null;


api.interceptors.request.use(config => {

  if (accessToken) {

    config.headers.Authorization =
      `Bearer ${accessToken}`;

  }

  return config;

});


api.interceptors.response.use(

  response => response,

  error => {

    const requestToken =
      error.config?.headers?.Authorization;

    if (
      error.response?.status === 401 &&
      accessToken &&
      requestToken === `Bearer ${accessToken}`
    ) {

      accessToken = null;

      window.dispatchEvent(
        new Event("cdss-session-expired")
      );

    }

    return Promise.reject(error);

  }

);


export default function AuthGate({
  children
}: {
  children: ReactNode;
}) {


    const queryClient = useQueryClient();

    const [doctorSignupOpen, setDoctorSignupOpen] =
        useState(false);


    const [portal, setPortal] =
        useState<PortalRole | null>(null);



    const portalTitle =
        portal === "administrator"
            ? "Administrator Portal"
            : portal === "doctor"
                ? "Doctor's Portal"
                : "Research Lab";


  const [user, setUser] =
    useState<User | null>(null);

  const [username, setUsername] =
    useState("");

  const [showLoginPassword, setShowLoginPassword] = useState(false);
  const [password, setPassword] =
    useState("");

  const [error, setError] =
    useState("");

  const [busy, setBusy] =
    useState(false);

  const [expiresAt, setExpiresAt] =
    useState<number | null>(null);

  const [users, setUsers] =
    useState<User[]>([]);

  const [adminOpen, setAdminOpen] =
    useState(false);

  const [newUsername, setNewUsername] =
    useState("");

  const [newPassword, setNewPassword] =
    useState("");

  const [message, setMessage] =
    useState("");


  function clearSession() {

    accessToken = null;

    queryClient.clear();

    setUser(null);
    setPortal(null);


    setExpiresAt(null);

    setUsers([]);

    setAdminOpen(false);

    setNewPassword("");

    setMessage("");

  }


  useEffect(() => {

    const expired = () => {

      clearSession();

      setError(
        "Your session has expired. Sign in again."
      );

    };

    window.addEventListener(
      "cdss-session-expired",
      expired
    );

    return () => {

      window.removeEventListener(
        "cdss-session-expired",
        expired
      );

    };

  }, [queryClient]);


  useEffect(() => {

    if (!expiresAt) return;

    const timer = window.setTimeout(() => {

      clearSession();

      setError(
        "Your session has expired."
      );

    }, Math.max(0, expiresAt - Date.now()));

    return () => window.clearTimeout(timer);

  }, [expiresAt]);


  async function login(event: FormEvent) {

    event.preventDefault();

    setBusy(true);

    setError("");

    try {

      const { data } =
        await api.post<LoginResponse>(
          "/auth/login",
          { username, password }
        );


    const expectedRole =
        portal === "administrator"
            ? "administrator"
            : portal === "doctor"
                ? "doctor"
                : "researcher";

    if (data.user.role !== expectedRole) {

        try {
            await api.post(
                "/auth/logout",
                {},
                {
                    headers: {
                        Authorization:
                            `Bearer ${data.access_token}`
                    }
                }
            );
        } catch {
            // Do not grant access to the wrong portal.
        }

        setError(
            "This account is not authorized for the selected portal."
        );

        return;
    }

    accessToken = data.access_token;


      queryClient.clear();

      setUser(data.user);

      setExpiresAt(
        Date.now() + data.expires_in * 1000
      );

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setPassword("");

      setBusy(false);

    }

  }


  async function logout() {

    setBusy(true);

    try {

      await api.post("/auth/logout");

      setError("");

    } catch {

      setError(
        "Local session cleared, but server logout " +
        "could not be confirmed."
      );

    } finally {

      clearSession();

      setBusy(false);

    }

  }


  async function loadUsers() {

    const { data } =
      await api.get<User[]>("/auth/users");

    setUsers(data);

  }


  async function openAdmin() {

    setAdminOpen(!adminOpen);

    setMessage("");

    if (!adminOpen) {

      try {

        await loadUsers();

      } catch (err) {

        setMessage(getErrorMessage(err));

      }

    }

  }


  async function createResearcher(
    event: FormEvent
  ) {

    event.preventDefault();

    setMessage("");

    try {

      await api.post("/auth/users", {

        username: newUsername,

        password: newPassword,

        role: "researcher"

      });

      setNewUsername("");

      await loadUsers();

      setMessage("Researcher account created.");

    } catch (err) {

      setMessage(getErrorMessage(err));

    } finally {

      setNewPassword("");

    }

  }


  async function createBackup() {

    if (!window.confirm(
      "Create a local database backup?"
    )) return;

    try {

      const { data } = await api.post(
        "/security/backup",
        { confirm: true }
      );

      setMessage(
        `Backup created: ${data.backup_id}`
      );

    } catch (err) {

      setMessage(getErrorMessage(err));

    }

  }



    if (!user && portal === "researcher" && doctorSignupOpen) {
        return (
            <ResearcherSignup
                onBack={() => setDoctorSignupOpen(false)}
            />
        );
    }

    if (!user && portal === "doctor" && doctorSignupOpen) {
        return (
            <DoctorSignup
                onBack={() => setDoctorSignupOpen(false)}
            />
        );
    }

    if (!user && !portal) {
        return (
            <PortalHome
                onSelectPortal={(selected) => {
                    setError("");
                    setPassword("");
                    setPortal(selected);
                }}
            />
        );
    }

    if (!user) {


    return (

      <main className="min-h-screen bg-slate-950 flex items-center justify-center p-5">

        <section className="w-full max-w-md rounded-3xl border border-slate-700 bg-slate-900 p-8 shadow-2xl text-white">

          <div className="flex items-center gap-3 mb-8">

            <div className="rounded-xl bg-teal-700 p-3">
              <Activity size={25} />
            </div>

            <div>

              <h1 className="text-xl font-bold">
                Clinical AI
              </h1>

              <p className="text-xs text-teal-300">
                SECURE RESEARCH WORKSPACE
              </p>

            </div>

          </div>


          <button
            type="button"
            onClick={() => {
                setPortal(null);
                setError("");
                setPassword("");
            }}
            disabled={busy}
            className="mb-5 text-sm text-teal-300 hover:underline"
          >
            &larr; Back to main portal
          </button>

          <h2 className="text-2xl font-semibold">
            {portalTitle}
          </h2>

          <p className="mt-2 text-sm text-slate-400">
            Sign in to continue
          </p>


          <p className="text-sm text-slate-400 mt-2 mb-6">
            Authorized clinical and research accounts only.
          </p>

          {portal === "administrator" && <LocalSignup />}
          <form onSubmit={login} className="space-y-4">

            <div>

              <label htmlFor="cdss-user" className="text-sm">
                Username
              </label>

              <input
                id="cdss-user"
                autoComplete="username"
                required
                maxLength={40}
                value={username}
                onChange={e => setUsername(e.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 p-3"
              />

            </div>

            <div>

              <label htmlFor="cdss-password" className="text-sm">
                Password
              </label>

              <input
                id="cdss-password"
                type={showLoginPassword ? "text" : "password"}
                autoComplete="current-password"
                required
                maxLength={128}
                value={password}
                onChange={e => setPassword(e.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 p-3"
              />

            </div>

            <label className="flex gap-2 text-sm"><input type="checkbox" checked={showLoginPassword} onChange={e=>setShowLoginPassword(e.target.checked)}/>Show password or PIN</label>



    {error && (


              <p role="alert" className="text-sm text-red-300">

                {error}

              </p>

            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full flex justify-center items-center gap-2 rounded-xl bg-teal-600 p-3 font-medium disabled:opacity-50"
            >

              <LockKeyhole size={17} />

              {busy ? "Signing in..." : "Sign in"}

            </button>

          </form>

          {(portal === "doctor" || portal === "researcher") && (
            <div className="mt-6 text-center">
                <p className="text-sm text-slate-400">
                    New to Clinical AI?
                </p>
                <button
                    type="button"
                    onClick={() => {
                        setError("");
                        setPassword("");
                        setDoctorSignupOpen(true);
                    }}
                    disabled={busy}
                    className="mt-2 text-sm font-medium text-teal-300 hover:underline"
                >
                    {portal === "researcher" ? "Create researcher account" : "Create doctor account"}
                </button>
            </div>
          )}


          <p className="mt-7 text-xs text-slate-400">

            Academic research prototype. No identifiable patient data.

          </p>

        </section>

      </main>

    );

  }


  return (

    <>

      <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 text-white px-5 py-3">

        <div className="flex items-center gap-2 text-sm">

          <ShieldCheck
            size={17}
            className="text-teal-300"
          />

          {user.username} · {user.role}

        </div>

        <div className="flex items-center gap-4 text-sm">


        

{user.role === "administrator" && (

            <button onClick={openAdmin}>

              Administration

            </button>

          )}

          <button
            onClick={logout}
            disabled={busy}
            className="flex items-center gap-2"
          >

            <LogOut size={16} />

            Sign out

          </button>

        </div>

      </div>

      {adminOpen && user.role === "administrator" && (

        <section className="bg-slate-900 text-white border-t border-slate-700 p-5">

          <h2 className="font-semibold text-lg">

            Account administration

          </h2>

          <div className="mt-3 space-y-2 text-sm">

            {users.map(item => (

              <p key={item.id}>

                {item.username} · {item.role} ·

                {item.active ? " Active" : " Disabled"}

              </p>

            ))}

          </div>

          <form
            onSubmit={createResearcher}
            className="flex flex-wrap gap-3 mt-5"
          >

            <input
              aria-label="New researcher username"
              placeholder="Researcher username"
              required
              minLength={3}
              maxLength={40}
              value={newUsername}
              onChange={e => setNewUsername(e.target.value)}
              className="rounded-lg bg-slate-800 p-3"
            />

            <input
              aria-label="New researcher password"
              placeholder="Password (14+ characters)"
              type="password"
              autoComplete="new-password"
              required
              minLength={14}
              maxLength={128}
              value={newPassword}
              onChange={e => setNewPassword(e.target.value)}
              className="rounded-lg bg-slate-800 p-3"
            />

            <button
              className="rounded-lg bg-teal-700 px-4 py-2"
              type="submit"
            >

              Create researcher

            </button>

          </form>

          <button
            className="mt-4 rounded-lg border border-slate-600 px-4 py-2"
            onClick={createBackup}
          >

            Create database backup

          </button>

          {message && (

            <p className="mt-3 text-sm">

              {message}

            </p>

          )}

        </section>

      )}

      
      <AuthContext.Provider value={user}>
        {user.role === "researcher"
          ? <ResearchLabHome />
          : children}
      </AuthContext.Provider>


    </>

  );

}
