import { useNavigate, useParams } from "react-router-dom";
import { settleMockPayment } from "../mocks/advanced";
export function MockGatewayPage() {
  const { paymentId = "" } = useParams();
  const navigate = useNavigate();
  function settle(success: boolean) {
    if (settleMockPayment(paymentId, success))
      navigate(
        `/payments/${paymentId}?status=${success ? "completed" : "failed"}`,
      );
  }
  return (
    <section className="mx-auto max-w-lg rounded-xl border bg-white p-8">
      <h1 className="text-xl font-semibold">
        MOCK PAYMENT GATEWAY (demo only)
      </h1>
      <p className="mt-2 text-slate-600">
        This local demo does not contact a payment provider.
      </p>
      <div className="mt-6 flex gap-3">
        <button
          className="rounded bg-emerald-700 px-4 py-2 text-white"
          onClick={() => settle(true)}
        >
          Pay successfully
        </button>
        <button
          className="rounded bg-slate-200 px-4 py-2"
          onClick={() => settle(false)}
        >
          Fail payment
        </button>
      </div>
    </section>
  );
}
