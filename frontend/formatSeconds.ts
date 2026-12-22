const secondsFormat = new Intl.NumberFormat(undefined, {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatSeconds(seconds: string | number | undefined): string {
  if (seconds === undefined) return "—";
  // Preview sends exact shares as integers or "numerator/denominator" strings.
  const [numerator, denominator = "1"] = String(seconds).split("/");
  return secondsFormat.format(Number(numerator) / Number(denominator));
}
