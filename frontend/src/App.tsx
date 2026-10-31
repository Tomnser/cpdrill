import { Link, NavLink, Route, Routes } from "react-router-dom";
import { ToolchainBanner } from "./components/ToolchainBanner";
import { DashboardPage } from "./pages/DashboardPage";
import { DrillPage, DrillSetupPage } from "./pages/DrillPage";
import { ExerciseListPage } from "./pages/ExerciseListPage";
import { ExercisePage } from "./pages/ExercisePage";
import { LibraryPage } from "./pages/LibraryPage";

export function App() {
  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="brand">
          cpdrill
        </Link>
        <nav>
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/exercises" end>
            Exercises
          </NavLink>
          <NavLink to="/drill">Drill</NavLink>
          <NavLink to="/library">Library</NavLink>
        </nav>
        <ToolchainBanner />
      </header>
      <main className="app-main">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/exercises" element={<ExerciseListPage />} />
          <Route path="/exercises/:exerciseId" element={<ExercisePage />} />
          <Route path="/drill" element={<DrillSetupPage />} />
          <Route path="/drill/:drillId" element={<DrillPage />} />
          <Route path="/library" element={<LibraryPage />} />
          <Route path="*" element={<p className="page-message">Page not found.</p>} />
        </Routes>
      </main>
    </div>
  );
}
