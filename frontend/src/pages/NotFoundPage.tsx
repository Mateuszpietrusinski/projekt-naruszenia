import { Link } from "react-router-dom";

export function NotFoundPage(): JSX.Element {
  return (
    <main className="mx-auto max-w-3xl px-6 py-24 text-center">
      <h1 className="text-2xl font-semibold">404 — strona nie znaleziona</h1>
      <Link to="/" className="mt-6 inline-block text-blue-600 underline">
        Wróć do strony głównej
      </Link>
    </main>
  );
}
