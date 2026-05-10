import { AppRoutes } from "./routes/AppRoutes";

export function App(): JSX.Element {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <AppRoutes />
    </div>
  );
}
