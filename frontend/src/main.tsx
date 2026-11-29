import React from "react";
import axios from "axios";
import ReactDOM from "react-dom/client";

import {
  QueryClient,
  QueryClientProvider
} from "@tanstack/react-query";

import { Toaster } from "sonner";

import {
  ThemeProvider,
  useTheme
} from "./providers/ThemeProvider";

import App from "./App";
import AuthGate from "./security/AuthGate";
import { EvidenceProvider } from "./providers/EvidenceProvider";

import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10000,
      retry: (failureCount, error) => {

        if (axios.isAxiosError(error)) {

          const status = error.response?.status;

          if (
            status !== undefined &&
            status >= 400 &&
            status < 500
          ) {

            return false;

          }

        }

        return failureCount < 1;

      },
      refetchOnWindowFocus: true
    }
  }
});

function Application() {
  const { theme } = useTheme();

  return (
    <>
      <App />

      <Toaster
        position="top-right"
        theme={theme}
        richColors
        closeButton
      />
    </>
  );
}

ReactDOM.createRoot(
  document.getElementById("root")!
).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <AuthGate>
        <EvidenceProvider>
          <Application />
        </EvidenceProvider>
        </AuthGate>
      </ThemeProvider>
    </QueryClientProvider>
  </React.StrictMode>
);
