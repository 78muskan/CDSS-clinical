import SecurityManagement from "./pages/SecurityManagement";
import MyProfile from "./pages/MyProfile";
import GroundTruthAnnotation from "./pages/GroundTruthAnnotation";
import AccountManagementPage from "./pages/AccountManagementPage";
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import MainLayout from "./components/layout/MainLayout";

import Dashboard from "./pages/Dashboard";
import ClinicalCases from "./pages/ClinicalCases";
import ClinicalAssistant from "./pages/ClinicalAssistant";
import KnowledgeBase from "./pages/DocumentManager";
import EvidenceExplorer from "./pages/EvidenceExplorer";
import QueryHistory from "./pages/QueryHistory";
import SystemInformation from "./pages/SystemInformation";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<MainLayout />}>

          <Route
            path="security-management"
            element={<SecurityManagement />}
          />


          <Route
            path="profile"
            element={<MyProfile />}
          />


          <Route
            path="ground-truth"
            element={<GroundTruthAnnotation />}
          />

          <Route
            path="account-management"
            element={<AccountManagementPage />}
          />

          <Route index element={<Dashboard />} />

          <Route path="cases" element={<ClinicalCases />} />

          <Route
            path="assistant"
            element={<ClinicalAssistant />}
          />

          <Route
            path="documents"
            element={<KnowledgeBase />}
          />

          <Route
            path="evidence"
            element={<EvidenceExplorer />}
          />

          <Route
            path="history"
            element={<QueryHistory />}
          />

          <Route
            path="settings"
            element={<SystemInformation />}
          />

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

