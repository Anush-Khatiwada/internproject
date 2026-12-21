import { Link, Outlet } from "react-router-dom";

export function AppLayout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-emerald-100 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link to="/" className="text-xl font-semibold text-emerald-900">
            MindCare
          </Link>
          <nav aria-label="Main navigation" className="text-sm text-slate-600">
            Navigation will appear based on your role
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-10">
        <Outlet />
      </main>
      <footer className="border-t border-emerald-100 bg-white">
        <div className="mx-auto max-w-5xl px-6 py-4 text-sm">
          <Link
            className="font-medium text-rose-700 underline"
            to="/crisis-help"
          >
            Need urgent help?
          </Link>
        </div>
      </footer>
    </div>
  );
}
