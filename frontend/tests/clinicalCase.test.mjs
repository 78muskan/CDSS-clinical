import assert from "node:assert/strict";
import { test } from "node:test";

import {
  validateCase,
  buildCaseQuestion
} from "./lib/clinicalCase.js";

import {
  emptyCase,
  hypertensionDemo
} from "./types/clinicalCase.js";


test("empty case detects missing information", () => {

  const result = validateCase({ ...emptyCase });

  assert.ok(result.errors.length > 0);

  assert.ok(result.warnings.length > 0);

  assert.equal(
    result.checks.filter(item => item.complete).length,
    0
  );

});


test("synthetic example passes numeric input validation", () => {

  const result = validateCase({ ...hypertensionDemo });

  assert.equal(result.errors.length, 0);

});


test("unsupported age is rejected", () => {

  const result = validateCase({
    ...hypertensionDemo,
    age: "-1"
  });

  assert.ok(
    result.errors.some(
      error => error.includes("Age")
    )
  );

});


test("non-numeric observation is rejected", () => {

  const result = validateCase({
    ...hypertensionDemo,
    heartRate: "invalid"
  });

  assert.ok(
    result.errors.some(
      error => error.includes("Heart rate")
    )
  );

});


test("oxygen saturation outside input bounds is rejected", () => {

  const result = validateCase({
    ...hypertensionDemo,
    oxygenSaturation: "105"
  });

  assert.ok(
    result.errors.some(
      error => error.includes("Oxygen saturation")
    )
  );

});


test("inconsistent blood pressure values are rejected", () => {

  const result = validateCase({
    ...hypertensionDemo,
    systolicBP: "80",
    diastolicBP: "120"
  });

  assert.ok(
    result.errors.some(
      error => error.includes("systolic pressure")
    )
  );

});


test("missing medications and allergies are reported", () => {

  const result = validateCase({
    ...hypertensionDemo,
    medications: "",
    allergies: ""
  });

  assert.ok(
    result.warnings.some(
      warning => warning.includes("medication")
    )
  );

  assert.ok(
    result.warnings.some(
      warning => warning.includes("Allergy")
    )
  );

});


test("research question is placed before case details", () => {

  const request = buildCaseQuestion(hypertensionDemo);

  assert.ok(
    request.startsWith("Research question:")
  );

});


test("synthetic case request fits the existing API limit", () => {

  const request = buildCaseQuestion(hypertensionDemo);

  assert.ok(request.length <= 2000);

});


test("missing findings are represented as not provided", () => {

  const request = buildCaseQuestion(emptyCase);

  assert.ok(request.includes("Age: Not provided"));

  assert.ok(request.includes("History: Not provided"));

});


test("request includes clinical research restrictions", () => {

  const request = buildCaseQuestion(hypertensionDemo);

  assert.ok(
    request.includes("Do not invent findings")
  );

  assert.ok(
    request.includes("patient-specific treatment")
  );

});
