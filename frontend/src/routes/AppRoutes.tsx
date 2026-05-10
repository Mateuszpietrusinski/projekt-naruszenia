import { Route, Routes } from "react-router-dom";

import { HomePage } from "@/pages/HomePage";
import { NotFoundPage } from "@/pages/NotFoundPage";

export function AppRoutes(): JSX.Element {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="*" element={<NotFoundPage />} />
      {/* Future feature routes:                                        */}
      {/*   /report            (incident-form)                          */}
      {/*   /admin/login       (admin-auth)                             */}
      {/*   /admin              (admin-dashboard, protected)            */}
      {/*   /admin/incidents/:id (admin-incident-detail, protected)     */}
    </Routes>
  );
}
