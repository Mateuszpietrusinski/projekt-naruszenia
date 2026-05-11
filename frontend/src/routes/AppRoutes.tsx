import { Route, Routes } from "react-router-dom";

import { AdminProtectedLayout, LoginPage } from "@/features/admin-auth";
import { DashboardPage } from "@/features/admin-dashboard";
import { IncidentDetailPage } from "@/features/admin-incident-detail";
import { IncidentFormPage } from "@/features/incident-form";
import { HomePage } from "@/pages/HomePage";
import { NotFoundPage } from "@/pages/NotFoundPage";

/**
 * Top-level route table.
 *
 * Routes:
 *   /                          -> HomePage
 *   /report                    -> incident-form (frontend-public-form change)
 *   /admin/login               -> admin-auth LoginPage (public)
 *   /admin                     -> admin-dashboard (protected)
 *   /admin/incidents/:public_id -> admin-incident-detail (protected)
 *   *                          -> NotFoundPage
 *
 * Cross-feature wiring lives ONLY here. Individual features must not
 * import each other (eslint-plugin-import enforces this).
 */
export function AppRoutes(): JSX.Element {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      {/* /report -> incident-form (frontend-public-form change). */}
      <Route path="/report" element={<IncidentFormPage />} />

      {/* /admin/login -> admin-auth (frontend-admin-panel change). */}
      <Route path="/admin/login" element={<LoginPage />} />

      {/* /admin/* -> protected layout from admin-auth wrapping both       */}
      {/* the dashboard (admin-dashboard) and the detail page              */}
      {/* (admin-incident-detail). Cross-feature composition happens       */}
      {/* exclusively in this file.                                        */}
      <Route path="/admin" element={<AdminProtectedLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="incidents/:public_id" element={<IncidentDetailPage />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
