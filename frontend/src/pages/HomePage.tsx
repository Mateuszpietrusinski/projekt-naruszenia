export function HomePage(): JSX.Element {
  return (
    <main className="mx-auto max-w-3xl px-6 py-12">
      <h1 className="text-3xl font-bold tracking-tight">
        System zgłaszania naruszeń bezpieczeństwa danych
      </h1>
      <p className="mt-4 text-slate-600">
        Projekt zaliczeniowy AHE Łódź — Temat 16, Grupa 11.
      </p>
      <p className="mt-2 text-sm text-slate-500">
        Mateusz Pietrusiński (167028) · Arleta Jędrzejczak (166998)
      </p>
      <p className="mt-8 rounded-md border border-slate-200 bg-white p-4 text-sm text-slate-700">
        Aplikacja w fazie scaffoldingu. Funkcje (publiczny formularz, panel
        administratora, audit log, eksport) będą dodawane przez kolejne zmiany
        OpenSpec.
      </p>
    </main>
  );
}
