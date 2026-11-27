import {
  askQuestion
} from "./api";

import type {
  ClinicalCase
} from "../types/clinicalCase";

import type {
  Answer
} from "../types/api";

import {
  validateCase,
  buildCaseQuestion
} from "../lib/clinicalCase";


export interface CaseResearchResult {

  submittedCase: ClinicalCase;
  response: Answer;
  warnings: string[];
  submittedAt: string;

}


export async function researchClinicalCase(

  data: ClinicalCase,
  topK: number,
  syntheticConfirmed: boolean

): Promise<CaseResearchResult> {

  if (!syntheticConfirmed) {

    throw new Error(
      "Confirm that all case information is synthetic."
    );

  }

  const validation = validateCase(data);

  if (validation.errors.length) {

    throw new Error(
      validation.errors.join(" ")
    );

  }

  if (
    !Number.isInteger(topK) ||
    topK < 1 ||
    topK > 10
  ) {

    throw new Error("Invalid retrieval top-k.");

  }

  const question = buildCaseQuestion(data);

  if (question.length > 2000) {

    throw new Error(
      "The structured research request exceeds the backend's 2000-character limit. Shorten the case information."
    );

  }

  const snapshot = { ...data };

  const response = await askQuestion(
    question,
    topK
  );

  return {

    submittedCase: snapshot,
    response,
    warnings: [...validation.warnings],
    submittedAt: new Date().toISOString()

  };

}
