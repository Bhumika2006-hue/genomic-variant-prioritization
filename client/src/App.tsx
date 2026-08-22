import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/NotFound";
import { Route, Switch } from "wouter";
import { lazy, Suspense } from "react";
import ErrorBoundary from "./components/ErrorBoundary";
import { ThemeProvider } from "./contexts/ThemeContext";
import { AuthGate } from "./components/AuthGate";
import { ScientificShell } from "./components/ScientificShell";
const Home = lazy(() => import("./pages/Home"));
const Cases = lazy(() => import("./pages/Cases"));
const NewAnalysis = lazy(() => import("./pages/NewAnalysis"));
const AnalysisStatus = lazy(() => import("./pages/AnalysisStatus"));
const Evidence = lazy(() => import("./pages/Evidence"));
const Releases = lazy(() => import("./pages/Releases"));
const Workspace = lazy(() => import("./pages/Workspace"));

function Router() { return <AuthGate><ScientificShell><Suspense fallback={<div className="grid min-h-[50vh] place-items-center text-sm text-muted-foreground">Loading protected workspace…</div>}><Switch><Route path={"/"} component={Home} /><Route path={"/cases"} component={Cases} /><Route path={"/cases/:caseId/analysis"} component={NewAnalysis} /><Route path={"/analyses/:workspaceId/:analysisId"} component={AnalysisStatus} /><Route path={"/evidence"} component={Evidence} /><Route path={"/releases"} component={Releases} /><Route path={"/workspace"} component={Workspace} /><Route path={"/404"} component={NotFound} /><Route component={NotFound} /></Switch></Suspense></ScientificShell></AuthGate>; }

// NOTE: About Theme
// - First choose a default theme according to your design style (dark or light bg), than change color palette in index.css
//   to keep consistent foreground/background color across components
// - If you want to make theme switchable, pass `switchable` ThemeProvider and use `useTheme` hook

function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider
        defaultTheme="light"
        // switchable
      >
        <TooltipProvider>
          <Toaster />
          <Router />
        </TooltipProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}

export default App;
