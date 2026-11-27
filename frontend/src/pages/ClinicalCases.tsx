import {

  useState,
  useMemo

} from "react";

import {

  useQuery,
  useMutation,
  useQueryClient

} from "@tanstack/react-query";

import { toast } from "sonner";

import {

  ClipboardList,
  UserRound,
  Activity,
  HeartPulse,
  FlaskConical,
  BrainCircuit,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Send,
  AlertTriangle

} from "lucide-react";

import {

  Card,
  Button,
  PageHeading,
  LoadingState,
  ErrorState,
  EmptyState

} from "../components/ui";

import {

  CaseField,
  CaseTextarea

} from "../components/cases/CaseFields";

import CaseCompleteness

  from "../components/cases/CaseCompleteness";

import CaseResearchResult

  from "../components/cases/CaseResearchResult";

import type {

  ClinicalCase

} from "../types/clinicalCase";

import {

  emptyCase,
  hypertensionDemo

} from "../types/clinicalCase";

import {

  validateCase,
  buildCaseQuestion

} from "../lib/clinicalCase";

import {

  researchClinicalCase

} from "../services/clinicalCases";

import {

  getHealth,
  getErrorMessage

} from "../services/api";


export default function ClinicalCases() {

  const queryClient = useQueryClient();

  const [data, setData] = useState<ClinicalCase>(
    { ...emptyCase }
  );

  const [confirmed, setConfirmed] = useState(false);

  const [topK, setTopK] = useState(5);

  const [attempted, setAttempted] = useState(false);

  const validation = useMemo(

    () => validateCase(data),

    [data]

  );

  const request = useMemo(

    () => buildCaseQuestion(data),

    [data]

  );

  const health = useQuery({

    queryKey: ["health"],
    queryFn: getHealth,
    retry: false,
    refetchInterval: 15000

  });

  const ready =

    !health.isError &&

    health.data?.status === "online" &&

    health.data?.index_ready === true;

  const mutation = useMutation({

    mutationFn: (submittedCase: ClinicalCase) =>

      researchClinicalCase(

        submittedCase,
        topK,
        confirmed

      ),

    onSuccess: () => {

      toast.success("Case research completed");

      setConfirmed(false);

      queryClient.invalidateQueries({

        queryKey: ["history"]

      });

      queryClient.invalidateQueries({

        queryKey: ["stats"]

      });

    },

    onError: error => {

      toast.error(getErrorMessage(error));

    }

  });

  const busy = mutation.isPending;

  const lengthExceeded = request.length > 2000;


  function update<K extends keyof ClinicalCase>(

    key: K,

    value: ClinicalCase[K]

  ) {

    if (busy) return;

    setData(previous => ({

      ...previous,
      [key]: value

    }));

    setConfirmed(false);

  }


  function resetCase() {

    if (busy) return;

    setData({ ...emptyCase });

    setConfirmed(false);

    setAttempted(false);

    mutation.reset();

  }


  function loadDemo() {

    if (busy) return;

    setData({ ...hypertensionDemo });

    setConfirmed(false);

    setAttempted(false);

    mutation.reset();

    toast.info("Fictional hypertension case loaded");

  }


  function submit() {

    setAttempted(true);

    if (

      busy ||

      !ready ||

      !confirmed ||

      validation.errors.length > 0 ||

      lengthExceeded

    ) return;

    mutation.mutate({ ...data });

  }


  return (

    <div className="space-y-5">

      <PageHeading

        title="Clinical Case Workspace"

        description="Explore structured synthetic clinical cases using medical guideline evidence."

        action={

          <div className="flex flex-wrap gap-2">

            <Button
              variant="secondary"
              disabled={busy}
              onClick={loadDemo}
            >

              <Sparkles size={16} />
              Load sample case

            </Button>

            <Button
              variant="secondary"
              disabled={busy}
              onClick={resetCase}
            >

              <RotateCcw size={16} />
              Reset workspace

            </Button>

          </div>

        }

      />

      <div className="safety-notice
        flex items-start gap-3">

        <ShieldCheck
          size={22}
          className="shrink-0"
        />

        <div>

          <p className="font-semibold">
            Synthetic clinical research only
          </p>

          <p>

            Do not enter real patient information, names,
            addresses, medical record numbers or confidential
            clinical records. Submitted case information is sent
            to the existing AI pipeline and stored in query history.

            This workspace is not an emergency assessment,
            diagnosis or treatment system.

          </p>

        </div>

      </div>

      {!ready && (

        <div className="safety-notice">

          {health.isPending

            ? "Checking backend and knowledge index..."

            : "Backend or medical index is unavailable. Verify the running FastAPI server."}

        </div>

      )}

      <div className="grid grid-cols-1
        xl:grid-cols-[minmax(0,1.8fr)_minmax(290px,1fr)]
        gap-5 items-start">

        <form

          className="space-y-5"

          onSubmit={event => {

            event.preventDefault();

            submit();

          }}

        >

          {/* CASE DEMOGRAPHICS */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <UserRound size={22} />
              </div>

              <div>

                <h2 className="font-bold">
                  Case demographics
                </h2>

                <p className="muted text-xs mt-1">
                  Fictional demographic context
                </p>

              </div>

            </div>

            <div className="grid sm:grid-cols-2 gap-4">

              <CaseField

                label="Age in years"
                type="number"
                min={0}
                max={130}
                step="1"

                value={data.age}

                placeholder="e.g. 52"

                disabled={busy}

                onChange={value =>
                  update("age", value)
                }

              />

              <label className="block">

                <span className="block text-xs
                  font-semibold mb-2">

                  Sex (optional)

                </span>

                <select

                  className="field text-sm"

                  value={data.sex}

                  disabled={busy}

                  onChange={event =>

                    update("sex", event.target.value)

                  }

                >

                  <option value="">Not provided</option>

                  <option value="Female">Female</option>

                  <option value="Male">Male</option>

                  <option value="Other or unspecified">
                    Other or unspecified
                  </option>

                </select>

              </label>

            </div>

          </Card>

          {/* SYMPTOMS AND DURATION */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <Activity size={22} />
              </div>

              <div>

                <h2 className="font-bold">
                  Symptoms and presentation
                </h2>

                <p className="muted text-xs mt-1">
                  Describe the simulated presentation
                </p>

              </div>

            </div>

            <div className="space-y-4">

              <CaseTextarea

                label="Symptoms"

                value={data.symptoms}

                maxLength={200}

                placeholder="Describe reported symptoms, or state none reported."

                disabled={busy}

                onChange={value =>
                  update("symptoms", value)
                }

              />

              <CaseField

                label="Symptom duration"

                value={data.duration}

                maxLength={100}

                placeholder="e.g. Two weeks"

                disabled={busy}

                onChange={value =>
                  update("duration", value)
                }

              />

            </div>

          </Card>

          {/* MEDICAL HISTORY */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <ClipboardList size={22} />
              </div>

              <div>

                <h2 className="font-bold">
                  Medical background
                </h2>

                <p className="muted text-xs mt-1">
                  Relevant simulated history
                </p>

              </div>

            </div>

            <div className="space-y-4">

              <CaseTextarea

                label="Medical history"

                value={data.medicalHistory}

                maxLength={200}

                placeholder="Known fictional medical history..."

                disabled={busy}

                onChange={value =>
                  update("medicalHistory", value)
                }

              />

              <CaseTextarea

                label="Current medications"

                value={data.medications}

                maxLength={150}

                rows={2}

                placeholder="Simulated medication history or not provided"

                disabled={busy}

                onChange={value =>
                  update("medications", value)
                }

              />

              <CaseField

                label="Known allergies"

                value={data.allergies}

                maxLength={100}

                placeholder="Known allergies, none reported, or unknown"

                disabled={busy}

                onChange={value =>
                  update("allergies", value)
                }

              />

            </div>

          </Card>

          {/* VITAL SIGNS */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <HeartPulse size={23} />
              </div>

              <div>

                <h2 className="font-bold">
                  Vital signs and measurements
                </h2>

                <p className="muted text-xs mt-1">
                  Optional simulated measurements
                </p>

              </div>

            </div>

            <div className="grid grid-cols-1
              sm:grid-cols-2 lg:grid-cols-3 gap-4">

              {([

                {
                  key: "systolicBP",
                  label: "Systolic BP (mmHg)",
                  placeholder: "120"
                },

                {
                  key: "diastolicBP",
                  label: "Diastolic BP (mmHg)",
                  placeholder: "80"
                },

                {
                  key: "heartRate",
                  label: "Heart rate (bpm)",
                  placeholder: "72"
                },

                {
                  key: "temperature",
                  label: "Temperature (C)",
                  placeholder: "36.8"
                },

                {
                  key: "oxygenSaturation",
                  label: "SpO2 (%)",
                  placeholder: "98"
                },

                {
                  key: "respiratoryRate",
                  label: "Respiratory rate (/min)",
                  placeholder: "16"
                }

              ] as const).map(field => (

                <CaseField

                  key={field.key}

                  label={field.label}

                  type="number"

                  step="any"

                  placeholder={field.placeholder}

                  value={data[field.key]}

                  disabled={busy}

                  onChange={value =>
                    update(field.key, value)
                  }

                />

              ))}

            </div>

            <p className="muted text-xs mt-5">

              Placeholder numbers are examples of field
              formatting, not clinical targets or recommendations.
              Measurements are not automatically interpreted
              as normal or abnormal.

            </p>

          </Card>

          {/* LABORATORY OBSERVATIONS */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <FlaskConical size={22} />
              </div>

              <div>

                <h2 className="font-bold">
                  Additional observations
                </h2>

                <p className="muted text-xs mt-1">
                  Simulated laboratory and examination information
                </p>

              </div>

            </div>

            <CaseTextarea

              label="Laboratory results or observations"

              value={data.observations}

              maxLength={250}

              rows={4}

              placeholder="Enter fictional observations, including units and relevant measurement context."

              disabled={busy}

              onChange={value =>
                update("observations", value)
              }

            />

          </Card>

          {/* RESEARCH QUESTION */}

          <Card>

            <div className="case-section-heading">

              <div className="icon-tile">
                <BrainCircuit size={22} />
              </div>

              <div>

                <h2 className="font-bold">
                  Clinical research objective
                </h2>

                <p className="muted text-xs mt-1">
                  Ask what the indexed guidelines support
                </p>

              </div>

            </div>

            <CaseTextarea

              label="Clinical research question"

              value={data.researchQuestion}

              maxLength={300}

              rows={4}

              placeholder="What do the indexed guidelines recommend for evaluating the supplied scenario?"

              disabled={busy}

              onChange={value =>
                update("researchQuestion", value)
              }

            />

            <div className="flex flex-wrap
              items-center justify-between gap-3 mt-4">

              <label className="flex items-center
                gap-2 text-xs">

                Retrieval top-k

                <select

                  className="field !w-auto !py-2"

                  value={topK}

                  disabled={busy}

                  onChange={event =>
                    setTopK(Number(event.target.value))
                  }

                >

                  {[3, 5, 7, 10].map(value => (

                    <option
                      key={value}
                      value={value}
                    >
                      {value}
                    </option>

                  ))}

                </select>

              </label>

              <span className={`text-xs ${
                lengthExceeded
                  ? "text-rose-500"
                  : "muted"
              }`}>

                Request length: {request.length}/2000

              </span>

            </div>

            {lengthExceeded && (

              <div className="mt-4">

                <ErrorState

                  message="The combined case exceeds the API request limit. Shorten the supplied information."

                />

              </div>

            )}

            {attempted &&
              validation.errors.length > 0 && (

                <div className="mt-4 space-y-2">

                  {validation.errors.map(error => (

                    <ErrorState
                      key={error}
                      message={error}
                    />

                  ))}

                </div>

              )}

            <details className="soft-surface p-4 mt-5">

              <summary className="cursor-pointer
                text-xs font-semibold accent-text">

                Preview structured RAG request

              </summary>

              <pre className="whitespace-pre-wrap
                break-words text-xs muted leading-relaxed mt-4">

                {request}

              </pre>

            </details>

            <label className="flex items-start gap-3
              mt-5 muted text-xs leading-relaxed">

              <input

                type="checkbox"

                className="accent-teal-600 mt-1"

                checked={confirmed}

                disabled={busy}

                onChange={event =>

                  setConfirmed(event.target.checked)

                }

              />

              <span>

                I confirm that every detail in this case is
                fictional and suitable for academic research.
                I understand that the request will be processed
                by the AI backend and saved in query history.

              </span>

            </label>

            <div className="flex justify-end mt-5">

              <Button

                type="submit"

                disabled={

                  busy ||
                  !ready ||
                  !confirmed ||
                  lengthExceeded

                }

              >

                <Send size={16} />

                {busy

                  ? "Researching case..."

                  : "Generate evidence summary"}

              </Button>

            </div>

          </Card>

        </form>

        {/* SIDE PANEL */}

        <div className="space-y-5">

          <CaseCompleteness

            validation={validation}

          />

          <Card>

            <div className="flex items-start gap-3">

              <AlertTriangle

                size={23}

                className="accent-text shrink-0"

              />

              <div>

                <h3 className="font-semibold">
                  Research limitations
                </h3>

                <p className="muted text-xs
                  leading-relaxed mt-3">

                  The research summary depends on the medical
                  documents currently indexed in your RAG system.

                  Missing evidence must not be replaced by
                  invented findings or assumed clinical details.

                </p>

                <p className="muted text-xs
                  leading-relaxed mt-3">

                  This workspace does not perform clinical triage,
                  automated diagnosis or medication prescribing.

                </p>

              </div>

            </div>

          </Card>

        </div>

      </div>

      {/* GENERATED CASE RESULTS */}

      {mutation.isPending && (

        <Card>

          <LoadingState

            message="Retrieving medical evidence and generating the case research summary..."

          />

        </Card>

      )}

      {mutation.isError && (

        <ErrorState

          message={getErrorMessage(mutation.error)}

        />

      )}

      {mutation.data && (

        <CaseResearchResult

          result={mutation.data}

        />

      )}

      {!mutation.data &&
        !mutation.isPending &&
        !mutation.isError && (

          <Card>

            <EmptyState

              title="No clinical research summary yet"

              description="Load a fictional case or enter synthetic information, then generate an evidence-based research summary."

            />

          </Card>

        )}

    </div>

  );

}
