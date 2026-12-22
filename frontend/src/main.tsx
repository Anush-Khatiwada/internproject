import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "./index.css";
import App from "./App.tsx";

const queryClient = new QueryClient();
const useMocks = import.meta.env.VITE_USE_MOCKS === "true";

async function startApp() {
  if (useMocks) {
    const [{ network }, { handlers }] = await Promise.all([
      import("virtual:msw"),
      import("./mocks/handlers"),
    ]);
    network.configure({ handlers, onUnhandledFrame: "bypass" });
    await network.enable();
  }
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>
    </StrictMode>,
  );
}
void startApp();
