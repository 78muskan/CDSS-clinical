
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";

import {
  Activity,
  BrainCircuit,
  LibraryBig,
  ShieldCheck
} from "lucide-react";

import { getHealth } from "../services/api";
import { useAuthUser } from "../security/AuthContext";

export default function DoctorOverview() {

  const user = useAuthUser();

  const health = useQuery({
    queryKey: ["doctor-overview-health"],
    queryFn: getHealth,
    refetchInterval: 15000,
    retry: false
  });

  const online =
    !health.isError &&
    health.data?.status === "online";

  return (

    <div className="space-y-6">

      <div>

        <h1 className="text-3xl font-bold">
          Clinical Overview
        </h1>

        <p className="muted mt-2">

          Welcome, {user?.username || "Doctor"}.
          Explore your clinical decision support workspace.

        </p>

      </div>

      <div className="grid gap-4 md:grid-cols-2">

        <div className="rounded-xl border p-5">

          <Activity className="text-teal-500 mb-3" />

          <p className="muted text-sm">
            Backend Status
          </p>

          <h2 className="text-2xl font-bold mt-2">

            {health.isPending
              ? "Checking"
              : online
              ? "Online"
              : "Unavailable"}

          </h2>

        </div>

        <div className="rounded-xl border p-5">

          <ShieldCheck className="text-teal-500 mb-3" />

          <p className="muted text-sm">
            Account Role
          </p>

          <h2 className="text-2xl font-bold mt-2">
            Doctor
          </h2>

          <p className="muted text-sm mt-2">
            {user?.active
              ? "Active account"
              : "Inactive account"}
          </p>

        </div>

      </div>

      <div className="grid gap-5 md:grid-cols-2">

        <Link
          to="/assistant"
          className="block rounded-xl border p-6
                     hover:border-teal-500 transition"
        >

          <BrainCircuit
            size={32}
            className="text-teal-500 mb-4"
          />

          <h2 className="text-xl font-bold">
            Clinical Copilot
          </h2>

          <p className="muted mt-3 text-sm">
            Ask clinical questions and retrieve
            relevant medical guideline evidence
            using the RAG engine.
          </p>

          <p className="text-teal-500 mt-5 font-medium">
            Open Clinical Copilot
          </p>

        </Link>

        <Link
          to="/documents"
          className="block rounded-xl border p-6
                     hover:border-teal-500 transition"
        >

          <LibraryBig
            size={32}
            className="text-teal-500 mb-4"
          />

          <h2 className="text-xl font-bold">
            Medical Knowledge Base
          </h2>

          <p className="muted mt-3 text-sm">
            Explore indexed medical documents
            and supporting guideline information.
          </p>

          <p className="text-teal-500 mt-5 font-medium">
            Open Knowledge Base
          </p>

        </Link>

      </div>

      <div className="rounded-xl border p-5">

        <h2 className="font-semibold">
          How Clinical AI works
        </h2>

        <div className="grid gap-3 mt-4 md:grid-cols-4">

          {[
            "1. Enter clinical question",
            "2. Retrieve medical evidence",
            "3. Generate grounded answer",
            "4. Verify source citations"
          ].map(step => (

            <div
              key={step}
              className="rounded-lg border p-3 text-sm"
            >
              {step}
            </div>

          ))}

        </div>

      </div>

      <p className="muted text-xs">
        Academic research prototype.
        Not clinically validated.
        Always verify medical information.
      </p>

    </div>

  );
}
