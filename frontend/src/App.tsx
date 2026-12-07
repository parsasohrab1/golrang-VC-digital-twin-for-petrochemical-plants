import { Navigate, Route, Routes } from "react-router-dom";
import { storedUser } from "./api";
import { Shell } from "./components/Shell";
import { PlantProvider } from "./context";
import { Condition } from "./pages/Condition";
import { Dashboard } from "./pages/Dashboard";
import { Grades } from "./pages/Grades";
import { Login } from "./pages/Login";
import { Quality } from "./pages/Quality";
import { Scenario } from "./pages/Scenario";
import { Twin } from "./pages/Twin";
import { Validation } from "./pages/Validation";

function Guard() {
  if (!sessionStorage.getItem("reason_token") || !storedUser()) return <Navigate to="/login" replace />;
  return (
    <PlantProvider>
      <Shell />
    </PlantProvider>
  );
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Guard />}>
        <Route index element={<Dashboard />} />
        <Route path="twin" element={<Twin />} />
        <Route path="quality" element={<Quality />} />
        <Route path="grades" element={<Grades />} />
        <Route path="condition" element={<Condition />} />
        <Route path="scenario" element={<Scenario />} />
        <Route path="validation" element={<Validation />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
