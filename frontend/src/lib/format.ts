export function formatNpr(amount: string): string {
  return `NPR ${Number(amount).toLocaleString("en-NP", { minimumFractionDigits: 2 })}`;
}
