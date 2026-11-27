export interface ClinicalCase {

  age: string;
  sex: string;

  symptoms: string;
  duration: string;

  medicalHistory: string;
  medications: string;
  allergies: string;

  systolicBP: string;
  diastolicBP: string;
  heartRate: string;
  temperature: string;
  oxygenSaturation: string;
  respiratoryRate: string;

  observations: string;
  researchQuestion: string;

}

export interface CaseCheck {

  label: string;
  complete: boolean;
  description: string;

}

export interface CaseValidation {

  errors: string[];
  warnings: string[];
  checks: CaseCheck[];

}

export const emptyCase: ClinicalCase = {

  age: "",
  sex: "",

  symptoms: "",
  duration: "",

  medicalHistory: "",
  medications: "",
  allergies: "",

  systolicBP: "",
  diastolicBP: "",
  heartRate: "",
  temperature: "",
  oxygenSaturation: "",
  respiratoryRate: "",

  observations: "",
  researchQuestion: ""

};


// Fictional demonstration data.
// These values are not records of an actual patient.

export const hypertensionDemo: ClinicalCase = {

  age: "52",
  sex: "Female",

  symptoms: "Intermittent headaches",
  duration: "Approximately two weeks",

  medicalHistory:
    "Previously documented elevated blood pressure.",

  medications: "Not provided",
  allergies: "Not provided",

  systolicBP: "152",
  diastolicBP: "94",
  heartRate: "78",
  temperature: "36.8",
  oxygenSaturation: "98",
  respiratoryRate: "16",

  observations:
    "Single simulated office blood pressure measurement. No repeat measurements supplied.",

  researchQuestion:
    "What do the indexed guidelines recommend for confirming hypertension in adults?"

};
