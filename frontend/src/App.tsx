import { Route, Routes } from "react-router-dom";
import NewIdea from "./pages/NewIdea";
import LiveDebate from "./pages/LiveDebate";
import Report from "./pages/Report";
import Shared from "./pages/Shared";
import Dashboard from "./pages/Dashboard";

export default function App() {
  return (
    <div style={{ fontFamily: "system-ui, sans-serif", padding: "0 1rem" }}>
      <Routes>
        <Route path="/" element={<NewIdea />} />
        <Route path="/debate/:id" element={<LiveDebate />} />
        <Route path="/report/:id" element={<Report />} />
        <Route path="/shared/:token" element={<Shared />} />
        <Route path="/dashboard" element={<Dashboard />} />
      </Routes>
    </div>
  );
}
