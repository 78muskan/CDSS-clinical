import type {
  ClinicalCase,
  CaseValidation
} from "../types/clinicalCase";


function supplied(value: string): boolean {

  const text = value.trim().toLowerCase();

  return Boolean(text) &&
    !["unknown", "not provided", "not recorded", "n/a"]
      .includes(text);

}


export function validateCase(
  data: ClinicalCase
): CaseValidation {

  const errors: string[] = [];
  const warnings: string[] = [];

  const numericFields = [

    {
      label: "Age",
      value: data.age,
      min: 0,
      max: 130,
      integer: true
    },

    {
      label: "Systolic blood pressure",
      value: data.systolicBP,
      min: 1,
      max: 400,
      integer: false
    },

    {
      label: "Diastolic blood pressure",
      value: data.diastolicBP,
      min: 1,
      max: 300,
      integer: false
    },

    {
      label: "Heart rate",
      value: data.heartRate,
      min: 1,
      max: 400,
      integer: false
    },

    {
      label: "Temperature",
      value: data.temperature,
      min: 20,
      max: 50,
      integer: false
    },

    {
      label: "Oxygen saturation",
      value: data.oxygenSaturation,
      min: 0,
      max: 100,
      integer: false
    },

    {
      label: "Respiratory rate",
      value: data.respiratoryRate,
      min: 0,
      max: 150,
      integer: false
    }

  ];

  // Broad input limits, not clinical reference ranges.

  for (const field of numericFields) {

    if (!field.value.trim()) continue;

    const number = Number(field.value);

    if (
      !Number.isFinite(number) ||
      number < field.min ||
      number > field.max ||
      (field.integer && !Number.isInteger(number))
    ) {

      errors.push(
        `${field.label} contains an unsupported numeric value.`
      );

    }

  }

  if (
    data.systolicBP.trim() &&
    data.diastolicBP.trim() &&
    Number(data.systolicBP) <= Number(data.diastolicBP)
  ) {

    errors.push(
      "Review the blood pressure values: systolic pressure should exceed diastolic pressure."
    );

  }

  if (
    data.researchQuestion.trim().length < 10
  ) {

    errors.push(
      "Enter a specific clinical research question of at least 10 characters."
    );

  }

  if (!supplied(data.symptoms)) {

    warnings.push(
      "Symptoms are not supplied. Enter symptoms or explicitly state that none are reported."
    );

  }

  if (!supplied(data.duration)) {

    warnings.push(
      "Symptom duration is not supplied."
    );

  }

  if (!supplied(data.age)) {

    warnings.push(
      "Age is unavailable. Age-specific guideline applicability cannot be established."
    );

  }

  if (!supplied(data.medicalHistory)) {

    warnings.push(
      "Relevant medical history is unavailable."
    );

  }

  if (!supplied(data.medications)) {

    warnings.push(
      "Current medication information is unavailable."
    );

  }

  if (!supplied(data.allergies)) {

    warnings.push(
      "Allergy information is unavailable."
    );

  }

  if (
    Boolean(data.systolicBP.trim()) !==
    Boolean(data.diastolicBP.trim())
  ) {

    warnings.push(
      "Only one blood pressure component has been supplied."
    );

  }

  const hasObservations = [

    data.systolicBP,
    data.diastolicBP,
    data.heartRate,
    data.temperature,
    data.oxygenSaturation,
    data.respiratoryRate,
    data.observations

  ].some(supplied);

  if (!hasObservations) {

    warnings.push(
      "No vital signs or laboratory observations are supplied."
    );

  }

  const checks = [

    {
      label: "Age",
      complete: supplied(data.age),
      description: "Demographic context"
    },

    {
      label: "Symptoms",
      complete: supplied(data.symptoms),
      description: "Reported symptoms or absence of symptoms"
    },

    {
      label: "Duration",
      complete: supplied(data.duration),
      description: "Time course of reported symptoms"
    },

    {
      label: "Medical history",
      complete: supplied(data.medicalHistory),
      description: "Relevant background information"
    },

    {
      label: "Medications",
      complete: supplied(data.medications),
      description: "Current medication information"
    },

    {
      label: "Allergies",
      complete: supplied(data.allergies),
      description: "Known allergies or explicit absence"
    },

    {
      label: "Observations",
      complete: hasObservations,
      description: "Supplied measurements or observations"
    },

    {
      label: "Research question",
      complete:
        data.researchQuestion.trim().length >= 10,
      description: "Specific guideline research objective"
    }

  ];

  return {
    errors,
    warnings,
    checks
  };

}


function valueOrUnknown(
  value: string,
  unit = ""
): string {

  const text = value.trim();

  return text
    ? `${text}${unit ? ` ${unit}` : ""}`
    : "Not provided";

}


export function buildCaseQuestion(
  data: ClinicalCase
): string {

  const validation = validateCase(data);

  return [

    `Research question: ${data.researchQuestion.trim()}`,

    "",

    "Synthetic clinical case for academic guideline research only.",

    `Age: ${valueOrUnknown(data.age, "years")}`,
    `Sex: ${valueOrUnknown(data.sex)}`,
    `Symptoms: ${valueOrUnknown(data.symptoms)}`,
    `Duration: ${valueOrUnknown(data.duration)}`,
    `History: ${valueOrUnknown(data.medicalHistory)}`,
    `Medications: ${valueOrUnknown(data.medications)}`,
    `Allergies: ${valueOrUnknown(data.allergies)}`,

    `BP: ${valueOrUnknown(data.systolicBP)}/${valueOrUnknown(data.diastolicBP)} mmHg`,

    `Heart rate: ${valueOrUnknown(data.heartRate, "bpm")}`,
    `Temperature: ${valueOrUnknown(data.temperature, "C")}`,
    `SpO2: ${valueOrUnknown(data.oxygenSaturation, "%")}`,
    `Respiratory rate: ${valueOrUnknown(data.respiratoryRate, "breaths/min")}`,

    `Other observations: ${valueOrUnknown(data.observations)}`,

    "",

    `Missing information categories: ${
      validation.checks
        .filter(check => !check.complete)
        .map(check => check.label)
        .join(", ") || "None detected by the form"
    }.`,

    "",

    "Summarize applicable retrieved guidelines, relevant evidence, missing information and limitations. Cite retrieved source IDs. Do not invent findings, diagnose this case or provide patient-specific treatment. State when evidence is insufficient."

  ].join("\n");

}
