/**
 * Landing page (`/`) — port-lovable-frontend-ui.
 *
 * Shell that mounts the canonical 7-section landing in document order:
 *   Hero → TrustStrip → SelfAssessment → AfterSubmit → HowItWorks →
 *   DpoCallout → Faq.
 *
 * Wraps the sections in `<SkipToMain>` + `<AppHeader>` + `<main id="tresc">`
 * + `<AppFooter>`. Polish copy lives in `landing-copy.ts`; each section is
 * a self-contained component under `pages/components/`.
 */
import { AppFooter } from "@/shared/ui/AppFooter";
import { AppHeader } from "@/shared/ui/AppHeader";
import { SkipToMain } from "@/shared/ui/SkipToMain";

import { AfterSubmit } from "./components/AfterSubmit";
import { DpoCallout } from "./components/DpoCallout";
import { Faq } from "./components/Faq";
import { Hero } from "./components/Hero";
import { HowItWorks } from "./components/HowItWorks";
import { SelfAssessment } from "./components/SelfAssessment";
import { TrustStrip } from "./components/TrustStrip";

export function HomePage(): JSX.Element {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <SkipToMain />
      <AppHeader />
      <main id="tresc">
        <Hero />
        <TrustStrip />
        <SelfAssessment />
        <AfterSubmit />
        <HowItWorks />
        <DpoCallout />
        <Faq />
      </main>
      <AppFooter />
    </div>
  );
}
