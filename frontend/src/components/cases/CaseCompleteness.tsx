import {

  CheckCircle2,
  Circle,
  ClipboardCheck,
  AlertTriangle

} from "lucide-react";

import { Card } from "../ui";

import type {
  CaseValidation
} from "../../types/clinicalCase";


export default function CaseCompleteness({

  validation

}: {

  validation: CaseValidation;

}) {

  const completed = validation.checks.filter(
    check => check.complete
  ).length;

  const total = validation.checks.length;

  const percentage = total

    ? Math.round(completed / total * 100)

    : 0;

  return (

    <Card>

      <div className="flex items-center gap-3 mb-5">

        <div className="icon-tile">
          <ClipboardCheck size={23} />
        </div>

        <div>

          <h2 className="font-bold">
            Case completeness
          </h2>

          <p className="muted text-xs mt-1">
            Information availability
          </p>

        </div>

      </div>

      <div className="flex items-end justify-between">

        <div>

          <p className="text-3xl font-bold">
            {completed}/{total}
          </p>

          <p className="muted text-xs mt-1">
            Information categories supplied
          </p>

        </div>

        <span className="accent-text font-bold">
          {percentage}%
        </span>

      </div>

      <progress
        className="w-full accent-teal-600 mt-4"
        value={completed}
        max={total}
        aria-label="Case information completeness"
      />

      <div className="space-y-4 mt-5">

        {validation.checks.map(check => (

          <div
            key={check.label}
            className="flex items-start gap-3"
          >

            {check.complete ? (

              <CheckCircle2
                size={18}
                className="accent-text shrink-0"
              />

            ) : (

              <Circle
                size={18}
                className="muted shrink-0"
              />

            )}

            <div>

              <p className="text-sm font-medium">
                {check.label}
              </p>

              <p className="muted text-xs mt-1">
                {check.description}
              </p>

            </div>

          </div>

        ))}

      </div>

      {validation.warnings.length > 0 && (

        <div className="safety-notice mt-5">

          <div className="flex items-center gap-2 mb-3">

            <AlertTriangle size={18} />

            <p className="font-semibold">
              Missing information
            </p>

          </div>

          <ul className="list-disc pl-4 space-y-2">

            {validation.warnings.map(warning => (

              <li key={warning}>
                {warning}
              </li>

            ))}

          </ul>

        </div>

      )}

      <p className="muted text-xs leading-relaxed mt-5">

        Completeness measures populated form categories.
        It is not a clinical risk score, evidence confidence
        score or confirmation that a case is medically complete.

      </p>

    </Card>

  );

}
