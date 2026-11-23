// Round half-up. Plain toFixed turns 29.595 into "29.59" (binary float), so totals would not
// match the sum of their rounded rows. toPrecision(12) removes the float noise before rounding.
export const formatDecimal = (value: number, decimals: number): string => {
  const scale = 10 ** decimals;
  return (Math.round(Number((value * scale).toPrecision(12))) / scale).toFixed(decimals);
};

// kg values: always 2 decimals, on every page (one rule, no exceptions).
// A real value that would round to 0.00 reads "<0.01" (callers add " kg"); an exact 0 stays "0.00".
export const formatKg = (value: number): string => {
  const text = formatDecimal(value, 2);
  return value > 0 && text === "0.00" ? "<0.01" : text;
};
