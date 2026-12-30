import { Navigate, Route, Routes } from "react-router";

import Layout from "./components/Layout.jsx";
import { useSession } from "./store/authStore.js";
import Agents from "./pages/Agents.jsx";
import Analytics from "./pages/Analytics.jsx";
import ApprovalDesk from "./pages/ApprovalDesk.jsx";
import Calendar from "./pages/Calendar.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Integrations from "./pages/Integrations.jsx";
import Login from "./pages/Login.jsx";
import Pipeline from "./pages/Pipeline.jsx";
import Settings from "./pages/Settings.jsx";

export default function App() {
  const session = useSession();

  if (!session) {
    return (
      <Routes>
        <Route path="*" element={<Login />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="pipeline" element={<Pipeline />} />
        <Route path="pipeline/:jobId" element={<Pipeline />} />
        <Route path="approval" element={<ApprovalDesk />} />
        <Route path="calendar" element={<Calendar />} />
        <Route path="agents" element={<Agents />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="integrations" element={<Integrations />} />
        <Route path="settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
