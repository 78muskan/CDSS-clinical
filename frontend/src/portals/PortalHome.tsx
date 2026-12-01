import {
  Activity,
  Stethoscope,
  ShieldCheck,
  FlaskConical,
  ArrowRight,
  BookOpen,
  Brain,
  FileCheck,
  CheckCircle
} from "lucide-react";

export type PortalRole =
  | "doctor"
  | "administrator"
  | "researcher";

interface PortalHomeProps {
  onSelectPortal: (portal: PortalRole) => void;
}

const features = [
  {
    icon: BookOpen,
    title: "Trusted Medical Documents",
    description: "Retrieve information from curated medical guidelines."
  },
  {
    icon: Brain,
    title: "RAG Intelligence",
    description: "Retrieve relevant evidence before generating responses."
  },
  {
    icon: FileCheck,
    title: "Traceable Citations",
    description: "Review medical sources supporting generated answers."
  }
];

export default function PortalHome({
  onSelectPortal
}: PortalHomeProps) {

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">

      {/* Navigation */}
      <header className="border-b border-slate-800">

        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">

          <div className="flex items-center gap-3">

            <div className="rounded-xl bg-teal-700 p-3">
              <Activity size={28} />
            </div>

            <div>

              <h1 className="text-xl font-bold">
                Clinical AI
              </h1>

              <p className="text-xs text-teal-300">
                Clinical Decision Support System
              </p>

            </div>

          </div>

          <span className="hidden rounded-full border border-slate-700 px-4 py-2 text-xs text-slate-400 sm:block">
            Academic Research Prototype
          </span>

        </div>

      </header>

      <div className="mx-auto max-w-6xl px-6 py-12">

        {/* Hero section */}
        <section className="mx-auto mb-12 max-w-3xl text-center">

          <p className="mb-5 text-xs font-semibold uppercase tracking-widest text-teal-400">
            Evidence-Grounded Clinical Intelligence
          </p>

          <h2 className="text-4xl font-bold leading-tight md:text-5xl">

            Trusted Medical Evidence.

            <span className="mt-2 block text-teal-400">
              Informed Clinical Decisions.
            </span>

          </h2>

          <p className="mx-auto mt-6 max-w-2xl leading-relaxed text-slate-400">

            A Retrieval-Augmented Generation based
            Clinical Decision Support System designed
            to help doctors access relevant information
            from trusted medical documents.

          </p>

          <div className="mt-6 flex flex-wrap justify-center gap-5">

            <span className="flex items-center gap-2 text-sm text-teal-300">
              <CheckCircle size={16} />
              WHO Guidelines
            </span>

            <span className="flex items-center gap-2 text-sm text-teal-300">
              <CheckCircle size={16} />
              NICE Guidelines
            </span>

            <span className="flex items-center gap-2 text-sm text-teal-300">
              <CheckCircle size={16} />
              Evidence Retrieval
            </span>

          </div>

        </section>

        {/* Portal selection */}
        <section className="grid gap-6 md:grid-cols-2">

          {/* Doctor portal */}
          <article className="rounded-3xl border border-teal-700 bg-teal-950 p-8 md:col-span-2">

            <div className="mb-5 inline-flex rounded-2xl bg-teal-800 p-4">
              <Stethoscope size={36} />
            </div>

            <p className="mb-2 text-xs uppercase tracking-widest text-teal-400">
              Primary Clinical Workspace
            </p>

            <h3 className="text-3xl font-bold">
              Doctor&apos;s Portal
            </h3>

            <p className="mt-4 max-w-2xl leading-relaxed text-slate-300">

              Retrieve trusted medical evidence,
              explore clinical guidelines, analyze
              synthetic clinical cases and review
              source-backed AI responses.

            </p>

            <button
              type="button"
              onClick={() => onSelectPortal("doctor")}
              className="mt-6 flex items-center gap-3 rounded-xl bg-teal-600 px-6 py-3 font-semibold transition hover:bg-teal-500 focus-visible:outline focus-visible:outline-2"
            >

              Enter Doctor&apos;s Portal

              <ArrowRight size={20} />

            </button>

          </article>

          {/* Administrator portal */}
          <article className="rounded-3xl border border-slate-700 bg-slate-900 p-8">

            <div className="mb-5 inline-flex rounded-2xl bg-indigo-950 p-4 text-indigo-300">
              <ShieldCheck size={32} />
            </div>

            <h3 className="text-2xl font-bold">
              Administrator Portal
            </h3>

            <p className="mt-4 leading-relaxed text-slate-400">

              Manage trusted medical documents,
              authorized accounts, knowledge base
              indexing and system security.

            </p>

            <button
              type="button"
              onClick={() => onSelectPortal("administrator")}
              className="mt-6 flex items-center gap-3 rounded-xl border border-indigo-500 px-5 py-3 font-medium text-indigo-300 transition hover:bg-indigo-950"
            >

              Administrator Access

              <ArrowRight size={18} />

            </button>

          </article>

          {/* Research portal */}
          <article className="rounded-3xl border border-slate-700 bg-slate-900 p-8">

            <div className="mb-5 inline-flex rounded-2xl bg-amber-950 p-4 text-amber-300">
              <FlaskConical size={32} />
            </div>

            <h3 className="text-2xl font-bold">
              Research Lab
            </h3>

            <p className="mt-4 leading-relaxed text-slate-400">

              Evaluate retrieval performance,
              evidence grounding, response latency
              and scientific research results.

            </p>

            <button
              type="button"
              onClick={() => {
                window.location.assign(
                  "http://127.0.0.1:8501/"
                );
              }}
              className="mt-6 flex items-center gap-3 rounded-xl border border-amber-500 px-5 py-3 font-medium text-amber-300 transition hover:bg-amber-950"
            >

              Research Access

              <ArrowRight size={18} />

            </button>

          </article>

        </section>

        {/* Platform capabilities */}
        <section className="mt-16 grid gap-6 md:grid-cols-3">

          {features.map((feature) => {

            const Icon = feature.icon;

            return (

              <article
                key={feature.title}
                className="rounded-2xl border border-slate-800 p-6"
              >

                <Icon
                  size={28}
                  className="mb-4 text-teal-400"
                />

                <h4 className="font-semibold">
                  {feature.title}
                </h4>

                <p className="mt-3 text-sm leading-relaxed text-slate-400">
                  {feature.description}
                </p>

              </article>

            );

          })}

        </section>

      </div>

      {/* Footer */}
      <footer className="border-t border-slate-800 px-6 py-8 text-center">

        <p className="font-medium text-slate-300">
          Clinical AI CDSS
        </p>

        <p className="mt-2 text-sm text-slate-500">

          Academic research prototype.
          Supports clinical judgment and does not
          replace qualified medical professionals.

        </p>

        <p className="mt-2 text-xs text-slate-500">
          Use synthetic or de-identified clinical data only.
        </p>

      </footer>

    </main>
  );
}
