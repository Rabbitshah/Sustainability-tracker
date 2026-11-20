// Round half-up. Plain toFixed turns 29.595 into "29.59" (binary float), so totals would not
// match the sum of their rounded rows. toPrecision(12) removes the float noise before rounding.
export const formatDecimal = (value: number, decimals: number): string => {
  const scale = 10 ** decimals;
  return (Math.round(Number((value * scale).toPrecision(12))) / scale).toFixed(decimals);
};

// kg values: 2 decimals unless a headline asks for 1.
export const formatKg = (value: number, decimals = 2): string => formatDecimal(value, decimals);
