import { Route, Routes } from "react-router-dom";
import Landing from "./pages/Landing";
import NewIdea from "./pages/NewIdea";
import LiveDebate from "./pages/LiveDebate";
import Report from "./pages/Report";
import Shared from "./pages/Shared";
import Dashboard from "./pages/Dashboard";
import Saved from "./pages/Saved";
import Settings from "./pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/new" element={<NewIdea />} />
      <Route path="/debate/:id" element={<LiveDebate />} />
      <Route path="/report/:id" element={<Report />} />
      <Route path="/shared/:token" element={<Shared />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/history" element={<Dashboard />} />
      <Route path="/saved" element={<Saved />} />
      <Route path="/settings" element={<Settings />} />
    </Routes>
  );
}
