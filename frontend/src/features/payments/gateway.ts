import type { PaymentInitiate } from "../../api/schemas/payments";
export function startGateway(result: PaymentInitiate): void {
  if (result.provider === "khalti") {
    window.location.assign(result.payment_url);
    return;
  }
  if (
    import.meta.env.VITE_USE_MOCKS === "true" &&
    result.form_url.startsWith("/mock-gateway/")
  ) {
    window.location.assign(result.form_url);
    return;
  }
  const form = document.createElement("form");
  form.method = "POST";
  form.action = result.form_url;
  form.style.display = "none";
  for (const [name, value] of Object.entries(result.fields)) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    form.append(input);
  }
  document.body.append(form);
  form.submit();
}
