import { Link, Route, Routes } from "react-router-dom";
import { ToolchainBanner } from "./components/ToolchainBanner";
import { ExerciseListPage } from "./pages/ExerciseListPage";
import { ExercisePage } from "./pages/ExercisePage";

export function App() {
  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="brand">
          cpdrill
        </Link>
        <nav>
          <Link to="/">Exercises</Link>
        </nav>
        <ToolchainBanner />
      </header>
      <main className="app-main">
        <Routes>
          <Route path="/" element={<ExerciseListPage />} />
          <Route path="/exercises/:exerciseId" element={<ExercisePage />} />
          <Route path="*" element={<p className="page-message">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  );
}
