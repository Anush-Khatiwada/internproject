import { Link } from "react-router-dom";
export function NotFoundPage() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2">The page you’re looking for doesn’t exist.</p>
      <Link className="mt-4 inline-block text-emerald-800 underline" to="/">
        Return home
      </Link>
    </section>
  );
}
