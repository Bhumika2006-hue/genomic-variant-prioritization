import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/NotFound";
import { Redirect, Route, Switch } from "wouter";
import React, { lazy, Suspense } from "react";
import ErrorBoundary from "./components/ErrorBoundary";
import { ThemeProvider } from "./contexts/ThemeContext";
import { AuthGate } from "./components/AuthGate";
import { ScientificShell } from "./components/ScientificShell";
import PublicLanding from "./pages/PublicLanding";
import PublicContact from "./pages/PublicContact";
import IllustrativeStories from "./pages/IllustrativeStories";
const Home = lazy(() => import("./pages/Home"));
const Cases = lazy(() => import("./pages/Cases"));
const NewAnalysis = lazy(() => import("./pages/NewAnalysis"));
const AnalysisStatus = lazy(() => import("./pages/AnalysisStatus"));
const Evidence = lazy(() => import("./pages/Evidence"));
const Releases = lazy(() => import("./pages/Releases"));
const Workspace = lazy(() => import("./pages/Workspace"));
const JoinReview = lazy(() => import("./pages/JoinReview"));
const Contact = lazy(() => import("./pages/Contact"));
const ContactReview = lazy(() => import("./pages/ContactReview"));

function WorkspaceRoutes() { return <AuthGate><ScientificShell><Suspense fallback={<div className="grid min-h-[50vh] place-items-center text-sm text-muted-foreground">Loading protected workspace…</div>}><Switch><Route path={"/app"} component={Home} /><Route path={"/cases"} component={Cases} /><Route path={"/cases/:caseId/analysis"} component={NewAnalysis} /><Route path={"/analyses/:workspaceId/:analysisId"} component={AnalysisStatus} /><Route path={"/evidence"} component={Evidence} /><Route path={"/releases"} component={Releases} /><Route path={"/workspace"} component={Workspace} /><Route path={"/join-review"} component={JoinReview} /><Route path={"/organization-contact"} component={Contact} /><Route path={"/organization-requests"} component={ContactReview} /><Route path={"/404"} component={NotFound} /><Route component={NotFound} /></Switch></Suspense></ScientificShell></AuthGate>; }

function AccessRoute() { return <AuthGate><Redirect to="/app" /></AuthGate>; }

function Router() { return <Suspense fallback={<div className="grid min-h-screen place-items-center bg-[#f8f6f1] text-sm text-[#5d695f]">Loading Locus…</div>}><Switch><Route path={"/"} component={PublicLanding} /><Route path={"/contact"} component={PublicContact} /><Route path={"/stories"} component={IllustrativeStories} /><Route path={"/access"} component={AccessRoute} /><Route component={WorkspaceRoutes} /></Switch></Suspense>; }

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
