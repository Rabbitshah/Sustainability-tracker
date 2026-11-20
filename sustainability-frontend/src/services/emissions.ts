import { api } from "./api";

// `value` is an activity QUANTITY in the category's unit; the server derives unit and co2e.
export type CreateEmissionPayload = {
  category: string; // a `key` from GET /api/categories/
  value: number;
  date: string; // YYYY-MM-DD
};

export type EmissionRecord = {
  id: number;
  company: number;
  date: string;
  category: string;
  value: number;
  unit: string;
  co2e_impact: number;
  created_at: string;
};

// DRF sends Decimal fields as JSON strings ("8.6800"); convert once here so every consumer gets numbers.
type RawEmissionRecord = Omit<EmissionRecord, "value" | "co2e_impact"> & {
  value: string | number;
  co2e_impact: string | number;
};

const toRecord = (raw: RawEmissionRecord): EmissionRecord => ({
  ...raw,
  value: Number(raw.value),
  co2e_impact: Number(raw.co2e_impact),
});

export type CategoryInfo = {
  key: string;
  label: string;
  unit: string;
  factor: number;
  source: string;
  source_url: string;
};

export const categoriesApi = {
  list: async () => {
    const res = await api.get("/categories/");
    return res.data as CategoryInfo[];
  },
};

export const emissionsApi = {
  create: async (payload: CreateEmissionPayload) => {
    const res = await api.post("/emissions/", payload);
    return toRecord(res.data as RawEmissionRecord);
  },

  list: async () => {
    const res = await api.get("/emissions/");
    return (res.data as RawEmissionRecord[]).map(toRecord);
  },
};
