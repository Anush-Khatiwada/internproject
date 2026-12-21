import { createBrowserRouter } from "react-router-dom";
import { AppLayout } from "../components/layout/AppLayout";
import { CrisisHelpPage } from "../pages/CrisisHelpPage";
import { NotFoundPage } from "../pages/NotFoundPage";

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      {
        index: true,
        element: (
          <section>
            <h1 className="text-2xl font-semibold">MindCare</h1>
            <p className="mt-2 text-slate-700">
              Your care space is being prepared.
            </p>
          </section>
        ),
      },
      { path: "crisis-help", element: <CrisisHelpPage /> },
      { path: "*", element: <NotFoundPage /> },
    ],
  },
]);
