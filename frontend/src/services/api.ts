import axios from "axios";

import type {
  Health,
  Answer,
  DashboardStats,
  MedicalDocument,
  HistoryItem
} from "../types/api";

export const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",
  timeout: 180000,
  headers: {
    "Content-Type": "application/json"
  }
});

export async function getHealth() {
  const { data } = await api.get<Health>("/health", {
    timeout: 5000
  });

  return data;
}

export async function getStats() {
  const { data } =
    await api.get<DashboardStats>("/stats");

  return data;
}

export async function getDocuments() {
  const { data } =
    await api.get<MedicalDocument[]>("/documents");

  return data;
}

export async function askQuestion(
  question: string,
  topK: number
) {
  const { data } = await api.post<Answer>("/ask", {
    question,
    top_k: topK,
    synthetic_or_deidentified: true
  });

  if (
    typeof data.answer !== "string" ||
    !Array.isArray(data.sources) ||
    typeof data.query_id !== "number"
  ) {
    throw new Error("Unexpected response from the backend");
  }

  return data;
}

export async function getHistory(search = "") {
  const { data } = await api.get<HistoryItem[]>(
    "/history",
    {
      params: {
        search,
        limit: 200
      }
    }
  );

  return data;
}

export async function deleteHistoryItem(id: number) {
  await api.delete(`/history/${id}`);
}

export async function clearHistory() {
  await api.delete("/history", {
    params: { confirm: true }
  });
}

export async function submitFeedback(
  queryId: number,
  feedback: "helpful" | "not_helpful"
) {
  await api.post("/feedback", {
    query_id: queryId,
    feedback
  });
}

export function getErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (error.response?.status === 422) {
      return "The request contains invalid information.";
    }

    if (error.code === "ECONNABORTED") {
      return "The request timed out. Please try again.";
    }

    if (!error.response) {
      return "Cannot connect to FastAPI. Check the backend terminal.";
    }
  }

  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}


export async function getDoctorHistory(
  search = ""
): Promise<HistoryItem[]> {

  const { data } = await api.get<HistoryItem[]>(
    "/doctor/history",
    {
      params: {
        search,
        limit: 200
      }
    }
  );

  return data;
}



export async function submitDoctorFeedback(
  queryId: number,
  feedback: "helpful" | "not_helpful"
) {

  await api.post("/doctor/feedback", {
    query_id: queryId,
    feedback
  });

}
